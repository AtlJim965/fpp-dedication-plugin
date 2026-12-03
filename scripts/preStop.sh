#!/bin/bash
# Stop a running dedication when fppd stops, so it doesn't keep posting frames.
PLUGIN_DIR="$(dirname "$(dirname "$(readlink -f "$0")")")"
"${PLUGIN_DIR}/commands/stop.sh"
exit 0
