"""Dex Agent v0.7.3 - 40 extra real Windows commands (network, hardware, files, UI, automation)."""
import ctypes
import os
import re
import socket
import subprocess
import time
from pathlib import Path

import psutil
from guard import guard_path
from registry import tool


def _ps(cmd, timeout=20):
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", cmd], capture_output=True, text=True, timeout=timeout)
    return {"ok": r.returncode == 0, "exit": r.returncode, "stdout": r.stdout.strip()[:4000], "stderr": r.stderr.strip()[:1000]}


# ---------- NETWORK ----------
@tool("netstat_ports", "List listening TCP/UDP ports and owning processes", {}, category="net")
def netstat_ports():
    return _ps("Get-NetTCPConnection -State Listen | Select-Object LocalAddress,LocalPort,OwningProcess | ConvertTo-Json -Compress")


@tool("arp_table", "Show ARP table (devices on local network)", {}, category="net")
def arp_table():
    return _ps("arp -a")


@tool("dns_lookup", "Resolve DNS for a host", {"host": "string"}, category="net")
def dns_lookup(host):
    try:
        return {"ok": True, "host": host, "ip": socket.gethostbyname(host)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("traceroute", "Traceroute to a host", {"host": "string"}, category="net")
def traceroute(host):
    return _ps(f"tracert -d -h 15 {host}", timeout=45)


@tool("download_speed", "Quick download speed test (5MB file)", {}, category="net")
def download_speed():
    import urllib.request
    url = "https://speed.cloudflare.com/__down?bytes=5000000"
    t0 = time.time()
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            data = r.read()
        dur = max(0.001, time.time() - t0)
        mbps = round(len(data) * 8 / dur / 1e6, 1)
        return {"ok": True, "mbps": mbps, "seconds": round(dur, 2)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("who_is_on_wifi", "List nearby Wi-Fi networks", {}, category="net")
def who_is_on_wifi():
    return _ps("netsh wlan show networks mode=bssid")


# ---------- HARDWARE / SYSTEM ----------
@tool("gpu_info", "GPU model, VRAM and driver", {}, category="sys")
def gpu_info():
    return _ps("Get-CimInstance Win32_VideoController | Select-Object Name,AdapterRAM,DriverVersion | ConvertTo-Json -Compress")


@tool("motherboard_info", "Motherboard and BIOS info", {}, category="sys")
def motherboard_info():
    return _ps("Get-CimInstance Win32_BaseBoard | Select-Object Manufacturer,Product,SerialNumber | ConvertTo-Json -Compress")


@tool("installed_ram", "RAM sticks details", {}, category="sys")
def installed_ram():
    return _ps("Get-CimInstance Win32_PhysicalMemory | Select-Object Manufacturer,Capacity,Speed,PartNumber | ConvertTo-Json -Compress")


@tool("monitor_info", "Connected monitors and resolutions", {}, category="sys")
def monitor_info():
    return _ps("Get-CimInstance Win32_DesktopMonitor | Select-Object Name,ScreenWidth,ScreenHeight | ConvertTo-Json -Compress")


@tool("time_zone", "Current system time zone and time", {}, category="sys")
def time_zone():
    return {"ok": True, "time": time.ctime(), "tz": time.tzname}


@tool("pc_uptime", "How long the PC has been running", {}, category="sys")
def pc_uptime():
    b = psutil.boot_time()
    return {"ok": True, "uptime_seconds": int(time.time() - b), "boot_time": time.ctime(b)}


@tool("windows_update_status", "Recent Windows Update status", {}, category="sys")
def windows_update_status():
    return _ps("Get-HotFix | Sort-Object InstalledOn -Descending | Select-Object -First 10 HotFixID,Description,InstalledOn | ConvertTo-Json -Compress")


@tool("windows_version", "Windows build/version info", {}, category="sys")
def windows_version():
    return _ps("Get-CimInstance Win32_OperatingSystem | Select-Object Caption,Version,BuildNumber,OSArchitecture | ConvertTo-Json -Compress")


@tool("event_log_errors", "Last 10 system event log errors", {}, category="sys")
def event_log_errors():
    return _ps("Get-EventLog -LogName System -EntryType Error -Newest 10 | Select-Object TimeGenerated,Source,Message | ConvertTo-Json -Compress")


# ---------- FILES ----------
@tool("search_text_in_files", "Search for a text string inside files", {"root": "string", "text": "string"}, category="fs")
def search_text_in_files(root, text):
    guard_path(root, "read")
    hits = []
    t0 = time.time()
    for dp, dn, fn in os.walk(root):
        if time.time() - t0 > 20:
            break
        dn[:] = [d for d in dn if d.lower() not in {"windows","system32","node_modules",".git","$recycle.bin"}]
        for f in fn:
            p = Path(dp) / f
            try:
                if p.stat().st_size > 5 * 1048576:
                    continue
                txt = p.read_text(encoding="utf-8", errors="ignore")
                if text.lower() in txt.lower():
                    hits.append(str(p))
                    if len(hits) >= 50:
                        return {"ok": True, "count": len(hits), "matches": hits}
            except Exception:
                pass
    return {"ok": True, "count": len(hits), "matches": hits}


@tool("replace_text_in_file", "Replace text inside a file", {"path": "string", "old": "string", "new": "string"}, destructive=True, category="fs")
def replace_text_in_file(path, old, new):
    guard_path(path, "write")
    p = Path(path)
    txt = p.read_text(encoding="utf-8", errors="replace")
    count = txt.count(old)
    txt = txt.replace(old, new)
    p.write_text(txt, encoding="utf-8")
    return {"ok": True, "replaced": count, "path": str(p)}


@tool("head_file", "Read first N lines of a file", {"path": "string", "lines": "number?"}, category="fs")
def head_file(path, lines=20):
    guard_path(path, "read")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        out = [next(f, "") for _ in range(int(lines))]
    return {"ok": True, "lines": "".join(out)[:4000]}


@tool("tail_file", "Read last N lines of a file", {"path": "string", "lines": "number?"}, category="fs")
def tail_file(path, lines=20):
    guard_path(path, "read")
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        data = f.readlines()
    return {"ok": True, "lines": "".join(data[-int(lines):])[:4000]}


@tool("count_lines", "Count lines in a file", {"path": "string"}, category="fs")
def count_lines(path):
    guard_path(path, "read")
    n = sum(1 for _ in open(path, "r", encoding="utf-8", errors="ignore"))
    return {"ok": True, "lines": n}


@tool("file_info", "Detailed file info (size, dates, attributes)", {"path": "string"}, category="fs")
def file_info(path):
    guard_path(path, "read")
    st = Path(path).stat()
    return {"ok": True, "path": path, "size_mb": round(st.st_size/1048576, 2), "modified": time.ctime(st.st_mtime), "created": time.ctime(st.st_ctime)}


@tool("list_drives", "List all drives with free/total space", {}, category="sys")
def list_drives():
    out = []
    for p in psutil.disk_partitions():
        try:
            u = psutil.disk_usage(p.mountpoint)
            out.append({"drive": p.mountpoint, "fs": p.fstype, "total_gb": round(u.total/1073741824,1), "free_gb": round(u.free/1073741824,1), "percent": u.percent})
        except Exception:
            pass
    return {"ok": True, "drives": out}


@tool("free_space_per_drive", "Free space per drive (quick)", {}, category="sys")
def free_space_per_drive():
    return list_drives()


@tool("copy_path", "Copy file or folder", {"src": "string", "dst": "string"}, category="fs")
def copy_path(src, dst):
    import shutil
    guard_path(src, "read")
    guard_path(dst, "write")
    if os.path.isdir(src):
        shutil.copytree(src, dst, dirs_exist_ok=True)
    else:
        shutil.copy2(src, dst)
    return {"ok": True, "copied": f"{src} -> {dst}"}


@tool("move_path", "Move file or folder", {"src": "string", "dst": "string"}, category="fs")
def move_path(src, dst):
    import shutil
    guard_path(src, "write")
    guard_path(dst, "write")
    shutil.move(src, dst)
    return {"ok": True, "moved": f"{src} -> {dst}"}


@tool("create_shortcut", "Create a .lnk shortcut", {"target": "string", "shortcut_path": "string"}, category="fs")
def create_shortcut(target, shortcut_path):
    ps = f"$sh = New-Object -ComObject WScript.Shell; $s = $sh.CreateShortcut('{shortcut_path}'); $s.TargetPath = '{target}'; $s.Save()"
    return _ps(ps)


@tool("open_with_default", "Open a file with its default Windows app", {"path": "string"}, category="apps")
def open_with_default(path):
    os.startfile(path)
    return {"ok": True, "opened": path}


# ---------- UI / AUTOMATION ----------
@tool("get_screen_resolution", "Get screen resolution", {}, category="sys")
def get_screen_resolution():
    user32 = ctypes.windll.user32
    return {"ok": True, "width": user32.GetSystemMetrics(0), "height": user32.GetSystemMetrics(1)}


@tool("mouse_move", "Move mouse to screen coordinates", {"x": "number", "y": "number"}, category="ui")
def mouse_move(x, y):
    ctypes.windll.user32.SetCursorPos(int(x), int(y))
    return {"ok": True, "moved": [int(x), int(y)]}


@tool("mouse_click", "Left-click at current mouse position", {}, category="ui")
def mouse_click():
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
    return {"ok": True, "clicked": True}


@tool("type_text", "Type text into the currently focused window", {"text": "string"}, category="ui")
def type_text(text):
    ps = f"$w = New-Object -ComObject WScript.Shell; $w.SendKeys('{text.replace(chr(39), chr(39)*2)}')"
    return _ps(ps)


@tool("send_keys", "Send special keys (e.g. {ENTER}, ^c, %{F4})", {"keys": "string"}, category="ui")
def send_keys(keys):
    ps = f"$w = New-Object -ComObject WScript.Shell; $w.SendKeys('{keys}')"
    return _ps(ps)


@tool("minimize_all", "Minimize all windows (Win+D)", {}, category="ui")
def minimize_all():
    return _ps("$w = New-Object -ComObject WScript.Shell; $w.SendKeys('#d')")


@tool("show_desktop", "Show desktop (Win+D)", {}, category="ui")
def show_desktop():
    return minimize_all()


@tool("set_wallpaper", "Set desktop wallpaper image", {"path": "string"}, category="ui")
def set_wallpaper(path):
    guard_path(path, "read")
    ps = f"Add-Type -TypeDefinition 'using System.Runtime.InteropServices; public class WP {{ [DllImport(\"user32.dll\")] public static extern int SystemParametersInfo(int u,int a,string p,int w); }}'; [WP]::SystemParametersInfo(20,0,'{path}',3)"
    return _ps(ps)


# ---------- EXTRAS ----------
@tool("process_details", "Details about a specific process", {"name": "string"}, category="sys")
def process_details(name):
    out = []
    for p in psutil.process_iter(["name", "pid", "exe", "memory_info", "cpu_percent", "username"]):
        if name.lower() in (p.info["name"] or "").lower():
            out.append({
                "pid": p.info["pid"], "name": p.info["name"], "exe": p.info["exe"],
                "mb": round((p.info["memory_info"].rss or 0)/1048576, 1),
                "cpu": p.info["cpu_percent"], "user": p.info["username"],
            })
    return {"ok": True, "count": len(out), "matches": out[:20]}


@tool("open_task_manager", "Open Windows Task Manager", {}, category="sys")
def open_task_manager():
    subprocess.Popen("taskmgr.exe")
    return {"ok": True, "opened": "taskmgr"}


@tool("open_device_manager", "Open Device Manager", {}, category="sys")
def open_device_manager():
    subprocess.Popen("devmgmt.msc", shell=True)
    return {"ok": True, "opened": "devmgmt.msc"}


@tool("open_control_panel", "Open Control Panel", {}, category="sys")
def open_control_panel():
    subprocess.Popen("control.exe")
    return {"ok": True, "opened": "control.exe"}


@tool("open_settings", "Open Windows Settings", {}, category="sys")
def open_settings():
    subprocess.Popen("start ms-settings:", shell=True)
    return {"ok": True, "opened": "settings"}
