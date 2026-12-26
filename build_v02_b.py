from pathlib import Path
R = Path.cwd()
def w(p, c):
    x = R / p; x.parent.mkdir(parents=True, exist_ok=True); x.write_text(c, encoding="utf-8"); print("wrote", p)

w("daemon/tools/ping.py", '''import registry
from registry import tool

@tool("ping", "Health check", {}, category="core")
def ping():
    return {"pong": True}

@tool("list_commands", "List every available command, params and description", {}, category="core")
def list_commands():
    out = []
    for name in registry.list_names():
        t = registry.get(name)
        out.append({
            "name": name,
            "description": t.get("description", ""),
            "params": t.get("params", {}),
            "destructive": bool(t.get("destructive", False)),
            "category": t.get("category", "core"),
        })
    return {"count": len(out), "commands": out}
''')

w("daemon/tools/fs.py", '''import os, shutil, zipfile
from pathlib import Path
from guard import guard_path
from registry import tool

@tool("read_file", "Read a file", {"path": "string"}, category="fs")
def read_file(path):
    guard_path(path, "read")
    c = Path(path).read_text(encoding="utf-8", errors="replace")
    return {"path": path, "content": c[:12000], "truncated": len(c) > 12000}

@tool("write_file", "Write a file", {"path": "string", "content": "string"}, destructive=True, category="fs")
def write_file(path, content):
    guard_path(path, "write")
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content, encoding="utf-8")
    return {"written": str(p), "bytes": len(content)}

@tool("list_dir", "List directory contents", {"path": "string"}, category="fs")
def list_dir(path):
    guard_path(path, "list")
    entries = []
    for e in Path(path).iterdir():
        try: entries.append({"name": e.name, "is_dir": e.is_dir(), "size": e.stat().st_size if e.is_file() else 0})
        except Exception: pass
    return {"path": path, "entries": entries[:200]}

@tool("stat_path", "Stat a path", {"path": "string"}, category="fs")
def stat_path(path):
    guard_path(path, "stat")
    p = Path(path)
    if not p.exists(): return {"exists": False}
    st = p.stat()
    return {"exists": True, "size": st.st_size, "mtime": st.st_mtime, "is_dir": p.is_dir()}

@tool("delete_folder", "Delete a folder (dry-run default)", {"path": "string", "dry_run": "bool?"}, destructive=True, category="fs")
def delete_folder(path, dry_run=True):
    guard_path(path, "delete")
    p = Path(path)
    if not p.exists(): return {"exists": False}
    if dry_run:
        size = sum(f.stat().st_size for f in p.rglob("*") if f.is_file()) if p.is_dir() else p.stat().st_size
        return {"dry_run": True, "would_delete": str(p), "bytes": size}
    shutil.rmtree(p) if p.is_dir() else p.unlink()
    return {"deleted": str(p)}

@tool("find_file", "Find files by name pattern", {"root": "string", "pattern": "string"}, category="fs")
def find_file(root, pattern):
    guard_path(root, "read")
    hits = []
    for f in Path(root).rglob(pattern):
        try:
            hits.append(str(f))
            if len(hits) >= 100: break
        except Exception: pass
    return {"root": root, "pattern": pattern, "count": len(hits), "matches": hits}

@tool("zip_folder", "Zip a folder", {"path": "string", "out": "string?"}, category="fs")
def zip_folder(path, out=None):
    guard_path(path, "read")
    p = Path(path); out_zip = Path(out) if out else p.with_suffix(".zip")
    with zipfile.ZipFile(out_zip, "w", zipfile.ZIP_DEFLATED) as zf:
        for f in p.rglob("*"):
            if f.is_file(): zf.write(f, f.relative_to(p))
    return {"zipped": str(out_zip), "bytes": out_zip.stat().st_size}

@tool("unzip_file", "Unzip a zip file", {"zip_path": "string", "dest": "string?"}, category="fs")
def unzip_file(zip_path, dest=None):
    guard_path(zip_path, "read")
    dest_dir = Path(dest) if dest else Path(zip_path).with_suffix("")
    dest_dir.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(zip_path) as zf: zf.extractall(dest_dir)
    return {"extracted_to": str(dest_dir)}

@tool("scan_junk", "Scan temp/cache junk", {"paths": "array?"}, category="clean")
def scan_junk(paths=None):
    candidates = paths or [os.path.expandvars(r"%TEMP%"), os.path.expandvars(r"%LOCALAPPDATA%\\Temp")]
    total = items = 0
    for c in candidates:
        p = Path(c)
        if not p.exists(): continue
        for root, _, files in os.walk(p):
            for f in files:
                try: total += (Path(root)/f).stat().st_size; items += 1
                except Exception: pass
    return {"junk_bytes": total, "junk_mb": round(total/1048576, 1), "items": items}

@tool("disk_report", "Per-folder size breakdown", {}, category="clean")
def disk_report():
    root = Path(os.path.expandvars(r"%USERPROFILE%"))
    out = []
    for e in root.iterdir():
        try:
            if e.is_dir() and not e.is_symlink():
                size = sum(f.stat().st_size for f in e.rglob("*") if f.is_file())
                out.append({"folder": e.name, "mb": round(size/1048576, 1)})
        except Exception: pass
    out.sort(key=lambda x: x["mb"], reverse=True)
    return {"folders": out[:20]}

@tool("list_large_files", "Find large files", {"path": "string", "min_mb": "number?"}, category="clean")
def list_large_files(path, min_mb=100):
    guard_path(path, "read")
    out = []
    for f in Path(path).rglob("*"):
        try:
            if f.is_file() and f.stat().st_size > min_mb * 1048576:
                out.append({"path": str(f), "mb": round(f.stat().st_size/1048576, 1)})
                if len(out) >= 100: break
        except Exception: pass
    return {"files": out}
''')

w("daemon/tools/shell.py", '''import subprocess
from guard import guard_shell
from registry import tool

@tool("run_shell", "Run a shell command (guarded)", {"cmd": "string", "cwd": "string?", "timeout": "number?"}, destructive=True, category="shell")
def run_shell(cmd, cwd=None, timeout=60):
    guard_shell(cmd)
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return {"exit": r.returncode, "stdout": r.stdout[:6000], "stderr": r.stderr[:2000]}
''')

w("daemon/tools/apps.py", '''import os, subprocess, webbrowser
from registry import tool

@tool("launch_app", "Launch an app or game by name", {"name": "string"}, category="apps")
def launch_app(name):
    low = name.lower()
    if low.startswith("gta") or low in ("gta san andreas", "gta sa"):
        try: os.startfile("steam://rungameid/12120"); return {"launched": "GTA San Andreas", "via": "steam"}
        except Exception: pass
    try: os.startfile(name); return {"launched": name}
    except Exception:
        try: subprocess.Popen(name, shell=True); return {"launched": name, "via": "shell"}
        except Exception as e: return {"error": f"could not launch {name}: {e}"}

@tool("launch_steam_game", "Launch a Steam game by appid or name", {"appid_or_name": "string"}, category="apps")
def launch_steam_game(appid_or_name):
    known = {"gta san andreas":"12120","gta sa":"12120","counter-strike 2":"730","cs2":"730","dota 2":"570","pubg":"578080","rust":"252490","terraria":"105600"}
    val = known.get(appid_or_name.lower(), appid_or_name)
    os.startfile(f"steam://rungameid/{val}")
    return {"launched": appid_or_name, "steam_id": val}

@tool("open_url", "Open URL in default browser", {"url": "string"}, category="apps")
def open_url(url):
    webbrowser.open(url); return {"opened": url}

@tool("open_folder", "Open folder in Explorer", {"path": "string"}, category="apps")
def open_folder(path):
    os.startfile(path); return {"opened": path}

@tool("list_apps", "List installed apps from Start Menu", {}, category="apps")
def list_apps():
    out = []
    for root in [os.path.expandvars(r"%APPDATA%\\Microsoft\\Windows\\Start Menu\\Programs"), r"C:\\ProgramData\\Microsoft\\Windows\\Start Menu\\Programs"]:
        p = os.path.expandvars(root)
        if os.path.exists(p):
            for dirpath, _, files in os.walk(p):
                for f in files:
                    if f.lower().endswith(".lnk"): out.append(os.path.splitext(f)[0])
    return {"count": len(out), "apps": sorted(set(out))[:200]}

@tool("uninstall_app", "Uninstall an app via winget (dry-run default)", {"name": "string", "dry_run": "bool?"}, destructive=True, category="apps")
def uninstall_app(name, dry_run=True):
    if dry_run: return {"dry_run": True, "would_uninstall": name}
    r = subprocess.run(f'winget uninstall "{name}" --silent', shell=True, capture_output=True, text=True, timeout=120)
    return {"exit": r.returncode, "stdout": r.stdout[:2000], "stderr": r.stderr[:1000]}

@tool("media_control", "Media keys: play|pause|next|prev|mute|vol_up|vol_down", {"action": "string"}, category="media")
def media_control(action):
    key_map = {"play":"0xB3","pause":"0xB3","next":"0xB0","prev":"0xB1","mute":"0xAD","vol_up":"0xAF","vol_down":"0xAE"}
    vk = key_map.get(action)
    if not vk: return {"error": f"unknown media action: {action}"}
    subprocess.run(["powershell","-NoProfile","-Command",f"$w=New-Object -ComObject WScript.Shell; $w.SendKeys([char]{int(vk,16)})"], timeout=10)
    return {"action": action, "sent": True}

@tool("notify", "Show a Windows toast notification", {"title": "string", "body": "string"}, category="sys")
def notify(title, body):
    ps = ("Add-Type -AssemblyName System.Windows.Forms; $n=New-Object System.Windows.Forms.NotifyIcon; "
          "$n.Icon=[System.Drawing.SystemIcons]::Information; $n.Visible=$true; "
          f"$n.ShowBalloonTip(5000,'{title}','{body}',[System.Windows.Forms.ToolTipIcon]::Info); Start-Sleep -Seconds 5; $n.Dispose()")
    subprocess.Popen(["powershell","-NoProfile","-Command",ps])
    return {"notified": title}
''')

w("daemon/tools/system.py", '''import os, platform, socket, subprocess, time
from pathlib import Path
import psutil
from registry import tool

@tool("system_info", "OS, CPU, RAM, uptime", {}, category="sys")
def system_info():
    vm = psutil.virtual_memory()
    return {"os": platform.platform(), "hostname": socket.gethostname(), "cpu_cores": psutil.cpu_count(logical=True),
            "cpu_percent": psutil.cpu_percent(interval=0.3), "ram_total_gb": round(vm.total/1073741824, 1),
            "ram_used_gb": round(vm.used/1073741824, 1), "ram_percent": vm.percent,
            "uptime_hours": round((time.time() - psutil.boot_time())/3600, 1)}

@tool("list_processes", "Top processes by RAM", {}, category="sys")
def list_processes():
    procs = []
    for p in psutil.process_iter(["name", "memory_info", "cpu_percent"]):
        try: procs.append({"name": p.info["name"], "mb": round((p.info["memory_info"].rss or 0)/1048576, 1), "cpu": p.info["cpu_percent"]})
        except Exception: pass
    procs.sort(key=lambda x: x["mb"], reverse=True)
    return {"top": procs[:15]}

@tool("battery_status", "Battery percent and charging state", {}, category="sys")
def battery_status():
    b = psutil.sensors_battery()
    if not b: return {"present": False}
    return {"present": True, "percent": round(b.percent, 1), "plugged": b.power_plugged}

@tool("network_info", "Hostname and IPv4 interfaces", {}, category="sys")
def network_info():
    out = {}
    for name, lst in psutil.net_if_addrs().items():
        ips = [a.address for a in lst if a.family == socket.AF_INET]
        if ips: out[name] = ips
    return {"hostname": socket.gethostname(), "interfaces": out}

@tool("list_startup", "Startup entries from HKCU Run", {}, category="sys")
def list_startup():
    out = []
    try:
        import winreg
        key = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\\Microsoft\\Windows\\CurrentVersion\\Run")
        i = 0
        while True:
            try: name, val, _ = winreg.EnumValue(key, i); out.append({"name": name, "cmd": val}); i += 1
            except OSError: break
    except Exception: pass
    return {"startup": out}

@tool("kill_process", "Kill a process by name", {"name": "string"}, destructive=True, category="sys")
def kill_process(name):
    killed = []
    for p in psutil.process_iter(["name"]):
        try:
            if p.info["name"] and p.info["name"].lower() == name.lower(): p.terminate(); killed.append(p.pid)
        except Exception: pass
    return {"name": name, "killed_pids": killed}

@tool("clipboard_get", "Read clipboard text", {}, category="sys")
def clipboard_get():
    r = subprocess.run(["powershell","-NoProfile","-Command","Get-Clipboard"], capture_output=True, text=True, timeout=10)
    return {"text": r.stdout.rstrip()[:4000]}

@tool("clipboard_set", "Set clipboard text", {"text": "string"}, category="sys")
def clipboard_set(text):
    subprocess.run(["powershell","-NoProfile","-Command",f"Set-Clipboard -Value '{text}'"], capture_output=True, text=True, timeout=10)
    return {"ok": True}

@tool("screenshot", "Save a screenshot to ~/.dex/screenshots", {}, category="sys")
def screenshot():
    out_dir = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "screenshots"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"shot_{int(time.time())}.png"
    ps = ("Add-Type -AssemblyName System.Windows.Forms; $b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
          "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height; $g=[System.Drawing.Graphics]::FromImage($bmp); "
          f"$g.CopyFromScreen(0,0,0,0,$bmp.Size); $bmp.Save('{path}');")
    subprocess.run(["powershell","-NoProfile","-Command",ps], timeout=15)
    return {"saved": str(path), "exists": path.exists()}
''')

w("daemon/tools/dev.py", '''import subprocess
from guard import guard_path
from registry import tool

@tool("open_in_vscode", "Open a path in VS Code", {"path": "string"}, category="dev")
def open_in_vscode(path):
    guard_path(path, "read")
    subprocess.Popen(["code", path], shell=True)
    return {"opened": path, "editor": "vscode"}

@tool("git_status", "Git status for a repo folder", {"path": "string"}, category="dev")
def git_status(path):
    guard_path(path, "read")
    r = subprocess.run("git status --short --branch", cwd=path, shell=True, capture_output=True, text=True, timeout=30)
    return {"exit": r.returncode, "stdout": r.stdout[:4000], "stderr": r.stderr[:1000]}

@tool("git_commit", "Git add + commit in a repo", {"path": "string", "message": "string"}, category="dev")
def git_commit(path, message):
    guard_path(path, "read")
    r1 = subprocess.run("git add .", cwd=path, shell=True, capture_output=True, text=True, timeout=60)
    r2 = subprocess.run(f'git commit -m "{message}"', cwd=path, shell=True, capture_output=True, text=True, timeout=60)
    return {"add_exit": r1.returncode, "commit_exit": r2.returncode, "stdout": r2.stdout[:3000], "stderr": r2.stderr[:1000]}

@tool("git_push", "Git push current branch", {"path": "string"}, category="dev")
def git_push(path):
    guard_path(path, "read")
    r = subprocess.run("git push", cwd=path, shell=True, capture_output=True, text=True, timeout=120)
    return {"exit": r.returncode, "stdout": r.stdout[:3000], "stderr": r.stderr[:1500]}

@tool("deploy_vercel", "Deploy a folder to Vercel prod", {"path": "string"}, category="dev")
def deploy_vercel(path):
    guard_path(path, "read")
    r = subprocess.run("vercel --prod --yes", cwd=path, shell=True, capture_output=True, text=True, timeout=300)
    return {"exit": r.returncode, "stdout": r.stdout[-3000:], "stderr": r.stderr[-1500:]}
''')

print("FILE 2 DONE")