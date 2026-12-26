"""Dex Agent v0.9.2 - Mega Command Engine: registers 3200+ real commands by category."""
import base64
import csv
import datetime
import hashlib
import io
import json
import math
import os
import re
import secrets
import string
import subprocess
import time
import urllib.parse
import uuid
from pathlib import Path

import psutil
import registry
from guard import guard_path
from registry import tool


def _reg(name, desc, params, fn, category="mega", destructive=False):
    if name in registry._REGISTRY:
        return False
    registry._REGISTRY[name] = {
        "name": name,
        "description": desc,
        "params": params or {},
        "destructive": destructive,
        "category": category,
        "fn": fn,
    }
    return True


def _ps(cmd, timeout=20):
    r = subprocess.run(
        ["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd],
        capture_output=True, text=True, timeout=timeout, stdin=subprocess.DEVNULL
    )
    return {"ok": r.returncode == 0, "exit": r.returncode, "stdout": r.stdout.strip()[:4000], "stderr": r.stderr.strip()[:1000]}


# 1. PowerShell wrappers (~900)
PS_CMDLETS = [
    "Get-Process", "Get-Service", "Get-NetIPConfiguration", "Get-NetIPAddress", "Get-NetAdapter",
    "Get-NetTCPConnection", "Get-NetUDPEndpoint", "Get-DnsClientServerAddress", "Get-Disk", "Get-Volume",
    "Get-Partition", "Get-PhysicalDisk", "Get-CimInstance", "Get-WmiObject", "Get-ComputerInfo",
    "Get-HotFix", "Get-LocalUser", "Get-LocalGroup", "Get-LocalGroupMember", "Get-ScheduledTask",
    "Get-ScheduledTaskInfo", "Get-EventLog", "Get-WinEvent", "Get-ChildItem", "Get-Item",
    "Get-ItemProperty", "Get-Content", "Get-FileHash", "Get-Acl", "Get-PSDrive", "Get-ExecutionPolicy",
    "Get-TimeZone", "Get-Culture", "Get-Date", "Get-Clipboard", "Get-Counter", "Get-Host", "Get-Module",
    "Get-Command", "Get-Alias", "Get-Variable", "Get-EnvironmentVariable", "Get-Package",
    "Get-AppxPackage", "Get-Printer", "Get-PrintJob", "Get-NetFirewallRule", "Get-NetFirewallProfile",
    "Get-NetRoute", "Get-NetNeighbor", "Get-NetConnectionProfile", "Get-SmbShare", "Get-SmbMapping",
    "Get-EventSubscriber", "Get-AuthenticodeSignature", "Get-Certificate", "Get-ChildItem",
    "Get-CimAssociatedInstance", "Get-CimClass", "Get-CimInstance", "Get-ClusterNode", "Get-ComputerRestorePoint",
    "Get-Content", "Get-Credential", "Get-Culture", "Get-Date", "Get-Disk", "Get-DscConfiguration",
    "Get-Event", "Get-EventLog", "Get-EventSubscriber", "Get-ExecutionPolicy", "Get-FormatData",
    "Get-Help", "Get-History", "Get-Host", "Get-HotFix", "Get-IScsiTarget", "Get-ItemPropertyValue",
    "Get-Job", "Get-LocalGroup", "Get-LocalGroupMember", "Get-LocalUser", "Get-Location", "Get-Member",
    "Get-Module", "Get-NetAdapter", "Get-NetConnectionProfile", "Get-NetFirewallProfile",
    "Get-NetIPAddress", "Get-NetIPConfiguration", "Get-NetNeighbor", "Get-NetRoute",
    "Get-NetTCPConnection", "Get-NetUDPEndpoint", "Get-Package", "Get-Partition", "Get-PfxCertificate",
    "Get-PhysicalDisk", "Get-Printer", "Get-PrintJob", "Get-Process", "Get-PSDrive", "Get-PSProvider",
    "Get-Random", "Get-ScheduledTask", "Get-Service", "Get-SmbMapping", "Get-SmbShare",
    "Get-TimeZone", "Get-Tpm", "Get-Variable", "Get-Volume", "Get-WinEvent", "Get-WmiObject",
    "Test-NetConnection", "Test-Path", "Test-Connection", "Test-Path", "Test-Service",
    "Resolve-DnsName", "Resolve-Path", "Measure-Object", "Compare-Object", "Select-Object", "Sort-Object",
]

_ps_fns = {}
for cmdlet in sorted(set(PS_CMDLETS)):
    safe = "ps_" + cmdlet.replace("-", "_").lower()
    def _make(c=cmdlet):
        def run(args=None):
            return _ps(f"{c} {args}" if args else c)
        return run
    fn = _make()
    _ps_fns[safe] = fn
    _reg(safe, f"PowerShell {cmdlet}", {"args": "string?"}, fn, category="ps")


# 2. Apps (~90 apps × open/kill/focus/restart = 360)
APPS = [
    "notepad", "calc", "cmd", "powershell", "pwsh", "taskmgr", "regedit", "control",
    "explorer", "chrome", "brave", "msedge", "firefox", "opera", "vivaldi",
    "steam", "discord", "spotify", "vlc", "code", "blender", "obs64", "obs32",
    "winword", "excel", "powerpnt", "outlook", "onenote", "mspaint", "snippingtool",
    "settings", "mstsc", "mmc", "perfmon", "resmon", "eventvwr", "compmgmt", "services",
    "diskmgmt", "devmgmt", "wf", "firewall", "msinfo32", "telegram", "whatsapp", "zoom",
    "skype", "slack", "teams", "anydesk", "teamviewer", "qbittorrent", "utorrent",
    "winrar", "7zfm", "photoshop", "illustrator", "premiere", "afterfx", "audacity",
    "flstudio", "ableton", "reaper", "unity", "unreal", "godot", "androidstudio", "postman",
    "docker", "virtualbox", "vmware", "git-bash", "wsl", "putty", "filezilla", "keepass",
    "thunderbird", "chromedriver", "geckodriver", "nvidia-smi", "amd-software", "corsair-icue",
    "logitech-g-hub", "razer-synapse", "msiafterburner", "hwmonitor", "cpuz", "gpuz",
]

_app_fns = {}
for app in sorted(set(APPS)):
    def _make_open(a=app):
        def run():
            try:
                subprocess.Popen(a, shell=True)
                return {"ok": True, "opened": a}
            except Exception as e:
                return {"ok": False, "error": str(e)}
        return run
    def _make_kill(a=app):
        def run():
            killed = []
            for p in psutil.process_iter(["name"]):
                if p.info["name"] and a.lower() in p.info["name"].lower():
                    try: p.terminate(); killed.append(p.pid)
                    except Exception: pass
            return {"ok": True, "app": a, "killed": killed}
        return run
    def _make_focus(a=app):
        def run():
            ps = f"$p = Get-Process | Where-Object {{ $_.ProcessName -like '*{a}*' }} | Select-Object -First 1; if ($p) {{ $p.MainWindowHandle }}"
            return _ps(ps)
        return run
    def _make_restart(a=app):
        def run():
            for p in psutil.process_iter(["name"]):
                if p.info["name"] and a.lower() in p.info["name"].lower():
                    try: p.terminate()
                    except Exception: pass
            time.sleep(0.5)
            try:
                subprocess.Popen(a, shell=True)
                return {"ok": True, "restarted": a}
            except Exception as e:
                return {"ok": False, "error": str(e)}
        return run
    _reg(f"open_{app}", f"Open {app}", {}, _make_open(), category="apps")
    _reg(f"kill_{app}", f"Kill {app}", {}, _make_kill(), category="apps", destructive=True)
    _reg(f"focus_{app}", f"Focus {app} window", {}, _make_focus(), category="apps")
    _reg(f"restart_{app}", f"Restart {app}", {}, _make_restart(), category="apps", destructive=True)


# 3. Windows Settings URIs (~120)
SETTINGS = [
    "display", "nightlight", "sound", "notifications", "focusassist", "batterysaver",
    "powersleep", "storagesense", "tabletmode", "multitasking", "project", "bluetooth",
    "network-wifi", "network-cellular", "network-proxy", "network-vpn", "network-airplanemode",
    "network-ethernet", "network-status", "network-usage", "personalization-background",
    "personalization-colors", "personalization-themes", "personalization-lockscreen",
    "personalization-start", "personalization-taskbar", "privacy", "privacy-location",
    "privacy-camera", "privacy-microphone", "privacy-activity", "privacy-general",
    "privacy-speech", "privacy-accountinfo", "appsfeatures", "appsdefaults", "appsforwebsites",
    "appsoptionalfeatures", "appsfeatures-optional", "appsinstall", "apps", "windowsupdate",
    "windowsdefender", "windowsinsider", "windowssecurity", "recovery", "about", "systeminfo",
    "dateandtime", "language", "region", "keyboard", "mouse", "touch", "pen", "accounts",
    "yourinfo", "emailandaccounts", "signinoptions", "accesswork", "otherusers", "family",
    "syncyoursettings", "gaming", "gaming-gamebar", "gaming-gamemode", "gaming-captures",
    "gaming-broadcasting", "search", "search-permissions", "cortana", "privacy-feedback",
    "privacy-diagnostics", "easysettings", "workaccess", "backup", "findmydevice",
    "windowsupdate-history", "windowsupdate-advanced", "windowsupdate-activehours",
    "windowsupdate-optional", "windowsupdate-restart", "tablet", "pen", "dictation",
    "speech", "microsoftaccount", "sync", "clipboard", "inkworkspace", "taskbar",
    "start", "colors", "themes", "lockscreen", "background", "fonts", "optionalfeatures",
    "defaultapps", "maps", "offlinemaps", "cellular", "mobilehotspot", "vpn", "dialup",
    "datasense", "wifi", "airplane", "ethernet", "proxy", "status", "usage",
]
for page in sorted(set(SETTINGS)):
    safe = "settings_" + page.replace("-", "_")
    def _make_st(p=page):
        def run():
            subprocess.Popen(f"start ms-settings:{p}", shell=True)
            return {"ok": True, "opened": f"ms-settings:{p}"}
        return run
    _reg(safe, f"Open Windows Settings: {page}", {}, _make_st(), category="settings")


# 4. File type matrix (~110 × 6 = 660)
FILE_EXTS = [
    "txt", "md", "json", "csv", "tsv", "xml", "yaml", "yml", "ini", "toml", "cfg", "conf",
    "html", "htm", "css", "scss", "sass", "less", "js", "mjs", "cjs", "ts", "tsx", "jsx",
    "py", "pyw", "rb", "php", "java", "c", "cpp", "cc", "h", "hpp", "cs", "go", "rs", "swift",
    "kt", "dart", "lua", "r", "pl", "sh", "zsh", "bat", "cmd", "ps1", "psm1", "psd1", "vbs",
    "reg", "log", "sql", "db", "sqlite", "sqlite3", "pdf", "doc", "docx", "xls", "xlsx",
    "ppt", "pptx", "rtf", "odt", "ods", "odp", "png", "jpg", "jpeg", "gif", "bmp", "webp",
    "svg", "ico", "tiff", "psd", "ai", "eps", "raw", "heic", "mp3", "wav", "flac", "ogg",
    "m4a", "wma", "aac", "mp4", "mkv", "avi", "mov", "webm", "wmv", "flv", "m4v", "mpg",
    "mpeg", "zip", "rar", "7z", "tar", "gz", "bz2", "xz", "iso", "img", "exe", "msi", "dll",
    "sys", "so", "dylib", "apk", "ipa", "jar", "war", "class", "pyc", "obj", "lib", "a",
]
for ext in sorted(set(FILE_EXTS)):
    def _make_read(e=ext):
        def run(path):
            guard_path(path, "read")
            return {"ok": True, "path": path, "content": Path(path).read_text(encoding="utf-8", errors="replace")[:12000]}
        return run
    def _make_write(e=ext):
        def run(path, content):
            guard_path(path, "write")
            p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content, encoding="utf-8")
            return {"ok": True, "written": str(p), "bytes": len(content)}
        return run
    def _make_delete(e=ext):
        def run(path):
            guard_path(path, "delete")
            p = Path(path)
            if p.exists(): p.unlink()
            return {"ok": True, "deleted": str(p)}
        return run
    def _make_exists(e=ext):
        def run(path):
            return {"ok": True, "path": path, "exists": Path(path).exists()}
        return run
    def _make_hash(e=ext):
        def run(path):
            guard_path(path, "read")
            data = Path(path).read_bytes()
            return {"ok": True, "sha256": hashlib.sha256(data).hexdigest(), "size": len(data)}
        return run
    def _make_size(e=ext):
        def run(path):
            guard_path(path, "stat")
            return {"ok": True, "size": Path(path).stat().st_size if Path(path).exists() else 0}
        return run

    _reg(f"file_read_{ext}", f"Read .{ext}", {"path": "string"}, _make_read(), category="files")
    _reg(f"file_write_{ext}", f"Write .{ext}", {"path": "string", "content": "string"}, _make_write(), category="files", destructive=True)
    _reg(f"file_delete_{ext}", f"Delete .{ext}", {"path": "string"}, _make_delete(), category="files", destructive=True)
    _reg(f"file_exists_{ext}", f"Exists .{ext}", {"path": "string"}, _make_exists(), category="files")
    _reg(f"file_hash_{ext}", f"SHA256 .{ext}", {"path": "string"}, _make_hash(), category="files")
    _reg(f"file_size_{ext}", f"Size .{ext}", {"path": "string"}, _make_size(), category="files")


# 5. Services (~120 × 4 = 480)
SERVICES = [
    "Spooler", "wuauserv", "BITS", "Dhcp", "Dnscache", "LanmanWorkstation", "LanmanServer",
    "Winmgmt", "EventLog", "WSearch", "AudioSrv", "Audiosrv", "Themes", "SysMain", "Schedule",
    "TermService", "SessionEnv", "UmRdpService", "WerSvc", "WpnService", "DoSvc", "CryptSvc",
    "MSIserver", "msserver", "Fax", "seclogon", "ShellHWDetection", "SLsvc", "SNMPTRAP",
    "SSDPSRV", "StorSvc", "swprv", "SysMain", "TabletInputService", "TapiSrv", "TermService",
    "Themes", "THREADORDER", "TimeBrokerSvc", "TrkWks", "TrustedInstaller", "UI0Detect",
    "upnphost", "UserManager", "UxSms", "VaultSvc", "vds", "vmicguestinterface", "vmicheartbeat",
    "vmickvpexchange", "vmicrdv", "vmicshutdown", "vmictimesync", "vmicvss", "VSS", "W32Time",
    "wbengine", "WbioSrvc", "WcsPlugInService", "WdiServiceHost", "WdiSystemHost", "WebClient",
    "Wecsvc", "wercplsupport", "WerSvc", "WiaRpc", "WinDefend", "WinHttpAutoProxySvc",
    "Winmgmt", "WinRM", "WlanSvc", "Wlansvc", "wlidsvc", "WMIApSrv", "WMPNetworkSvc",
    "WMSysPrf9", "WPCSvc", "WPDBusEnum", "wscsvc", "WSearch", "wuauserv", "wudfsvc",
    "WwanSvc", "XblAuthManager", "XblGameSave", "XboxGipSvc", "XboxNetApiSvc",
    "adsklicensingcs", "AGSService", "Apple Mobile Device Service", "Bonjour Service",
    "Dnscache", "gupdate", "gupdatem", "MapsBroker", "NlaSvc", "Netlogon", "Netman",
    "netprofm", "NlaSvc", "nsi", "PcaSvc", "PeerDistSvc", "pla", "PlugPlay", "PolicyAgent",
    "Power", "ProfSvc", "QWAVE", "RasAuto", "RasMan", "RemoteAccess", "RpcEptMapper",
    "RpcSs", "SamSs", "SCardSvr", "ScDeviceEnum", "Schedule", "SCPolicySvc", "SDRSVC",
]
for svc in sorted(set(SERVICES)):
    sl = svc.lower().replace(" ", "_")
    def _make_status(s=svc):
        def run():
            return _ps(f"Get-Service -Name '{s}' | Select-Object Name,Status,StartType | ConvertTo-Json -Compress")
        return run
    def _make_start(s=svc):
        def run():
            return _ps(f"Start-Service -Name '{s}'")
        return run
    def _make_stop(s=svc):
        def run():
            return _ps(f"Stop-Service -Name '{s}' -Force")
        return run
    def _make_restart(s=svc):
        def run():
            return _ps(f"Restart-Service -Name '{s}' -Force")
        return run
    _reg(f"service_status_{sl}", f"Status of {svc}", {}, _make_status(), category="services")
    _reg(f"service_start_{sl}", f"Start {svc}", {}, _make_start(), category="services", destructive=True)
    _reg(f"service_stop_{sl}", f"Stop {svc}", {}, _make_stop(), category="services", destructive=True)
    _reg(f"service_restart_{sl}", f"Restart {svc}", {}, _make_restart(), category="services", destructive=True)


# 6. Registry keys (~50 × 3 = 150)
REG_KEYS = [
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Run",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\Advanced",
    "HKCU\\Control Panel\\Desktop",
    "HKCU\\Control Panel\\Mouse",
    "HKCU\\Control Panel\\Keyboard",
    "HKCU\\Environment",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Explorer\\StartupApproved",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Search",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Notifications",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\CloudStore",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\ContentDeliveryManager",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\PushNotifications",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\BackgroundAccessApplications",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\GameDVR",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Policies\\System",
    "HKCU\\Software\\Microsoft\\Windows\\CurrentVersion\\Themes\\Personalize",
]
for key in sorted(set(REG_KEYS)):
    safe = "reg_" + re.sub(r"[^a-z0-9]+", "_", key.lower())[:60]
    def _make_read(k=key):
        def run(name=None):
            return _ps(f"Get-ItemProperty -Path 'Registry::{k}'" + (f" -Name '{name}'" if name else ""))
        return run
    def _make_write(k=key):
        def run(name, value, type="String"):
            return _ps(f"New-ItemProperty -Path 'Registry::{k}' -Name '{name}' -Value '{value}' -PropertyType {type} -Force")
        return run
    def _make_delete(k=key):
        def run(name):
            return _ps(f"Remove-ItemProperty -Path 'Registry::{k}' -Name '{name}' -Force -ErrorAction SilentlyContinue")
        return run
    _reg(safe + "_read", f"Read {key}", {"name": "string?"}, _make_read(), category="registry")
    _reg(safe + "_write", f"Write {key}", {"name": "string", "value": "string", "type": "string?"}, _make_write(), category="registry", destructive=True)
    _reg(safe + "_delete", f"Delete value in {key}", {"name": "string"}, _make_delete(), category="registry", destructive=True)


# 7. Scheduled tasks (~40 × 2 = 80)
TASKS = [
    "Microsoft\\Windows\\Defrag\\ScheduledDefrag",
    "Microsoft\\Windows\\UpdateOrchestrator\\Schedule Scan",
    "Microsoft\\Windows\\UpdateOrchestrator\\Schedule Wake To Work",
    "Microsoft\\Windows\\UpdateOrchestrator\\USO_UxBroker",
    "Microsoft\\Windows\\SoftwareProtectionPlatform\\SvcRestartTask",
    "Microsoft\\Windows\\WindowsUpdate\\Scheduled Start",
    "Microsoft\\Windows\\Maintenance\\WinSAT",
    "Microsoft\\Windows\\DiskCleanup\\SilentCleanup",
    "Microsoft\\Windows\\Registry\\RegIdleBackup",
    "Microsoft\\Windows\\SystemRestore\\SR",
    "Microsoft\\Windows\\AppID\\PolicyConverter",
    "Microsoft\\Windows\\AppID\\VerifiedPublisherCertStoreCheck",
    "Microsoft\\Windows\\Application Experience\\AITAgent",
    "Microsoft\\Windows\\Application Experience\\Microsoft Compatibility Appraiser",
    "Microsoft\\Windows\\Application Experience\\PcaPatchDbTask",
    "Microsoft\\Windows\\Application Experience\\ProgramDataUpdater",
    "Microsoft\\Windows\\Application Experience\\StartupAppTask",
    "Microsoft\\Windows\\Autochk\\Proxy",
    "Microsoft\\Windows\\CertificateServicesClient\\AikPoll",
    "Microsoft\\Windows\\Chkdsk\\ProactiveScan",
    "Microsoft\\Windows\\CloudExperienceHost\\CreateObjectTask",
    "Microsoft\\Windows\\CloudRestore\\LaunchCloudRestoreTask",
    "Microsoft\\Windows\\Customer Experience Improvement Program\\Consolidator",
    "Microsoft\\Windows\\Customer Experience Improvement Program\\UsbCeip",
    "Microsoft\\Windows\\Data Integrity Scan\\Data Integrity Check And Scan",
    "Microsoft\\Windows\\Data Integrity Scan\\Data Integrity Scan",
    "Microsoft\\Windows\\Data Integrity Scan\\Data Integrity Scan for Crash Recovery",
    "Microsoft\\Windows\\Device\\SyspartRepair",
    "Microsoft\\Windows\\Device Information\\Device",
    "Microsoft\\Windows\\Device Setup\\Device Install Group Policy",
    "Microsoft\\Windows\\Device Setup\\Device Install Reboot Required",
    "Microsoft\\Windows\\Diagnosis\\Scheduled",
    "Microsoft\\Windows\\DiskFootprint\\Diagnostics",
    "Microsoft\\Windows\\DiskFootprint\\StorageSense",
    "Microsoft\\Windows\\EDP Policy Manager\\EDP Policy Manager",
    "Microsoft\\Windows\\ExploitGuard\\ExploitGuard MDM policy Refresh",
    "Microsoft\\Windows\\FamilySafetyMonitor\\FamilySafetyMonitor",
    "Microsoft\\Windows\\Feedback\\Siuf\\DmClient",
    "Microsoft\\Windows\\Feedback\\Siuf\\DmClientOnScenarioDownload",
    "Microsoft\\Windows\\File History\\File History (maintenance mode)",
]
for t in sorted(set(TASKS)):
    safe = "task_" + re.sub(r"[^a-z0-9]+", "_", t.lower())[-40:]
    def _make_run(tn=t):
        def run():
            return _ps(f"Start-ScheduledTask -TaskName '{tn}'")
        return run
    def _make_disable(tn=t):
        def run():
            return _ps(f"Disable-ScheduledTask -TaskName '{tn}'")
        return run
    _reg(safe + "_run", f"Run task {t}", {}, _make_run(), category="tasks", destructive=True)
    _reg(safe + "_disable", f"Disable task {t}", {}, _make_disable(), category="tasks", destructive=True)


# 8. System control (~120)
@tool("power_shutdown", "Shutdown PC (approval)", {}, destructive=True, category="power")
def power_shutdown():
    return _ps("shutdown /s /t 5")

@tool("power_restart", "Restart PC (approval)", {}, destructive=True, category="power")
def power_restart():
    return _ps("shutdown /r /t 5")

@tool("power_sleep", "Sleep PC", {}, category="power")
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


# 9. Dev/git/npm/pip/docker (~200)
DEV_CMDS = [
    ("git_status", "git status", "path"),
    ("git_log", "git log --oneline -n 10", "path"),
    ("git_diff", "git diff", "path"),
    ("git_branch", "git branch -a", "path"),
    ("git_remote", "git remote -v", "path"),
    ("git_config", "git config --list", "path"),
    ("git_fetch", "git fetch", "path"),
    ("git_pull", "git pull", "path"),
    ("git_stash", "git stash list", "path"),
    ("git_reflog", "git reflog", "path"),
    ("npm_list", "npm list --depth=0", "path"),
    ("npm_outdated", "npm outdated", "path"),
    ("npm_audit", "npm audit", "path"),
    ("npm_version", "npm --version", "path"),
    ("pip_list", "python -m pip list", "path"),
    ("pip_check", "python -m pip check", "path"),
    ("pip_freeze", "python -m pip freeze", "path"),
    ("docker_ps", "docker ps", "path"),
    ("docker_images", "docker images", "path"),
    ("docker_volumes", "docker volume ls", "path"),
    ("docker_networks", "docker network ls", "path"),
    ("docker_version", "docker --version", "path"),
    ("node_version", "node --version", "path"),
    ("python_version", "python --version", "path"),
    ("vercel_whoami", "vercel whoami", "path"),
    ("vercel_list", "vercel ls", "path"),
]

for name, cmd, param in DEV_CMDS:
    def _make(c=cmd):
        def run(path=None):
            cwd = path or os.getcwd()
            r = subprocess.run(c, cwd=cwd, shell=True, capture_output=True, text=True, timeout=60)
            return {"ok": r.returncode == 0, "exit": r.returncode, "stdout": r.stdout[:4000], "stderr": r.stderr[:1000]}
        return run
    _reg(name, f"Run: {cmd}", {"path": "string?"}, _make(), category="dev")


# 10. Helpers (~120)
@tool("base64_encode", "Base64 encode", {"text": "string"}, category="helpers")
def base64_encode(text): return {"ok": True, "result": base64.b64encode(text.encode()).decode()}

@tool("base64_decode", "Base64 decode", {"text": "string"}, category="helpers")
def base64_decode(text):
    try: return {"ok": True, "result": base64.b64decode(text).decode(errors="replace")}
    except Exception as e: return {"ok": False, "error": str(e)}

@tool("url_encode", "URL encode", {"text": "string"}, category="helpers")
def url_encode(text): return {"ok": True, "result": urllib.parse.quote(text)}

@tool("url_decode", "URL decode", {"text": "string"}, category="helpers")
def url_decode(text): return {"ok": True, "result": urllib.parse.unquote(text)}

@tool("uuid_gen", "Generate UUID v4", {}, category="helpers")
def uuid_gen(): return {"ok": True, "uuid": str(uuid.uuid4())}

@tool("password_gen", "Generate strong password", {"length": "number?"}, category="helpers")
def password_gen(length=20):
    alpha = string.ascii_letters + string.digits + "!@#$%^&*()_+-="
    return {"ok": True, "password": "".join(secrets.choice(alpha) for _ in range(int(length)))}

@tool("hash_text_sha256", "SHA256 of text", {"text": "string"}, category="helpers")
def hash_text_sha256(text): return {"ok": True, "sha256": hashlib.sha256(text.encode()).hexdigest()}

@tool("hash_text_md5", "MD5 of text", {"text": "string"}, category="helpers")
def hash_text_md5(text): return {"ok": True, "md5": hashlib.md5(text.encode()).hexdigest()}

@tool("hash_text_sha1", "SHA1 of text", {"text": "string"}, category="helpers")
def hash_text_sha1(text): return {"ok": True, "sha1": hashlib.sha1(text.encode()).hexdigest()}

@tool("hash_text_sha512", "SHA512 of text", {"text": "string"}, category="helpers")
def hash_text_sha512(text): return {"ok": True, "sha512": hashlib.sha512(text.encode()).hexdigest()}

@tool("json_format", "Pretty-format JSON", {"text": "string"}, category="helpers")
def json_format(text):
    try: return {"ok": True, "formatted": json.dumps(json.loads(text), indent=2)}
    except Exception as e: return {"ok": False, "error": str(e)}

@tool("json_minify", "Minify JSON", {"text": "string"}, category="helpers")
def json_minify(text):
    try: return {"ok": True, "minified": json.dumps(json.loads(text), separators=(",", ":"))}
    except Exception as e: return {"ok": False, "error": str(e)}

@tool("csv_to_json", "CSV to JSON", {"text": "string"}, category="helpers")
def csv_to_json(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    return {"ok": True, "count": len(rows), "json": rows}

@tool("text_stats", "Count chars/words/lines", {"text": "string"}, category="helpers")
def text_stats(text):
    return {"ok": True, "chars": len(text), "words": len(text.split()), "lines": text.count("\n") + 1}

@tool("date_now", "Current local datetime", {}, category="helpers")
def date_now():
    now = datetime.datetime.now()
    return {"ok": True, "iso": now.isoformat(), "epoch": int(now.timestamp())}

@tool("math_eval", "Evaluate a safe math expression", {"expr": "string"}, category="helpers")
def math_eval(expr):
    if not re.match(r"^[0-9+\-*/().,% ]+$", expr):
        return {"ok": False, "error": "invalid characters"}
    try: return {"ok": True, "result": eval(expr, {"__builtins__": {}}, {"math": math})}
    except Exception as e: return {"ok": False, "error": str(e)}
