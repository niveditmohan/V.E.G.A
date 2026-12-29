#!/usr/bin/env sh
# Optional CAD engine (build123d) for macOS / Linux, installed into its own virtual environment (.venv_cad).
cd "$(dirname "$0")" || exit 1
python3 -c 'import sys; sys.exit(0 if (3,11)<=sys.version_info[:2]<=(3,14) else 1)' || { echo "build123d 0.14 needs Python 3.11 to 3.14."; exit 1; }
[ -x .venv_cad/bin/python ] || python3 -m venv .venv_cad || exit 1
.venv_cad/bin/python -m pip install --upgrade pip && .venv_cad/bin/python -m pip install -r requirements-cad.txt || exit 1
.venv_cad/bin/python tests/smoke_build123d.py || exit 1
echo "Done. Start Vega with ./start_vega.sh"
