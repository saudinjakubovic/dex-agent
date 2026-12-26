@echo off
title Dex Agent v0.9.9 - live log
cd /d "%~dp0"
set PYTHONUNBUFFERED=1
cls
echo.
echo  ============================================================
echo    DEX AGENT v0.9.9  -  LOCAL PC AGENT
echo    Token auto-copies to clipboard on start.
echo    7 AI hosts: DeepSeek, ChatGPT, Claude, Gemini, Grok,
echo                Perplexity, Copilot.
echo  ============================================================
echo.
if not exist daemon\main.py (
  echo [DEX] daemon\main.py not found. Run from repo root.
  pause
  exit /b 1
)
python -c "import websockets, psutil, requests" 2>nul
if errorlevel 1 (
  echo [DEX] installing requirements...
  python -m pip install -r daemon\requirements.txt
)
python daemon\main.py
echo.
echo [DEX] daemon stopped. Press any key to close.
pause
