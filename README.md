# fpp-dedication-plugin

An FPP plugin that types a dedication onto a Pixel Overlay model (such as a 192x64 LED matrix):

1. Text types letter by letter, left to right, wrapping on whole words.
2. When a line fills, the lines above slide up one line and typing continues on the next line.
3. After a full screen (3 lines by default) it pauses so people can read, clears, and continues with the rest of the text.

## Setup
1. Install from the Plugin Manager, then restart FPPD when asked (this registers the plugin's commands).
2. Go to **Content Setup → Dedication**, enter the text, set the overlay model name (default `LED Panels`) and press **Save Text**.
3. Press **Play Now** to try it.

In the text, a line break starts a new line on the matrix, a blank line starts a new screen, and a line that starts with `[center]` is centered, and `[size=N]` gives a line its own font size (same units as the Font Size setting). Tags combine: `[center][size=40]WELCOME`. A sized line shrinks if needed so its longest word fits, and a screen holds fewer lines when big lines would not fit the matrix height.

### Pictures
Upload photos in the **Pictures** box on the settings page, then put the tag on its own line:

```
[image]Mom
[center]Mary Smith
[center]1945 - 2019
```

The photo fades in on the left, fit to a square set by the **Picture size** setting (0 = matrix height); `[image size=40]Mom` sizes one photo on its own, and `[image full]Banner` shows a picture on a screen of its own, filling the matrix (fades in, then the reading pause). It is never taller than the matrix or wider than half of it, and the lines after it type out beside it, until the next blank line. Pictures are stored in `media/plugindata/fpp-dedication-plugin/images`.

## FPP Commands
- **Dedication - Play** (`Repeat`: keep going until stopped)
- **Dedication - Stop**

In a playlist, add a **Command** entry for *Dedication - Play* followed by a **Pause** at least as long as the
play time shown on the settings page.

## Preview without a matrix
`python3 dedication.py --preview /tmp/ded --text mytext.txt` saves each full screen as a PNG.

## Files
- Text: `media/plugindata/fpp-dedication-plugin/dedication.txt`
- Settings: `media/config/plugin.fpp-dedication-plugin`
- Log: `media/logs/plugin-fpp-dedication-plugin.log`

Uses the bulk overlay data API where FPP has it, and the overlay shared-memory buffer on older FPP.
