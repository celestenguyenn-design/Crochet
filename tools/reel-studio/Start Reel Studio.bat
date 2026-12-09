@echo off
title Reel Studio
cd /d "%~dp0"
python -c "import sys" >nul 2>nul
if errorlevel 1 (
  echo Python isn't installed yet. Opening the download page: install it and tick "Add python.exe to PATH".
  start https://www.python.org/downloads/
  pause
  exit /b
)
where ffmpeg >nul 2>nul
if errorlevel 1 (
  echo Installing ffmpeg ^(the free video engine^)...
  winget install -e --id Gyan.FFmpeg --accept-source-agreements --accept-package-agreements
  echo.
  echo Done. Close this window and double-click "Start Reel Studio" again.
  pause
  exit /b
)
if not exist ".venv\Scripts\python.exe" (
  echo First run: setting things up, this takes a few minutes...
  python -m venv .venv
)
".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
".venv\Scripts\python.exe" -m studio %*
pause
