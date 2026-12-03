#!/bin/bash
# FPP Command "Dedication - Stop": ends a running dedication and clears the matrix.
: "${FPPDIR:=/opt/fpp}"
. "${FPPDIR}/scripts/common"
PID_FILE="${MEDIADIR}/plugindata/fpp-dedication-plugin/dedication.pid"

PID="$(cat "${PID_FILE}" 2>/dev/null)"
case "${PID}" in
    ''|*[!0-9]*) exit 0 ;;
esac
# Only signal it if that PID really is our script
if grep -q "dedication.py" "/proc/${PID}/cmdline" 2>/dev/null; then
    kill -TERM "${PID}" 2>/dev/null
fi
exit 0
