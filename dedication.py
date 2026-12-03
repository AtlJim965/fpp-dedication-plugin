#!/usr/bin/env python3
"""
fpp-dedication-plugin

Types a text file onto an FPP Pixel Overlay Model, a few lines at a time:
  - each line is typed letter by letter, left to right, wrapping on whole words
  - when a line is full, earlier lines slide up one line and typing continues
  - after MaxLines lines: pause to read, clear, continue with the rest of the file
Text file formatting: a line break forces a new line, a blank line forces a new screen,
a line starting with [center] is centered, [size=N] sets that line's font size
(tags can be combined: [center][size=32]WELCOME), and a line [image]name.jpg shows that
uploaded picture on the left of the screen, with the text typed beside it, until
the next blank line ([image size=40]name.jpg sets that picture's size, and
[image full]name.jpg shows a picture on a screen of its own, filling the matrix).

Started by the "Dedication - Play" FPP Command (commands/play.sh); settings come
from the plugin's settings page (config/plugin.fpp-dedication-plugin) and the
text from plugindata/fpp-dedication-plugin/dedication.txt.
"""
import argparse, fcntl, http.client, json, logging, logging.handlers, os, re
import signal, socket, sys, time, urllib.parse
from PIL import Image, ImageDraw, ImageFont, ImageOps

REPO = "fpp-dedication-plugin"
MEDIADIR = os.environ.get("MEDIADIR", "/home/fpp/media")
LOGDIR = os.environ.get("LOGDIR", os.path.join(MEDIADIR, "logs"))
CONFIG_FILE = os.path.join(MEDIADIR, "config", "plugin." + REPO)
DATA_DIR = os.path.join(MEDIADIR, "plugindata", REPO)
TEXT_FILE = os.path.join(DATA_DIR, "dedication.txt")
IMAGES_DIR = os.path.join(DATA_DIR, "images")
PID_FILE = os.path.join(DATA_DIR, "dedication.pid")
STATUS_FILE = os.path.join(DATA_DIR, "status.json")
FONT_FILE = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"

DEFAULTS = {
    "ModelName": "LED Panels",
    "Anchor": "block",         # block: whole block centered; center: typing line centered
    "MaxLines": "3",
    "FontSize": "0",           # 0 = largest size that fits
    "LineSpacing": "1",
    "Margin": "2",
    "Color1": "ff0000",
    "Color2": "ffffff",
    "Color3": "00c800",
    "CharDelayMs": "60",
    "ScrollMs": "350",
    "PagePauseSec": "5",
    "ClearPauseMs": "600",
    "PictureSize": "0",        # largest side of a picture in pixels; 0 = matrix height
}

log = logging.getLogger(REPO)
stop = False


def _on_signal(sig, frame):
    global stop
    stop = True


def setup_logging():
    os.makedirs(LOGDIR, exist_ok=True)
    h = logging.handlers.WatchedFileHandler(os.path.join(LOGDIR, "plugin-%s.log" % REPO))
    h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
    log.addHandler(h)
    log.setLevel(logging.INFO)


# ---------- settings ----------
def load_settings():
    s = dict(DEFAULTS)
    try:
        with open(CONFIG_FILE, encoding="utf-8") as f:
            for line in f:
                m = re.match(r'\s*([A-Za-z0-9_]+)\s*=\s*"?(.*?)"?\s*$', line)
                if m and m.group(1) in s:
                    s[m.group(1)] = m.group(2)
    except FileNotFoundError:
        pass
    return s


def num(s, key, lo, hi, cast=float):
    """Settings are user input: validate where they're used."""
    try:
        v = cast(s[key])
    except (TypeError, ValueError):
        v = cast(DEFAULTS[key])
    return max(lo, min(hi, v))


def color(value, fallback):
    m = re.fullmatch(r"#?([0-9a-fA-F]{6})", value.strip())
    h = m.group(1) if m else fallback
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


# ---------- FPP overlay output (HTTP API only) ----------
class Overlay:
    def __init__(self, model, preview=None):
        self.model = model
        self.path = "/api/overlays/model/" + urllib.parse.quote(model, safe="")
        self.preview = preview
        self.conn = None
        self.width = self.height = None
        self.shm = None     # fallback for FPP versions without the bulk data API

    def _request(self, method, path, body=None, ctype="application/json"):
        for attempt in (1, 2):
            try:
                if self.conn is None:
                    self.conn = http.client.HTTPConnection("localhost", 80, timeout=5)
                    self.conn.connect()
                    # one small request per frame: don't let Nagle delay them
                    self.conn.sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
                headers = {"Content-Type": ctype} if body is not None else {}
                self.conn.request(method, path, body=body, headers=headers)
                r = self.conn.getresponse()
                return r.status, r.read()
            except (OSError, http.client.HTTPException):
                self.conn = None
                if attempt == 2:
                    raise

    def open(self):
        if self.preview:
            self.width, self.height = self.preview
            return
        status, body = self._request("GET", self.path)
        if status != 200:
            raise RuntimeError("Overlay model '%s' not found (HTTP %d). Check the model name in "
                               "the Dedication settings." % (self.model, status))
        info = json.loads(body)
        self.width, self.height = int(info["width"]), int(info["height"])

    def state(self, value):
        if self.preview:
            return
        try:
            self._request("PUT", self.path + "/state", json.dumps({"State": value}))
        except Exception as e:
            log.warning("Could not set overlay state: %s", e)

    def show(self, img):
        if self.preview:
            return
        data = img.tobytes()
        if self.shm is None:
            status, body = self._request("PUT", self.path + "/data", data,
                                         "application/octet-stream")
            if status == 200:
                return
            if status not in (400, 404, 405, 501) or not self._open_shm():
                raise RuntimeError("Overlay data write failed (HTTP %d): %s"
                                   % (status, body[:200].decode("utf-8", "replace")))
            log.info("Bulk overlay data API not available; using the overlay's shared memory buffer")
        self.shm.seek(0)
        self.shm.write(data)

    def _open_shm(self):
        """Older FPP: write the model's shared-memory buffer, FPP's interface for
        external overlay clients on the player itself."""
        import mmap
        path = "/dev/shm/FPP-Model-Data-" + self.model.replace("/", "_")
        try:
            with open(path, "r+b") as f:
                self.shm = mmap.mmap(f.fileno(), 0)
        except OSError as e:
            log.error("No overlay data API and no shared memory buffer at %s: %s", path, e)
            return False
        if len(self.shm) < self.width * self.height * 3:
            log.error("Shared memory buffer %s is smaller than the model", path)
            self.shm = None
            return False
        return True


# ---------- text layout ----------
def line_h(font, spacing):
    a, d = font.getmetrics()
    return a + d + spacing


def load_font(size, height, max_lines, spacing, anchor):
    try:
        if size > 0:
            return ImageFont.truetype(FONT_FILE, size)
        for sz in range(40, 5, -1):
            f = ImageFont.truetype(FONT_FILE, sz)
            L = line_h(f, spacing)
            need = (2 * max_lines - 1) * L if anchor == "center" else max_lines * L
            if need <= height:
                return f
        return ImageFont.truetype(FONT_FILE, 6)
    except OSError:
        log.warning("Font %s not found, using built-in font", FONT_FILE)
        return ImageFont.load_default()


def wrap(text, font, maxw):
    lines, cur = [], ""
    for w in text.split():
        trial = w if not cur else cur + " " + w
        if font.getlength(trial) <= maxw:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        while font.getlength(w) > maxw:          # word wider than the screen
            i = len(w)
            while i > 1 and font.getlength(w[:i]) > maxw:
                i -= 1
            lines.append(w[:i])
            w = w[i:]
        cur = w
    if cur:
        lines.append(cur)
    return lines


LINE_TAG = re.compile(r"^\s*\[(center|size\s*=\s*(\d{1,3}))\]\s*", re.IGNORECASE)
IMAGE_TAG = re.compile(r"^\s*\[image((?:\s+(?:full|size\s*=\s*\d{1,3}))*)\s*\]\s*", re.IGNORECASE)
IMAGE_SIZE_OPT = re.compile(r"size\s*=\s*(\d{1,3})", re.IGNORECASE)
IMAGE_NAME = re.compile(r"^[A-Za-z0-9_-]+(\.[A-Za-z0-9]+)?$")


def find_image(name, images_dir=IMAGES_DIR):
    """Uploaded picture by name; case-insensitive, extension optional."""
    name = name.strip()
    if not IMAGE_NAME.match(name):
        return None
    try:
        files = os.listdir(images_dir)
    except OSError:
        return None
    want = name.lower()
    for f in files:
        if f.lower() == want or os.path.splitext(f)[0].lower() == want:
            return os.path.join(images_dir, f)
    return None


def load_picture(name, max_w, max_h, images_dir=IMAGES_DIR):
    path = find_image(name, images_dir)
    if not path:
        log.warning("Picture '%s' not found in %s", name, images_dir)
        return None
    try:
        with Image.open(path) as im:
            im = ImageOps.exif_transpose(im)
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGBA", im.size, (0, 0, 0, 255))
                im = Image.alpha_composite(bg, im)
            im = im.convert("RGB")
            im.thumbnail((max_w, max_h), Image.LANCZOS)
            return im
    except Exception as e:
        log.warning("Cannot open picture '%s': %s", name, e)
        return None


def build_pages(raw, font, width, margin, max_lines, load_image=lambda name, size=None, full=False: None,
                font_for_size=None, height=None, spacing=1):
    """Screens as {"image": picture or None, "lines": [(text, align, font), ...]}.
    [center] centers a line and [size=N] sets its height in pixels; [image]name
    puts a picture on the left of every screen up to the next blank line, and
    the text wraps in the space beside it. A screen holds up to max_lines lines,
    fewer when large lines would not fit the matrix height."""
    pages, lines = [], []
    img, img_shown = None, True

    def flush():
        nonlocal lines, img_shown
        if lines or not img_shown:
            pages.append({"image": img, "lines": lines})
            img_shown = True
        lines = []

    for src in raw.splitlines():
        m = IMAGE_TAG.match(src)
        if m:
            flush()
            opts = m.group(1) or ""
            sm = IMAGE_SIZE_OPT.search(opts)
            if re.search(r"\bfull\b", opts, re.IGNORECASE):
                # full-screen picture: a screen of its own, no text beside it
                full = load_image(src[m.end():], int(sm.group(1)) if sm else None, True)
                if full is not None:
                    pages.append({"image": full, "lines": [], "full": True})
                img, img_shown = None, True
                continue
            img = load_image(src[m.end():], int(sm.group(1)) if sm else None)
            img_shown = img is None
            continue
        align, lfont, sized = "left", font, False
        while True:
            m = LINE_TAG.match(src)
            if not m:
                break
            if m.group(2):
                if font_for_size:
                    lfont = font_for_size(int(m.group(2)))
                    sized = True
            else:
                align = "center"
            src = src[m.end():]
        if not src.strip():
            flush()
            img, img_shown = None, True
            continue
        maxw = width - 2 * margin - (img.width + margin if img else 0)
        if sized:
            # a [size] line shrinks until its longest word fits, rather than splitting it
            longest = max(src.split(), key=lambda w: lfont.getlength(w))
            while lfont.getlength(longest) > maxw and getattr(lfont, "size", 6) > 6:
                lfont = font_for_size(lfont.size - 1)
        for ln in wrap(src, lfont, maxw):
            h = line_h(lfont, spacing)
            used = sum(line_h(l[2], spacing) for l in lines)
            if lines and (len(lines) >= max_lines or (height and used + h > height)):
                flush()
            lines.append((ln, align, lfont))
    flush()
    return pages


# ---------- animation ----------
class Animator:
    FPS = 30

    def __init__(self, s, ov, preview_dir=None):
        self.ov = ov
        self.W, self.H = ov.width, ov.height
        self.anchor = "center" if s["Anchor"] == "center" else "block"
        self.max_lines = int(num(s, "MaxLines", 1, 10, int))
        spacing = int(num(s, "LineSpacing", 0, 20, int))
        self.margin = int(num(s, "Margin", 0, 50, int))
        self.font = load_font(int(num(s, "FontSize", 0, 64, int)), self.H,
                              self.max_lines, spacing, self.anchor)
        self.spacing = spacing
        self.fonts = {}
        self.colors = [color(s[k], DEFAULTS[k]) for k in ("Color1", "Color2", "Color3")]
        self.char_delay = num(s, "CharDelayMs", 0, 2000) / 1000.0
        self.scroll_time = num(s, "ScrollMs", 0, 5000) / 1000.0
        self.page_pause = num(s, "PagePauseSec", 0, 120)
        self.clear_pause = num(s, "ClearPauseMs", 0, 10000) / 1000.0
        self.preview_dir = preview_dir
        self.photo = None           # picture on the current screen
        self.photo_full = False     # full-screen picture, centered
        self.photo_level = 1.0      # 0..1 brightness, for the fade-in
        self.last_photo = None
        self.text_left = self.margin
        if preview_dir:
            self.char_delay = self.scroll_time = self.page_pause = self.clear_pause = 0

    def font_for_size(self, size):
        """Font for a [size=N] tag: same units as the Font Size setting, made
        smaller if needed so one line still fits the matrix height."""
        size = max(6, min(200, size))
        if size not in self.fonts:
            f = self.font
            try:
                for sz in range(size, 5, -1):
                    f = ImageFont.truetype(FONT_FILE, sz)
                    if line_h(f, self.spacing) <= self.H:
                        break
            except OSError:
                f = self.font
            self.fonts[size] = f
        return self.fonts[size]

    def positions(self, lines):
        hs = [line_h(l[2], self.spacing) for l in lines]
        if self.anchor == "center" and hs:
            y = (self.H - hs[-1]) / 2                 # typing line centered
            ys = [y]
            for h in reversed(hs[:-1]):
                y -= h
                ys.insert(0, y)
            return ys
        y = (self.H - sum(hs)) / 2                    # whole block centered
        ys = []
        for h in hs:
            ys.append(y)
            y += h
        return ys

    def color(self, i):
        return self.colors[i % len(self.colors)]

    def x_of(self, line):
        """Left edge for a line, inside the text area (right of any picture).
        A centered line is placed by its full width so it types without shifting."""
        text, align, font = line
        left = self.text_left
        if align == "center":
            return max(left, left + (self.W - self.margin - left - font.getlength(text)) / 2)
        return left

    def draw(self, items):
        img = Image.new("RGB", (self.W, self.H), (0, 0, 0))
        if self.photo is not None:
            ph = self.photo
            if self.photo_level < 1:
                ph = Image.blend(Image.new("RGB", ph.size), ph, self.photo_level)
            x = (self.W - ph.width) // 2 if self.photo_full else 0
            img.paste(ph, (x, (self.H - ph.height) // 2))
        d = ImageDraw.Draw(img)
        for text, x, y, c, font in items:
            d.text((round(x), round(y)), text, font=font, fill=c)
        self.ov.show(img)
        return img

    def wait(self, secs):
        end = time.time() + secs
        while not stop and time.time() < end:
            time.sleep(min(0.05, max(0, end - time.time())))

    def play_page(self, page, page_no):
        lines = page["lines"]
        self.photo = page["image"]
        self.photo_full = page.get("full", False)
        self.text_left = self.margin + (self.photo.width + self.margin
                                        if self.photo is not None and not self.photo_full else 0)
        if self.photo is not None and self.photo is not self.last_photo:
            steps = 1 if self.preview_dir else int(0.6 * self.FPS)   # fade the picture in
            for st in range(1, steps + 1):
                self.photo_level = st / steps
                self.draw([])
                if not self.preview_dir:
                    time.sleep(1.0 / self.FPS)
                if stop:
                    return
        self.photo_level = 1.0
        self.last_photo = self.photo
        done = []
        for idx, line in enumerate(lines):
            if stop:
                return
            if done and self.scroll_time > 0:             # slide earlier lines up
                old = self.positions(done)
                new = self.positions(done + [line])[:-1]
                steps = max(1, int(self.scroll_time * self.FPS))
                for st in range(1, steps + 1):
                    t = st / steps
                    t = t * t * (3 - 2 * t)
                    self.draw([(ln[0], self.x_of(ln), o + (nw - o) * t, self.color(k), ln[2])
                               for k, (ln, o, nw) in enumerate(zip(done, old, new))])
                    time.sleep(1.0 / self.FPS)
                    if stop:
                        return
            ys = self.positions(done + [line])
            base = [(ln[0], self.x_of(ln), ys[k], self.color(k), ln[2]) for k, ln in enumerate(done)]
            text, x = line[0], self.x_of(line)
            for c in range(1, len(text) + 1):             # type it, spaces included
                self.draw(base + [(text[:c], x, ys[-1], self.color(idx), line[2])])
                time.sleep(self.char_delay)
                if stop:
                    return
            done.append(line)
        img = self.draw([(ln[0], self.x_of(ln), y, self.color(k), ln[2])
                         for k, (ln, y) in enumerate(zip(done, self.positions(done)))])
        if self.preview_dir:
            img.resize((self.W * 4, self.H * 4), Image.NEAREST).save(
                os.path.join(self.preview_dir, "screen_%02d.png" % page_no))
        self.wait(self.page_pause)
        self.photo = None
        self.draw([])
        self.wait(self.clear_pause)


def write_status(**kw):
    try:
        tmp = STATUS_FILE + ".tmp"
        with open(tmp, "w") as f:
            json.dump(kw, f)
        os.replace(tmp, STATUS_FILE)
    except OSError:
        pass


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--loop", action="store_true", help="repeat until stopped")
    ap.add_argument("--text", help="text file (default: plugindata copy)")
    ap.add_argument("--preview", metavar="DIR",
                    help="dry run: save each full screen as a PNG, no FPP output")
    ap.add_argument("--size", default="192x64", help="matrix size for --preview")
    ap.add_argument("--images", help="pictures folder (default: plugindata copy)")
    args = ap.parse_args()

    if not args.preview:
        setup_logging()
        os.makedirs(DATA_DIR, exist_ok=True)
        lock = open(PID_FILE, "a+")
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError:
            log.info("Already running; ignoring Play")
            return
        lock.seek(0)
        lock.truncate()
        lock.write(str(os.getpid()))
        lock.flush()
    else:
        logging.basicConfig(level=logging.INFO)
        os.makedirs(args.preview, exist_ok=True)

    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGINT, _on_signal)

    s = load_settings()
    text_file = args.text or TEXT_FILE
    try:
        with open(text_file, encoding="utf-8", errors="replace") as f:
            raw = f.read()
    except OSError as e:
        log.error("Cannot read %s: %s", text_file, e)
        return 1

    preview = tuple(int(x) for x in args.size.lower().split("x")) if args.preview else None
    ov = Overlay(s["ModelName"], preview)
    try:
        ov.open()
    except Exception as e:
        log.error("%s", e)
        return 1

    anim = Animator(s, ov, args.preview)
    default_pic = int(num(s, "PictureSize", 0, 999, int)) or ov.height

    def picture(name, size=None, full=False):
        if full:
            # [image full]: fit the whole matrix (or `size` pixels tall), centered
            h = max(8, min(size or ov.height, ov.height))
            return load_picture(name, ov.width, h, args.images or IMAGES_DIR)
        # fits a square of `size` pixels: no taller than the matrix and no
        # wider than half of it, so there is always room for text beside it
        side = max(8, min(size or default_pic, ov.height))
        return load_picture(name, min(side, ov.width // 2), side, args.images or IMAGES_DIR)

    pages = build_pages(raw, anim.font, ov.width, anim.margin, anim.max_lines, picture,
                        anim.font_for_size, ov.height, anim.spacing)
    log.info("Playing %d screen(s) on '%s' (%dx%d, font %s)", len(pages), ov.model,
             ov.width, ov.height, getattr(anim.font, "size", "default"))
    if not pages:
        log.warning("Dedication text is empty")
        return 0

    ov.state(1)
    started = time.time()
    try:
        while not stop:
            pass_start = time.time()
            for i, p in enumerate(pages, 1):
                if stop:
                    break
                anim.play_page(p, i)
            if not stop and not args.preview:
                write_status(lastRunSeconds=round(time.time() - pass_start, 1),
                             screens=len(pages), finished=int(time.time()))
            if not args.loop or args.preview:
                break
    except Exception as e:
        log.error("Stopped: %s", e)
    finally:
        try:
            anim.photo = None
            anim.draw([])
        except Exception:
            pass
        ov.state(0)
        log.info("Finished after %.1f s", time.time() - started)
    return 0


if __name__ == "__main__":
    sys.exit(main() or 0)
