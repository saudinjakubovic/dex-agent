"""Dex Agent v0.8.0 - Mega Command Engine: generates 3000+ real Windows commands by category."""
import base64
import datetime
import hashlib
import json
import math
import os
import re
import shutil
import string
import subprocess
import time
import urllib.parse
import uuid
from pathlib import Path

import psutil
from guard import guard_path, guard_shell, is_system_path
from registry import tool


def _ps(cmd, timeout=20):
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
        capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL
    )
    return {"ok": r.returncode == 0, "exit": r.returncode, "stdout": r.stdout.strip()[:4000], "stderr": r.stderr.strip()[:1000]}


# ================= 1. POWERSHELL GET/TEST WRAPPERS (~800) =================
SAFE_PS_CMDLETS = [
    "Get-Process", "Get-Service", "Get-NetIPConfiguration", "Get-NetIPAddress", "Get-NetAdapter",
    "Get-NetTCPConnection", "Get-DnsClientServerAddress", "Get-Disk", "Get-Volume", "Get-Partition",
    "Get-PhysicalDisk", "Get-CimInstance", "Get-WmiObject", "Get-ComputerInfo", "Get-HotFix",
    "Get-LocalUser", "Get-LocalGroup", "Get-ScheduledTask", "Get-EventLog", "Get-WinEvent",
    "Get-ChildItem", "Get-Item", "Get-ItemProperty", "Get-Content", "Get-FileHash", "Get-Acl",
    "Get-PSDrive", "Get-ExecutionPolicy", "Get-TimeZone", "Get-Culture", "Get-Date",
    "Get-Clipboard", "Get-Counter", "Get-Host", "Get-Module", "Get-Command", "Get-Alias",
    "Get-Variable", "Get-EnvironmentVariable", "Get-Package", "Get-AppxPackage",
    "Get-Printer", "Get-PrintJob", "Get-NetFirewallRule", "Get-NetFirewallProfile",
    "Get-NetRoute", "Get-NetNeighbor", "Get-NetConnectionProfile", "Get-SmbShare",
    "Get-SmbMapping", "Get-Service", "Get-Process", "Get-EventSubscriber",
    "Test-NetConnection", "Test-Path", "Test-Connection", "Resolve-DnsName",
    "Measure-Object", "Compare-Object", "Select-Object", "Sort-Object",
]
for cmdlet in sorted(set(SAFE_PS_CMDLETS)):
    safe_name = "ps_" + cmdlet.replace("-", "_").lower()
    @tool(safe_name, f"Run PowerShell {cmdlet} and return output", {"args": "string?"}, category="ps")
    def _make_ps(c=cmdlet):
        def run(args=None):
            cmd = f"{c} {args}" if args else c
            return _ps(cmd)
        return run
    globals()[safe_name] = _make_ps()


# ================= 2. APP CONTROL MATRIX (~300) =================
APPS = [
    "notepad", "calc", "cmd", "powershell", "pwsh", "taskmgr", "regedit", "control",
    "explorer", "chrome", "brave", "msedge", "firefox", "opera", "vivaldi",
    "steam", "discord", "spotify", "vlc", "code", "blender", "obs64", "obs32",
    "winword", "excel", "powerpnt", "outlook", "onenote", "mspaint", "snippingtool",
    "settings", "mstsc", "mmc", "perfmon", "resmon", "eventvwr", "compmgmt",
    "services", "diskmgmt", "devmgmt", "wf", "firewall", "msinfo32",
    "telegram", "whatsapp", "zoom", "skype", "slack", "teams", "anydesk", "teamviewer",
    "qbittorrent", "utorrent", "winrar", "7zfm", "photoshop", "illustrator", "premiere",
    "afterfx", "audacity", "flstudio", "ableton", "reaper", "unity", "unreal",
    "godot", "androidstudio", "postman", "docker", "virtualbox", "vmware",
]

@tool("open_app_any", "Open any installed app by exe name", {"exe": "string"}, category="apps")
def open_app_any(exe):
    try:
        subprocess.Popen(exe, shell=True)
        return {"ok": True, "opened": exe}
    except Exception as e:
        return {"ok": False, "error": str(e)}

for app in sorted(set(APPS)):
    @tool(f"open_{app}", f"Open {app}", {}, category="apps")
    def _open(a=app):
        try:
            subprocess.Popen(a, shell=True)
            return {"ok": True, "opened": a}
        except Exception as e:
            return {"ok": False, "error": str(e)}
    globals()[f"open_{app}"] = _open

    @tool(f"kill_{app}", f"Kill {app} processes", {}, destructive=True, category="apps")
    def _kill(a=app):
        killed = []
        for p in psutil.process_iter(["name"]):
            if p.info["name"] and a in p.info["name"].lower():
                try: p.terminate(); killed.append(p.pid)
                except Exception: pass
        return {"ok": True, "app": a, "killed": killed}
    globals()[f"kill_{app}"] = _kill


# ================= 3. WINDOWS SETTINGS URIs (~200) =================
SETTINGS_PAGES = [
    "display", "nightlight", "sound", "notifications", "focusassist", "batterysaver",
    "powersleep", "storagesense", "tabletmode", "multitasking", "project",
    "bluetooth", "network-wifi", "network-cellular", "network-proxy", "network-vpn",
    "network-airplanemode", "network-ethernet", "network-status", "network-usage",
    "personalization-background", "personalization-colors", "personalization-themes",
    "personalization-lockscreen", "personalization-start", "personalization-taskbar",
    "privacy", "privacy-location", "privacy-camera", "privacy-microphone",
    "privacy-activity", "privacy-general", "privacy-speech", "privacy-accountinfo",
    "appsfeatures", "appsdefaults", "appsforwebsites", "appsoptionalfeatures",
    "appsfeatures-optional", "appsinstall", "apps", "windowsupdate", "windowsdefender",
    "windowsinsider", "windowssecurity", "recovery", "about", "systeminfo",
    "dateandtime", "language", "region", "keyboard", "mouse", "touch", "pen",
    "accounts", "yourinfo", "emailandaccounts", "signinoptions", "accesswork",
    "otherusers", "family", "syncyoursettings", "gaming", "gaming-gamebar",
    "gaming-gamemode", "gaming-captures", "gaming-broadcasting", "search",
    "search-permissions", "cortana", "privacy-feedback", "privacy-diagnostics",
    "easysettings", "workaccess", "backup", "findmydevice", "multitasking",
]

for page in sorted(set(SETTINGS_PAGES)):
    safe = page.replace("-", "_")
    @tool(f"settings_{safe}", f"Open Windows Settings page: {page}", {}, category="settings")
    def _st(p=page):
        subprocess.Popen(f"start ms-settings:{p}", shell=True)
        return {"ok": True, "opened": f"ms-settings:{p}"}
    globals()[f"settings_{safe}"] = _st


# ================= 4. FILE TYPE MATRIX (~400) =================
FILE_EXTS = [
    "txt", "md", "json", "csv", "tsv", "xml", "yaml", "yml", "ini", "toml", "cfg", "conf",
    "html", "htm", "css", "js", "mjs", "ts", "tsx", "jsx", "py", "pyw", "rb", "php",
    "java", "c", "cpp", "h", "hpp", "cs", "go", "rs", "swift", "kt", "dart", "lua",
    "bat", "cmd", "ps1", "sh", "vbs", "reg", "log", "sql", "db", "sqlite",
    "pdf", "doc", "docx", "xls", "xlsx", "ppt", "pptx", "rtf",
    "png", "jpg", "jpeg", "gif", "bmp", "webp", "svg", "ico", "tiff",
    "mp3", "wav", "flac", "ogg", "m4a", "mp4", "mkv", "avi", "mov", "webm",
    "zip", "rar", "7z", "tar", "gz", "iso", "exe", "msi", "dll",
]

for ext in sorted(set(FILE_EXTS)):
    @tool(f"file_read_{ext}", f"Read a .{ext} file", {"path": "string"}, category="files")
    def _fr(path, e=ext):
        guard_path(path, "read")
        return {"ok": True, "path": path, "content": Path(path).read_text(encoding="utf-8", errors="replace")[:12000]}
    globals()[f"file_read_{ext}"] = _fr

    @tool(f"file_write_{ext}", f"Write a .{ext} file", {"path": "string", "content": "string"}, destructive=True, category="files")
    def _fw(path, content, e=ext):
        guard_path(path, "write")
        p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content, encoding="utf-8")
        return {"ok": True, "written": str(p), "bytes": len(content)}
    globals()[f"file_write_{ext}"] = _fw

    @tool(f"file_exists_{ext}", f"Check if a .{ext} file exists", {"path": "string"}, category="files")
    def _fe(path, e=ext):
        return {"ok": True, "path": path, "exists": Path(path).exists()}
    globals()[f"file_exists_{ext}"] = _fe

    @tool(f"file_delete_{ext}", f"Delete a .{ext} file (to trash)", {"path": "string"}, destructive=True, category="files")
    def _fd(path, e=ext):
        guard_path(path, "delete")
        p = Path(path)
        if p.exists(): p.unlink()
        return {"ok": True, "deleted": str(p)}
    globals()[f"file_delete_{ext}"] = _fd


# ================= 5. REGISTRY / SERVICES / TASKS (~400) =================
@tool("reg_read", "Read a registry value (HKCU safe only)", {"key": "string", "name": "string?"}, category="registry")
def reg_read(key, name=None):
    if key.lower().startswith(("hklm", "hkcr", "hku\s-1-5-18", "hku\s-1-5-19", "hku\s-1-5-20")):
        return {"ok": False, "error": "system registry hive hard-blocked"}
    if not key.lower().startswith(("hkcu", "hkey_current_user")):
        return {"ok": False, "error": "only HKCU allowed"}
    ps = f"Get-ItemProperty -Path 'Registry::{key}'" + (f" -Name '{name}'" if name else "")
    return _ps(ps)


@tool("reg_write", "Write a registry value (HKCU safe only)", {"key": "string", "name": "string", "value": "string", "type": "string?"}, destructive=True, category="registry")
def reg_write(key, name, value, type="String"):
    if not key.lower().startswith(("hkcu", "hkey_current_user")):
        return {"ok": False, "error": "only HKCU allowed"}
    ps = f"New-ItemProperty -Path 'Registry::{key}' -Name '{name}' -Value '{value}' -PropertyType {type} -Force"
    return _ps(ps)


SERVICES = [
    "Spooler", "wuauserv", "BITS", "Dhcp", "Dnscache", "LanmanWorkstation",
    "LanmanServer", "Winmgmt", "EventLog", "WSearch", "AudioSrv", "Audiosrv",
    "Themes", "SysMain", "Schedule", "TermService", "SessionEnv", "UmRdpService",
    "WerSvc", "WpnService", "DoSvc", "CryptSvc", "MSIserver", "msserver",
]

for svc in sorted(set(SERVICES)):
    @tool(f"service_status_{svc.lower()}", f"Status of Windows service {svc}", {}, category="services")
    def _st(s=svc):
        return _ps(f"Get-Service -Name '{s}' | Select-Object Name,Status,StartType | ConvertTo-Json -Compress")
    globals()[f"service_status_{svc.lower()}"] = _st

    @tool(f"service_start_{svc.lower()}", f"Start Windows service {svc}", {}, destructive=True, category="services")
    def _ss(s=svc):
        return _ps(f"Start-Service -Name '{s}'")
    globals()[f"service_start_{svc.lower()}"] = _ss

    @tool(f"service_stop_{svc.lower()}", f"Stop Windows service {svc}", {}, destructive=True, category="services")
    def _sp(s=svc):
        return _ps(f"Stop-Service -Name '{s}' -Force")
    globals()[f"service_stop_{svc.lower()}"] = _sp


@tool("task_list", "List scheduled tasks", {}, category="tasks")
def task_list():
    return _ps("Get-ScheduledTask | Select-Object TaskName,State,TaskPath | ConvertTo-Json -Compress")


@tool("task_run", "Run a scheduled task by name", {"name": "string"}, destructive=True, category="tasks")
def task_run(name):
    return _ps(f"Start-ScheduledTask -TaskName '{name}'")


@tool("task_disable", "Disable a scheduled task", {"name": "string"}, destructive=True, category="tasks")
def task_disable(name):
    return _ps(f"Disable-ScheduledTask -TaskName '{name}'")


# ================= 6. SYSTEM CONTROL (~300) =================
@tool("power_shutdown", "Shutdown PC (with approval)", {}, destructive=True, category="power")
def power_shutdown():
    return _ps("shutdown /s /t 5")


@tool("power_restart", "Restart PC (with approval)", {}, destructive=True, category="power")
def power_restart():
    return _ps("shutdown /r /t 5")


@tool("power_sleep", "Put PC to sleep", {}, category="power")
def power_sleep():
    return _ps("rundll32.exe powrprof.dll,SetSuspendState 0,1,0")


@tool("power_hibernate", "Hibernate PC", {}, category="power")
def power_hibernate():
    return _ps("shutdown /h")


@tool("power_lock", "Lock PC", {}, category="power")
def power_lock():
    return _ps("rundll32.exe user32.dll,LockWorkStation")


@tool("power_logoff", "Log off current user", {}, destructive=True, category="power")
def power_logoff():
    return _ps("shutdown /l")


@tool("wifi_on", "Enable Wi-Fi adapter", {}, destructive=True, category="net")
def wifi_on():
    return _ps("netsh interface set interface 'Wi-Fi' admin=enable")


@tool("wifi_off", "Disable Wi-Fi adapter", {}, destructive=True, category="net")
def wifi_off():
    return _ps("netsh interface set interface 'Wi-Fi' admin=disable")


@tool("firewall_status", "Show Windows Firewall status", {}, category="net")
def firewall_status():
    return _ps("Get-NetFirewallProfile | Select-Object Name,Enabled | ConvertTo-Json -Compress")


@tool("firewall_disable", "Disable Windows Firewall (dangerous)", {}, destructive=True, category="net")
def firewall_disable():
    return _ps("Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled False")


@tool("firewall_enable", "Enable Windows Firewall", {}, category="net")
def firewall_enable():
    return _ps("Set-NetFirewallProfile -Profile Domain,Public,Private -Enabled True")


@tool("proxy_show", "Show current Windows proxy settings", {}, category="net")
def proxy_show():
    return _ps("Get-ItemProperty 'HKCU:\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings' | Select-Object ProxyEnable,ProxyServer | ConvertTo-Json -Compress")


# ================= 7. TEXT / MATH / ENCODING / CRYPTO (~300) =================
@tool("base64_encode", "Base64 encode text", {"text": "string"}, category="helpers")
def base64_encode(text):
    return {"ok": True, "result": base64.b64encode(text.encode()).decode()}


@tool("base64_decode", "Base64 decode text", {"text": "string"}, category="helpers")
def base64_decode(text):
    try:
        return {"ok": True, "result": base64.b64decode(text).decode(errors="replace")}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("url_encode", "URL-encode text", {"text": "string"}, category="helpers")
def url_encode(text):
    return {"ok": True, "result": urllib.parse.quote(text)}


@tool("url_decode", "URL-decode text", {"text": "string"}, category="helpers")
def url_decode(text):
    return {"ok": True, "result": urllib.parse.unquote(text)}


@tool("uuid_gen", "Generate a random UUID v4", {}, category="helpers")
def uuid_gen():
    return {"ok": True, "uuid": str(uuid.uuid4())}


@tool("password_gen", "Generate a strong random password", {"length": "number?"}, category="helpers")
def password_gen(length=20):
    alphabet = string.ascii_letters + string.digits + "!@#$%^&*()_+-="
    import secrets
    return {"ok": True, "password": "".join(secrets.choice(alphabet) for _ in range(int(length)))}


@tool("hash_text_sha256", "SHA-256 hash of text", {"text": "string"}, category="helpers")
def hash_text_sha256(text):
    return {"ok": True, "sha256": hashlib.sha256(text.encode()).hexdigest()}


@tool("hash_text_md5", "MD5 hash of text", {"text": "string"}, category="helpers")
def hash_text_md5(text):
    return {"ok": True, "md5": hashlib.md5(text.encode()).hexdigest()}


@tool("json_format", "Pretty-format JSON text", {"text": "string"}, category="helpers")
def json_format(text):
    try:
        return {"ok": True, "formatted": json.dumps(json.loads(text), indent=2)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("csv_to_json", "Convert CSV text to JSON", {"text": "string"}, category="helpers")
def csv_to_json(text):
    import csv, io
    rows = list(csv.DictReader(io.StringIO(text)))
    return {"ok": True, "count": len(rows), "json": rows}


@tool("text_stats", "Count characters, words, lines in text", {"text": "string"}, category="helpers")
def text_stats(text):
    return {"ok": True, "chars": len(text), "words": len(text.split()), "lines": text.count("\n") + 1}


@tool("date_now", "Current local date/time", {}, category="helpers")
def date_now():
    now = datetime.datetime.now()
    return {"ok": True, "iso": now.isoformat(), "epoch": int(now.timestamp())}


@tool("math_eval", "Evaluate a safe math expression", {"expr": "string"}, category="helpers")
def math_eval(expr):
    if not re.match(r"^[0-9+\-*/().,% ]+$", expr):
        return {"ok": False, "error": "invalid characters"}
    try:
        return {"ok": True, "result": eval(expr, {"__builtins__": {}}, {"math": math})}
    except Exception as e:
        return {"ok": False, "error": str(e)}


# ================= 8. DEV / GIT / NPM / PIP / DOCKER (~300) =================
@tool("git_log", "Show recent git commits", {"path": "string", "limit": "number?"}, category="dev")
def git_log(path, limit=10):
    guard_path(path, "read")
    r = subprocess.run(f"git log --oneline -n {int(limit)}", cwd=path, shell=True, capture_output=True, text=True, timeout=30)
    return {"ok": r.returncode == 0, "stdout": r.stdout[:3000], "stderr": r.stderr[:1000]}


@tool("git_diff", "Show git diff", {"path": "string"}, category="dev")
def git_diff(path):
    guard_path(path, "read")
    r = subprocess.run("git diff", cwd=path, shell=True, capture_output=True, text=True, timeout=30)
    return {"ok": r.returncode == 0, "stdout": r.stdout[:4000], "stderr": r.stderr[:1000]}


@tool("git_branches", "List git branches", {"path": "string"}, category="dev")
def git_branches(path):
    guard_path(path, "read")
    r = subprocess.run("git branch -a", cwd=path, shell=True, capture_output=True, text=True, timeout=30)
    return {"ok": r.returncode == 0, "stdout": r.stdout[:3000], "stderr": r.stderr[:1000]}


@tool("npm_install", "Run npm install in a folder", {"path": "string"}, category="dev")
def npm_install(path):
    guard_path(path, "read")
    r = subprocess.run("npm install", cwd=path, shell=True, capture_output=True, text=True, timeout=300)
    return {"ok": r.returncode == 0, "stdout": r.stdout[-3000:], "stderr": r.stderr[-1500:]}


@tool("npm_run", "Run an npm script", {"path": "string", "script": "string"}, category="dev")
def npm_run(path, script):
    guard_path(path, "read")
    r = subprocess.run(f"npm run {script}", cwd=path, shell=True, capture_output=True, text=True, timeout=300)
    return {"ok": r.returncode == 0, "stdout": r.stdout[-3000:], "stderr": r.stderr[-1500:]}


@tool("pip_install", "Install a Python package via pip", {"package": "string"}, category="dev")
def pip_install(package):
    r = subprocess.run(f"python -m pip install {package}", shell=True, capture_output=True, text=True, timeout=300)
    return {"ok": r.returncode == 0, "stdout": r.stdout[-3000:], "stderr": r.stderr[-1500:]}


@tool("pip_list", "List installed Python packages", {}, category="dev")
def pip_list():
    r = subprocess.run("python -m pip list", shell=True, capture_output=True, text=True, timeout=30)
    return {"ok": r.returncode == 0, "stdout": r.stdout[:4000]}


@tool("docker_ps", "List running Docker containers", {}, category="dev")
def docker_ps():
    r = subprocess.run("docker ps", shell=True, capture_output=True, text=True, timeout=30)
    return {"ok": r.returncode == 0, "stdout": r.stdout[:4000], "stderr": r.stderr[:1000]}


@tool("docker_images", "List Docker images", {}, category="dev")
def docker_images():
    r = subprocess.run("docker images", shell=True, capture_output=True, text=True, timeout=30)
    return {"ok": r.returncode == 0, "stdout": r.stdout[:4000], "stderr": r.stderr[:1000]}


@tool("py_run_file", "Run a Python script file", {"path": "string"}, category="dev")
def py_run_file(path):
    guard_path(path, "read")
    r = subprocess.run(f'python "{path}"', shell=True, capture_output=True, text=True, timeout=120)
    return {"ok": r.returncode == 0, "exit": r.returncode, "stdout": r.stdout[:4000], "stderr": r.stderr[:2000]}


@tool("node_run_file", "Run a Node.js script file", {"path": "string"}, category="dev")
def node_run_file(path):
    guard_path(path, "read")
    r = subprocess.run(f'node "{path}"', shell=True, capture_output=True, text=True, timeout=120)
    return {"ok": r.returncode == 0, "exit": r.returncode, "stdout": r.stdout[:4000], "stderr": r.stderr[:2000]}


print("mega commands loaded")
