@echo off
title Reel Studio
cd /d "%~dp0"
rem --- find Python 3.12 (the version every add-on supports); install it with Python's install manager if needed
set "PY="
py -3.12 -c "import sys" >nul 2>nul && set "PY=py -3.12"
if not defined PY (
  where py >nul 2>nul
  if not errorlevel 1 (
    echo Installing Python 3.12 for Reel Studio...
    py install 3.12
    py -3.12 -c "import sys" >nul 2>nul && set "PY=py -3.12"
  )
)
if not defined PY (
  python -c "import sys; assert sys.version_info >= (3, 10)" >nul 2>nul && set "PY=python"
)
if not defined PY (
  echo Python isn't installed yet. Opening the download page: install it, answer y to its questions,
  echo then double-click Start Reel Studio again.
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
  %PY% -m venv .venv
)
set "REEL_STUDIO_LAUNCHER=1"
set "NB="
rem --- everything below sits in one ( ) block: Windows reads it in one go, so the updater
rem --- can safely replace this file while it runs. Exit code 3 = "updated, start me again".
:run
(
  ".venv\Scripts\python.exe" -m studio.update
  ".venv\Scripts\python.exe" -m pip install -q --disable-pip-version-check -r requirements.txt
  ".venv\Scripts\python.exe" -m studio %* %NB%
  if errorlevel 3 if not errorlevel 4 (
    set "NB=--no-browser"
    goto run
  )
  pause
  exit /b
)
