#!/usr/bin/env bash
# Reel Studio launcher for Mac/Linux. Needs python3 and ffmpeg (Mac: brew install ffmpeg).
cd "$(dirname "$0")"
command -v ffmpeg >/dev/null || { echo "Install ffmpeg first (Mac: brew install ffmpeg)"; exit 1; }
[ -x .venv/bin/python ] || python3 -m venv .venv
export REEL_STUDIO_LAUNCHER=1
NB=""
while true; do
  .venv/bin/python -m studio.update
  .venv/bin/python -m pip install -q --disable-pip-version-check -r requirements.txt
  .venv/bin/python -m studio "$@" $NB
  [ $? -eq 3 ] || break      # 3 = updated from inside the app: start the new version
  NB="--no-browser"
done
