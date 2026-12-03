#!/bin/bash
# fpp-dedication-plugin uninstall script (safe to run repeatedly)

. ${FPPDIR}/scripts/common
PLUGIN_DIR="$(dirname "$(dirname "$(readlink -f "$0")")")"

# Stop a running dedication so it doesn't outlive the plugin
[ -x "${PLUGIN_DIR}/commands/stop.sh" ] && "${PLUGIN_DIR}/commands/stop.sh"

# Remove the commands from fppd's list
setSetting restartFlag 1

# Keep the text and settings across a Reinstall (FPP 10.4+), remove them otherwise
if [ "${FPP_PLUGIN_REINSTALL:-0}" != "1" ]; then
    rm -rf "${MEDIADIR}/plugindata/fpp-dedication-plugin"
    rm -f "${MEDIADIR}/config/plugin.fpp-dedication-plugin"
fi
exit 0
