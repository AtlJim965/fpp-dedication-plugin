#!/bin/bash
# fpp-dedication-plugin install script (runs as root; safe to run repeatedly)

. ${FPPDIR}/scripts/common
PLUGIN_DIR="$(dirname "$(dirname "$(readlink -f "$0")")")"
DATA_DIR="${MEDIADIR}/plugindata/fpp-dedication-plugin"

chmod +x "${PLUGIN_DIR}/dedication.py" "${PLUGIN_DIR}"/commands/*.sh "${PLUGIN_DIR}"/scripts/*.sh

# The dedication text lives in plugindata so updates and reinstalls keep it
mkdir -p "${DATA_DIR}"
[ -f "${DATA_DIR}/dedication.txt" ] || cp "${PLUGIN_DIR}/dedication.txt" "${DATA_DIR}/dedication.txt"
chown -R fpp:fpp "${DATA_DIR}"

# FPP 9 and older ignore pluginInfo.json "dependencies"; install the same
# Debian packages here, guarded so it's a no-op when they're already present.
python3 -c "import PIL" 2>/dev/null || apt-get install -y python3-pil
[ -f /usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf ] || apt-get install -y fonts-dejavu-core

# commands/descriptions.json is only read when fppd starts, and this plugin
# has no callbacks script, so ask for a restart to register the commands.
setSetting restartFlag 1
exit 0
