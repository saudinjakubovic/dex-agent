"""Dex Agent v0.7.0 - 20 extra real Windows tools."""
import ctypes
import hashlib
import os
import re
import shutil
import socket
import subprocess
import time
import zipfile
from pathlib import Path

import psutil
from guard import guard_path, is_system_path
from registry import tool


def _ps(cmd, timeout=20):
    r = subprocess.run(["powershell", "-NoProfile", "-Command", cmd], capture_output=True, text=True, timeout=timeout)
    return {"ok": r.returncode == 0, "exit": r.returncode, "stdout": r.stdout.strip()[:4000], "stderr": r.stderr.strip()[:1000]}


@tool("list_windows", "List visible top-level windows (title + process)", {}, category="sys")
def list_windows():
    ps = (
        "Get-Process | Where-Object {$_.MainWindowTitle -ne ''} | "
        "Select-Object Id, ProcessName, MainWindowTitle | ConvertTo-Json -Compress"
    )
    return _ps(ps)


@tool("focus_window", "Bring a window to front by process name or title", {"name": "string"}, category="sys")
def focus_window(name):
    ps = (
        "$p = Get-Process | Where-Object { $_.MainWindowTitle -like '*" + name + "*' -or $_.ProcessName -like '*" + name + "*' } | Select-Object -First 1; "
        "if ($p) { $sig = '[DllImport(\"user32.dll\")] public static extern bool SetForegroundWindow(IntPtr hWnd);'; "
        "$t = Add-Type -MemberDefinition $sig -Name Win -Namespace Native -PassThru; "
        "$t::SetForegroundWindow($p.MainWindowHandle) | Out-Null; Write-Output ('focused ' + $p.ProcessName) } else { Write-Output 'not_found' }"
    )
    return _ps(ps)


@tool("set_volume", "Set system volume (0-100)", {"level": "number"}, category="media")
def set_volume(level):
    try:
        lvl = max(0, min(100, int(level)))
    except Exception:
        return {"ok": False, "error": "level must be 0-100"}
    ps = (
        "$w = New-Object -ComObject WScript.Shell; "
        "1..50 | ForEach-Object { $w.SendKeys([char]174) }; "
        f"1..{int(lvl/2)} | ForEach-Object {{ $w.SendKeys([char]175) }}"
    )
    return _ps(ps)


@tool("mute_toggle", "Toggle system mute", {}, category="media")
def mute_toggle():
    return _ps("$w = New-Object -ComObject WScript.Shell; $w.SendKeys([char]173)")


@tool("lock_pc", "Lock the Windows workstation", {}, category="sys")
def lock_pc():
    try:
        ctypes.windll.user32.LockWorkStation()
        return {"ok": True, "locked": True}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("sleep_pc", "Put PC to sleep", {}, category="sys")
def sleep_pc():
    return _ps("rundll32.exe powrprof.dll,SetSuspendState 0,1,0", timeout=10)


@tool("list_services", "List running Windows services", {}, category="sys")
def list_services():
    ps = "Get-Service | Where-Object {$_.Status -eq 'Running'} | Select-Object Name, DisplayName | ConvertTo-Json -Compress"
    return _ps(ps)


@tool("restart_service", "Restart a Windows service by name", {"name": "string"}, destructive=True, category="sys")
def restart_service(name):
    return _ps(f"Restart-Service -Name '{name}' -Force", timeout=30)


@tool("wifi_info", "Show Wi-Fi profiles and connected network", {}, category="sys")
def wifi_info():
    a = _ps("netsh wlan show interfaces")
    b = _ps("netsh wlan show profiles")
    return {"interfaces": a.get("stdout", ""), "profiles": b.get("stdout", "")}


@tool("disk_health", "Check physical disks SMART/health status", {}, category="sys")
def disk_health():
    ps = "Get-PhysicalDisk | Select-Object FriendlyName, MediaType, HealthStatus, OperationalStatus, Size | ConvertTo-Json -Compress"
    return _ps(ps)


@tool("recycle_bin_size", "Check Recycle Bin size", {}, category="clean")
def recycle_bin_size():
    ps = (
        "$sh = New-Object -ComObject Shell.Application; "
        "$rb = $sh.NameSpace(10); $size = 0; $count = 0; "
        "foreach ($i in $rb.Items()) { $size += $i.Size; $count++ }; "
        "Write-Output ($count.ToString() + '|' + [math]::Round($size/1MB,2))"
    )
    r = _ps(ps)
    out = r.get("stdout", "")
    if "|" in out:
        c, mb = out.split("|", 1)
        return {"ok": True, "items": int(c), "mb": float(mb)}
    return r


@tool("empty_recycle_bin", "Empty the Windows Recycle Bin", {}, destructive=True, category="clean")
def empty_recycle_bin():
    return _ps("Clear-RecycleBin -Force -ErrorAction SilentlyContinue", timeout=30)


@tool("list_env_vars", "List environment variables", {}, category="sys")
def list_env_vars():
    return {"ok": True, "vars": dict(os.environ)}


@tool("recent_files", "List most recently modified files in Downloads/Desktop/Documents", {"limit": "number?"}, category="fs")
def recent_files(limit=20):
    roots = [
        Path(os.path.expandvars(r"%USERPROFILE%\Downloads")),
        Path(os.path.expandvars(r"%USERPROFILE%\Desktop")),
        Path(os.path.expandvars(r"%USERPROFILE%\Documents")),
    ]
    files = []
    for root in roots:
        if not root.exists():
            continue
        for p in root.rglob("*"):
            try:
                if p.is_file():
                    files.append((p.stat().st_mtime, str(p), p.stat().st_size))
            except Exception:
                pass
    files.sort(reverse=True)
    out = [{"path": f[1], "size_mb": round(f[2] / 1048576, 2), "mtime": f[0]} for f in files[:int(limit)]]
    return {"ok": True, "files": out}


@tool("add_startup", "Add an app to Windows startup (HKCU Run)", {"name": "string", "path": "string"}, destructive=True, category="sys")
def add_startup(name, path):
    ps = f"Set-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name '{name}' -Value '{path}'"
    return _ps(ps)


@tool("remove_startup", "Remove an app from Windows startup", {"name": "string"}, destructive=True, category="sys")
def remove_startup(name):
    ps = f"Remove-ItemProperty -Path 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run' -Name '{name}' -ErrorAction SilentlyContinue"
    return _ps(ps)


@tool("file_hash", "Compute SHA-256 and MD5 of a file", {"path": "string"}, category="fs")
def file_hash(path):
    guard_path(path, "read")
    p = Path(path)
    data = p.read_bytes()
    return {
        "ok": True,
        "path": str(p),
        "size_mb": round(len(data) / 1048576, 2),
        "sha256": hashlib.sha256(data).hexdigest(),
        "md5": hashlib.md5(data).hexdigest(),
    }


@tool("ping_host", "Ping a host and return latency", {"host": "string", "count": "number?"}, category="sys")
def ping_host(host, count=4):
    r = subprocess.run(f"ping -n {int(count)} {host}", shell=True, capture_output=True, text=True, timeout=20)
    return {"ok": r.returncode == 0, "stdout": r.stdout[:2000]}


@tool("port_check", "Check if a local TCP port is open/listening", {"port": "number"}, category="sys")
def port_check(port):
    try:
        port = int(port)
    except Exception:
        return {"ok": False, "error": "bad port"}
    s = socket.socket()
    s.settimeout(2)
    try:
        res = s.connect_ex(("127.0.0.1", port))
        return {"ok": True, "port": port, "open": res == 0}
    finally:
        s.close()


@tool("public_ip", "Get your public IP and basic network info", {}, category="sys")
def public_ip():
    import requests
    try:
        r = requests.get("https://api.ipify.org?format=json", timeout=10)
        return {"ok": True, "public_ip": r.json().get("ip")}
    except Exception as e:
        return {"ok": False, "error": str(e)}
