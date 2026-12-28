@echo off
setlocal EnableExtensions
title Dex Agent v1.1.0 - live log
cd /d "%~dp0"
set PYTHONUNBUFFERED=1

REM ---- flags ----
set SHOW_TOKEN=0
set NO_BANNER=0
if /I "%~1"=="--show-token" set SHOW_TOKEN=1
if /I "%~1"=="--no-banner" set NO_BANNER=1

if "%NO_BANNER%"=="0" (
  cls
  echo.
  echo  ============================================================
  echo    DEX AGENT v1.1.0  -  LOCAL PC AGENT
  echo    No token needed - extension auto-connects to localhost.
  echo    Keep this window open. Close it to stop the daemon.
  echo  ============================================================
  echo.
)

REM ---- find python ----
set PY_CMD=
where python >nul 2>nul && set PY_CMD=python
if "%PY_CMD%"=="" (
  where py >nul 2>nul && set PY_CMD=py
)
if "%PY_CMD%"=="" (
  echo [DEX] Python not found. Downloading official Python 3.12 installer...
  set PY_URL=https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe
  set PY_INST=%TEMP%\python-3.12.7-amd64.exe
  powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -Uri '%PY_URL%' -OutFile '%PY_INST%' -UseBasicParsing } catch { exit 1 }"
  if errorlevel 1 (
    echo [DEX] Could not download Python. Install manually: https://www.python.org/downloads/
    pause
    exit /b 1
  )
  echo [DEX] Installing Python 3.12 silently...
  "%PY_INST%" /quiet InstallAllUsers=0 PrependPath=1 Include_test=0
  echo [DEX] Python installed. Re-checking...
  where python >nul 2>nul && set PY_CMD=python
  if "%PY_CMD%"=="" (
    where py >nul 2>nul && set PY_CMD=py
  )
  if "%PY_CMD%"=="" (
    echo [DEX] Python still not found in PATH. Close this window, open a new one, and run again.
    pause
    exit /b 1
  )
)

echo [DEX] Python: %PY_CMD%
%PY_CMD% --version

REM ---- install deps if missing ----
if not exist daemon\requirements.txt (
  echo [DEX] daemon\requirements.txt missing. Run from repo root.
  pause
  exit /b 1
)
%PY_CMD% -c "import websockets, psutil, requests, PIL" >nul 2>nul
if errorlevel 1 (
  echo [DEX] Installing requirements...
  %PY_CMD% -m pip install --upgrade pip >nul 2>nul
  %PY_CMD% -m pip install -r daemon\requirements.txt
  if errorlevel 1 (
    echo [DEX] pip install failed. Check your internet connection.
    pause
    exit /b 1
  )
)

REM ---- port check (8765 busy? fallback 8766/8767) ----
if "%SHOW_TOKEN%"=="0" (
  for /f "usebackq delims=" %%P in (`%PY_CMD% -c "import socket,sys; s=socket.socket(); p=8765; 
for port in (8765,8766,8767): 
  try:
    s.bind(('127.0.0.1',port)); print(port); s.close(); sys.exit(0)
  except OSError: continue
print(0)"`) do set DEX_PORT=%%P
  if "%DEX_PORT%"=="0" (
    echo [DEX] Ports 8765-8767 are busy. Close old Dex Agent windows first.
    pause
    exit /b 1
  )
  echo [DEX] Using port %DEX_PORT%
  set DEXAGENT_PORT=%DEX_PORT%
) else (
  set DEXAGENT_PORT=8765
)

REM ---- optional debug: print token only ----
if "%SHOW_TOKEN%"=="1" (
  %PY_CMD% -c "import sys; sys.path.insert(0,'daemon'); import config; print(config.CONFIG.token)"
  pause
  exit /b 0
)

REM ---- run daemon ----
echo [DEX] Starting daemon...
%PY_CMD% daemon\main.py
echo.
echo [DEX] daemon stopped. Press any key to close.
pause
