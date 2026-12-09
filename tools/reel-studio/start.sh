#!/usr/bin/env bash
# Reel Studio launcher for Mac/Linux. Needs python3 and ffmpeg (Mac: brew install ffmpeg).
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "Install ffmpeg first (Mac: brew install ffmpeg)"; exit 1; }
[ -x .venv/bin/python ] || python3 -m venv .venv
.venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
exec .venv/bin/python -m studio "$@"
