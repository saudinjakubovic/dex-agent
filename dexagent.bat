@echo off
title Dex Agent - live log
cd /d "%~dp0"
if not exist daemon\main.py (
  echo [DEX] daemon\main.py not found. Run from repo root.
  pause
  exit /b 1
)
python daemon\main.py
pause
