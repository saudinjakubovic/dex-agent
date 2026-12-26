import os, subprocess, webbrowser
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
    for root in [os.path.expandvars(r"%APPDATA%\Microsoft\Windows\Start Menu\Programs"), r"C:\ProgramData\Microsoft\Windows\Start Menu\Programs"]:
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
