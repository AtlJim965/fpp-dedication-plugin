#!/bin/bash
# Playlist launcher for fpp-dedication-plugin. Pass --loop to repeat forever.
# fpp_install.sh copies this to /home/fpp/media/scripts with the real plugin path filled in.
exec /usr/bin/python3 "__PLUGIN_DIR__/dedication.py" "$@"
