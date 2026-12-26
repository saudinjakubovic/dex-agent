import os, platform, socket, subprocess, time
from collections import defaultdict
from pathlib import Path
import psutil
from registry import tool


@tool("system_info", "OS, CPU, RAM, uptime", {}, category="sys")
def system_info():
    vm = psutil.virtual_memory()
    return {
        "os": platform.platform(),
        "hostname": socket.gethostname(),
        "cpu_cores": psutil.cpu_count(logical=True),
        "cpu_percent": psutil.cpu_percent(interval=0.2),
        "ram_total_gb": round(vm.total / 1073741824, 1),
        "ram_used_gb": round(vm.used / 1073741824, 1),
        "ram_percent": vm.percent,
        "uptime_hours": round((time.time() - psutil.boot_time()) / 3600, 1),
    }


@tool("list_processes", "Top processes grouped by name (RAM + CPU)", {}, category="sys")
def list_processes():
    grouped = defaultdict(lambda: {"name": "", "count": 0, "mb": 0.0, "cpu": 0.0})
    for p in psutil.process_iter(["name", "memory_info", "cpu_percent"]):
        try:
            name = (p.info["name"] or "").lower()
            if not name:
                continue
            g = grouped[name]
            g["name"] = p.info["name"]
            g["count"] += 1
            g["mb"] += round((p.info["memory_info"].rss or 0) / 1048576, 1)
            g["cpu"] += (p.info["cpu_percent"] or 0)
        except Exception:
            pass
    procs = []
    for g in grouped.values():
        g["mb"] = round(g["mb"], 1)
        g["cpu"] = round(g["cpu"], 1)
        procs.append(g)
    procs.sort(key=lambda x: x["mb"], reverse=True)
    return {"top": procs[:15]}


@tool("battery_status", "Battery percent and charging state", {}, category="sys")
def battery_status():
    b = psutil.sensors_battery()
    if not b:
        return {"present": False}
    return {"present": True, "percent": round(b.percent, 1), "plugged": b.power_plugged}


@tool("network_info", "Hostname and IPv4 interfaces", {}, category="sys")
def network_info():
    out = {}
    for name, lst in psutil.net_if_addrs().items():
        ips = [a.address for a in lst if a.family == socket.AF_INET]
        if ips:
            out[name] = ips
    return {"hostname": socket.gethostname(), "interfaces": out}


@tool("list_startup", "Startup entries from HKCU Run", {}, category="sys")
def list_startup():
    out = []
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Run")
        i = 0
        while True:
            try:
                name, val, _ = winreg.EnumValue(key, i)
                out.append({"name": name, "cmd": val})
                i += 1
            except OSError:
                break
    except Exception:
        pass
    return {"startup": out}


@tool("kill_process", "Kill a process by name", {"name": "string"}, destructive=True, category="sys")
def kill_process(name=None, process=None, exe=None):
    target = (name or process or exe or "").strip().lower()
    if not target:
        return {"ok": False, "error": "missing process name"}
    if not target.endswith(".exe"):
        target += ".exe"
    killed = []
    for p in psutil.process_iter(["name"]):
        try:
            if p.info["name"] and p.info["name"].lower() == target:
                p.terminate()
                killed.append(p.pid)
        except Exception:
            pass
    return {"ok": True, "name": target, "killed_pids": killed}


@tool("kill_process_tree", "Kill a process and all its child processes", {"name": "string"}, destructive=True, category="sys")
def kill_process_tree(name=None, process=None, exe=None):
    target = (name or process or exe or "").strip().lower()
    if not target:
        return {"ok": False, "error": "missing process name"}
    if not target.endswith(".exe"):
        target += ".exe"
    killed = []
    for p in psutil.process_iter(["name", "pid"]):
        try:
            if p.info["name"] and p.info["name"].lower() == target:
                for child in p.children(recursive=True):
                    try:
                        child.terminate()
                        killed.append(child.pid)
                    except Exception:
                        pass
                p.terminate()
                killed.append(p.info["pid"])
        except Exception:
            pass
    return {"ok": True, "name": target, "killed_pids": killed}


@tool("clipboard_get", "Read clipboard text", {}, category="sys")
def clipboard_get():
    r = subprocess.run(["powershell", "-NoProfile", "-Command", "Get-Clipboard"], capture_output=True, text=True, timeout=10)
    return {"text": r.stdout.rstrip()[:4000]}


@tool("clipboard_set", "Set clipboard text", {"text": "string"}, category="sys")
def clipboard_set(text):
    subprocess.run(["powershell", "-NoProfile", "-Command", f"Set-Clipboard -Value '{text}'"], capture_output=True, text=True, timeout=10)
    return {"ok": True}


@tool("screenshot", "Save a screenshot to ~/.dex/screenshots", {}, category="sys")
def screenshot():
    out_dir = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"shot_{int(time.time())}.png"
    ps = (
        "Add-Type -AssemblyName System.Windows.Forms; "
        "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
        "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height; "
        "$g=[System.Drawing.Graphics]::FromImage($bmp); "
        f"$g.CopyFromScreen(0,0,0,0,$bmp.Size); $bmp.Save('{path}');"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", ps], timeout=15)
    return {"saved": str(path), "exists": path.exists()}
