#!/bin/bash
PLUGIN_DIR="$(dirname "$(dirname "$(readlink -f "$0")")")"
MEDIA=/home/fpp/media

# Playlist "Script" entry launcher
sed "s|__PLUGIN_DIR__|$PLUGIN_DIR|" "$PLUGIN_DIR/scripts/Dedication.sh" > "$MEDIA/scripts/Dedication.sh"
chmod +x "$MEDIA/scripts/Dedication.sh" "$PLUGIN_DIR/dedication.py"

# Config and text are kept outside the plugin so updates don't overwrite them
[ -f "$MEDIA/config/dedication.json" ] || cp "$PLUGIN_DIR/dedication.json" "$MEDIA/config/dedication.json"
[ -f "$MEDIA/upload/dedication.txt" ] || cp "$PLUGIN_DIR/dedication.txt" "$MEDIA/upload/dedication.txt"
chown fpp:fpp "$MEDIA/scripts/Dedication.sh" "$MEDIA/config/dedication.json" "$MEDIA/upload/dedication.txt" 2>/dev/null

# Dependencies
python3 -c "import PIL" 2>/dev/null || { sudo apt-get update && sudo apt-get install -y python3-pil; }
[ -f /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf ] || sudo apt-get install -y fonts-dejavu-core
