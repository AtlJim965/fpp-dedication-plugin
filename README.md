# fpp-dedication-plugin

Types a dedication onto a Pixel Overlay Model (default "LED Panels", 192x64):

1. Text types left to right, starting at the vertical center, wrapping on whole words.
2. When a line fills, earlier lines slide up one line and typing continues on the next line.
3. After 3 lines: pause to read, clear, continue with the rest of the file.

## Edit the text
Upload `dedication.txt` with File Manager > Uploads (it lives at `/home/fpp/media/upload/dedication.txt`).
- A line break forces a new line on the matrix.
- A blank line forces a new screen.

## Settings
`/home/fpp/media/config/dedication.json`: colors (cycle per line), speeds, pause, font, `anchor`:
- `center`: typing row stays at the vertical center (lines above it). Smaller font so 3 lines fit above center.
- `block`: the whole block stays centered. Allows a bigger font.
Default is `block`. `font_size: 0` picks the largest size that fits.

## Use in a playlist
Add a **Script** entry: `Dedication.sh` (blocking). It plays the whole file once and turns the overlay off.
Arguments: `--loop` to repeat forever.

## Preview without a matrix
`python3 dedication.py --preview /tmp/ded` saves each full screen as a PNG.
