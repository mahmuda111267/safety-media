#!/bin/sh
cd "$(dirname "$0")"
python3 -m pip install --quiet pillow 2>/dev/null || python3 -m pip install --quiet --user pillow
python3 app.py
