#!/usr/bin/env sh
# macOS / Linux launcher. Windows users can use start_vega.bat instead (or: py start_vega.py)
cd "$(dirname "$0")" && exec python3 start_vega.py "$@"
