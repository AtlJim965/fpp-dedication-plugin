#!/usr/bin/env python3
"""
fpp-dedication-plugin
Types a text file onto an FPP Pixel Overlay Model, three lines at a time:
  - each line is typed left to right, wrapping on whole words
  - when a line is full, earlier lines slide up one line and typing
    continues on the next line
  - after max_lines lines: pause, clear, continue with the rest of the file
Text file formatting:
  - a single line break in the file forces a new line on the matrix
  - a blank line forces a new screen
"""
import argparse, fcntl, json, mmap, os, signal, sys, time
import urllib.parse, urllib.request
from PIL import Image, ImageDraw, ImageFont

MEDIA = "/home/fpp/media"
PLUGIN_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_FILE = os.path.join(MEDIA, "config", "dedication.json")

DEFAULTS = {
    "model": "LED Panels",
    "width": 192,
    "height": 64,
    "text_file": os.path.join(MEDIA, "upload", "dedication.txt"),
    "font": "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "font_size": 0,            # 0 = largest size that fits max_lines
    "line_spacing": 1,         # extra pixels between lines
    "max_lines": 3,
    "anchor": "block",         # "center": typing row stays at vertical center
                               # "block":  the whole block stays centered
    "margin": 2,               # left/right margin in pixels
    "line_colors": [[255, 0, 0], [255, 255, 255], [0, 200, 0]],
    "background": [0, 0, 0],
    "char_delay": 0.06,        # seconds per typed character
    "scroll_time": 0.35,       # seconds for the slide-up
    "page_pause": 5.0,         # seconds to read a full screen
    "clear_pause": 0.6,        # seconds of blank screen between screens
    "fps": 40,
    "overlay_state": 1,        # 1 = Enabled (opaque), 3 = transparent RGB
    "shm_path": ""             # blank = /dev/shm/FPP-Model-Data-<model_with_underscores>
}

stop = False
def _on_signal(sig, frame):
    global stop
    stop = True

def load_config():
    cfg = dict(DEFAULTS)
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE) as f:
            cfg.update(json.load(f))
    return cfg

# ---------- FPP overlay output ----------
class Overlay:
    def __init__(self, cfg, dry_run=False):
        self.cfg, self.dry = cfg, dry_run
        self.size = cfg["width"] * cfg["height"] * 3
        self.mm = None
        if dry_run:
            return
        path = cfg["shm_path"] or "/dev/shm/FPP-Model-Data-" + cfg["model"].replace(" ", "_")
        if not os.path.exists(path):
            sys.exit(f"Overlay buffer not found: {path} (check model name / shm_path)")
        self.fd = open(path, "r+b")
        self.mm = mmap.mmap(self.fd.fileno(), 0)
        if len(self.mm) < self.size:
            sys.exit(f"Buffer {path} is {len(self.mm)} bytes, expected {self.size}; check width/height")

    def state(self, value):
        if self.dry:
            return
        model = urllib.parse.quote(self.cfg["model"])
        req = urllib.request.Request(
            f"http://localhost/api/overlays/model/{model}/state",
            data=json.dumps({"State": value}).encode(), method="PUT",
            headers={"Content-Type": "application/json"})
        try:
            urllib.request.urlopen(req, timeout=3).read()
        except Exception as e:
            print(f"Warning: could not set overlay state: {e}", file=sys.stderr)

    def show(self, img):
        if self.mm:
            self.mm.seek(0)
            self.mm.write(img.tobytes())

    def close(self):
        if self.mm:
            self.mm.close(); self.fd.close()

# ---------- text layout ----------
def text_w(font, s):
    return font.getlength(s)

def line_h(font, spacing):
    a, d = font.getmetrics()
    return a + d + spacing

def load_font(cfg):
    try:
        if cfg["font_size"] > 0:
            return ImageFont.truetype(cfg["font"], cfg["font_size"])
        H, n = cfg["height"], cfg["max_lines"]
        for size in range(40, 5, -1):
            f = ImageFont.truetype(cfg["font"], size)
            L = line_h(f, cfg["line_spacing"])
            need = (2 * n - 1) * L if cfg["anchor"] == "center" else n * L
            if need <= H:
                return f
        return ImageFont.truetype(cfg["font"], 6)
    except OSError:
        print("Font not found, using built-in font", file=sys.stderr)
        return ImageFont.load_default()

def wrap(text, font, maxw):
    words, lines, cur = text.split(), [], ""
    for w in words:
        trial = w if not cur else cur + " " + w
        if text_w(font, trial) <= maxw:
            cur = trial
            continue
        if cur:
            lines.append(cur)
        # word longer than the screen: hard-break it
        while text_w(font, w) > maxw:
            i = len(w)
            while i > 1 and text_w(font, w[:i]) > maxw:
                i -= 1
            lines.append(w[:i]); w = w[i:]
        cur = w
    if cur:
        lines.append(cur)
    return lines

def build_pages(raw, font, maxw, max_lines):
    pages, page = [], []
    for src in raw.splitlines():
        if not src.strip():                 # blank line = new screen
            if page:
                pages.append(page); page = []
            continue
        for ln in wrap(src, font, maxw):
            page.append(ln)
            if len(page) == max_lines:
                pages.append(page); page = []
    if page:
        pages.append(page)
    return pages

def positions(n, cfg, L):
    H = cfg["height"]
    if cfg["anchor"] == "center":
        cy = (H - L) / 2                     # typing row centered vertically
        return [cy - (n - 1 - i) * L for i in range(n)]
    top = (H - n * L) / 2
    return [top + i * L for i in range(n)]

# ---------- animation ----------
class Animator:
    def __init__(self, cfg, overlay, preview_dir=None):
        self.cfg, self.ov = cfg, overlay
        self.font = load_font(cfg)
        self.L = line_h(self.font, cfg["line_spacing"])
        self.bg = tuple(cfg["background"])
        self.colors = [tuple(c) for c in cfg["line_colors"]] or [(255, 255, 255)]
        self.dt = 1.0 / cfg["fps"]
        self.preview_dir = preview_dir
        self.frame_no = 0

    def draw(self, items):
        img = Image.new("RGB", (self.cfg["width"], self.cfg["height"]), self.bg)
        d = ImageDraw.Draw(img)
        for text, y, color in items:
            d.text((self.cfg["margin"], round(y)), text, font=self.font, fill=color)
        self.ov.show(img)
        return img

    def wait(self, secs):
        end = time.time() + secs
        while not stop and time.time() < end:
            time.sleep(min(0.05, max(0, end - time.time())))

    def color(self, i):
        return self.colors[i % len(self.colors)]

    def play_page(self, lines, page_no):
        done = []                            # finished lines on screen
        for idx, line in enumerate(lines):
            if stop: return
            n = len(done) + 1
            # slide earlier lines up to make room
            if done:
                old = positions(len(done), self.cfg, self.L)
                new = positions(n, self.cfg, self.L)[:-1]
                steps = max(1, int(self.cfg["scroll_time"] / self.dt))
                for s in range(1, steps + 1):
                    t = s / steps; t = t * t * (3 - 2 * t)   # ease in/out
                    self.draw([(txt, o + (nw - o) * t, self.color(k))
                               for k, (txt, o, nw) in enumerate(zip(done, old, new))])
                    time.sleep(self.dt)
                    if stop: return
            ys = positions(n, self.cfg, self.L)
            base = [(txt, ys[k], self.color(k)) for k, txt in enumerate(done)]
            # type the new line left to right
            for c in range(1, len(line) + 1):
                self.draw(base + [(line[:c], ys[-1], self.color(idx))])
                time.sleep(self.cfg["char_delay"])
                if stop: return
            done.append(line)
        img = self.draw([(txt, y, self.color(k))
                         for k, (txt, y) in enumerate(zip(done, positions(len(done), self.cfg, self.L)))])
        if self.preview_dir:
            img.resize((img.width * 4, img.height * 4), Image.NEAREST).save(
                os.path.join(self.preview_dir, f"screen_{page_no:02d}.png"))
        self.wait(self.cfg["page_pause"])
        self.draw([])
        self.wait(self.cfg["clear_pause"])

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--text", help="text file (overrides config)")
    ap.add_argument("--loop", action="store_true", help="repeat forever")
    ap.add_argument("--preview", metavar="DIR", help="dry run: save each full screen as PNG, no FPP output")
    args = ap.parse_args()

    cfg = load_config()
    if args.text:
        cfg["text_file"] = args.text
    if args.preview:
        cfg["char_delay"] = cfg["scroll_time"] = cfg["page_pause"] = cfg["clear_pause"] = 0
        os.makedirs(args.preview, exist_ok=True)

    lock = open("/tmp/fpp-dedication.lock", "w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        sys.exit("Dedication is already running")

    signal.signal(signal.SIGTERM, _on_signal)
    signal.signal(signal.SIGINT, _on_signal)

    with open(cfg["text_file"], encoding="utf-8") as f:
        raw = f.read()

    ov = Overlay(cfg, dry_run=bool(args.preview))
    anim = Animator(cfg, ov, args.preview)
    pages = build_pages(raw, anim.font, cfg["width"] - 2 * cfg["margin"], cfg["max_lines"])
    print(f"Font size {getattr(anim.font, 'size', '?')}, {len(pages)} screen(s)")
    ov.state(cfg["overlay_state"])
    try:
        while not stop:
            for i, p in enumerate(pages, 1):
                if stop: break
                anim.play_page(p, i)
            if not args.loop or args.preview:
                break
    finally:
        anim.draw([])
        ov.state(0)
        ov.close()

if __name__ == "__main__":
    main()
