#!/usr/bin/env bash
# Linote launcher — works from any directory, and from the desktop file.
cd "$(dirname "$(readlink -f "$0")")" || exit 1
exec python3 main.py "$@"
