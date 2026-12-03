#!/bin/bash
# FPP Command "Dedication - Play". fppd waits for this script, so start the
# animation in the background and return right away.
: "${FPPDIR:=/opt/fpp}"
. "${FPPDIR}/scripts/common"       # sets LOGDIR, MEDIADIR
PLUGIN_DIR="$(dirname "$(dirname "$(readlink -f "$0")")")"
PLUGIN_LOG="${LOGDIR}/plugin-fpp-dedication-plugin.log"

ARGS=()
[ "$1" = "true" ] && ARGS+=(--loop)

export LOGDIR MEDIADIR
nohup /usr/bin/python3 "${PLUGIN_DIR}/dedication.py" "${ARGS[@]}" >> "${PLUGIN_LOG}" 2>&1 < /dev/null &
exit 0
