@echo off
setlocal EnableExtensions
title Dex Agent v1.1.0 - live log
cd /d "%~dp0"
set PYTHONUNBUFFERED=1

echo.
echo  ============================================================
echo    DEX AGENT v1.1.0  -  LOCAL PC AGENT
echo    No token needed - extension auto-connects to localhost.
echo  ============================================================
echo.

where python >nul 2>nul
if %errorlevel%==0 (
  set "PY_CMD=python"
  goto :have_python
)
where py >nul 2>nul
if %errorlevel%==0 (
  set "PY_CMD=py"
  goto :have_python
)

echo [DEX] Python not found. Downloading Python 3.12...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { Invoke-WebRequest -Uri 'https://www.python.org/ftp/python/3.12.7/python-3.12.7-amd64.exe' -OutFile \"$env:TEMP\python3.exe\" -UseBasicParsing; Start-Process -Wait -FilePath \"$env:TEMP\python3.exe\" -ArgumentList '/quiet InstallAllUsers=0 PrependPath=1'; exit 0 } catch { Write-Host $_.Exception.Message; exit 1 }"
if errorlevel 1 (
  echo [DEX] Python install failed. Install manually: https://www.python.org/downloads/
  pause
  exit /b 1
)

where python >nul 2>nul
if %errorlevel%==0 (
  set "PY_CMD=python"
  goto :have_python
)
where py >nul 2>nul
if %errorlevel%==0 (
  set "PY_CMD=py"
  goto :have_python
)

echo [DEX] Python installed but not found in PATH. Close this window, open a new one, and run again.
pause
exit /b 1

:have_python
echo [DEX] Python:
%PY_CMD% --version

if not exist daemon\main.py (
  echo [DEX] daemon\main.py not found. Run from repo root.
  pause
  exit /b 1
)

echo [DEX] Checking dependencies...
%PY_CMD% -c "import websockets, psutil, requests" >nul 2>nul
if errorlevel 1 (
  echo [DEX] Installing requirements...
  %PY_CMD% -m pip install --upgrade pip >nul 2>nul
  %PY_CMD% -m pip install -r daemon\requirements.txt
  if errorlevel 1 (
    echo [DEX] pip install failed. Check internet / Python.
    pause
    exit /b 1
  )
)

echo [DEX] Starting daemon...
%PY_CMD% daemon\main.py
set EXITCODE=%errorlevel%
echo.
echo [DEX] daemon stopped. Exit code: %EXITCODE%
pause