@echo off
title Dex Agent v0.6.1 - live log
cd /d "%~dp0"
set PYTHONUNBUFFERED=1
if not exist daemon\main.py (
  echo [DEX] daemon\main.py not found.
  pause
  exit /b 1
)
python -c "import websockets, psutil" 2>nul
if errorlevel 1 (
  echo [DEX] installing requirements...
  python -m pip install -r daemon\requirements.txt
)
python daemon\main.py
pause
