import os, webbrowser
from registry import tool

@tool("launch_app", "Launch an app or game by name", {"name": "string"})
def launch_app(name):
    if name.lower().startswith("gta") or name.lower() in ("gta san andreas", "gta sa"):
        try: os.startfile("steam://rungameid/12120"); return {"launched": "GTA San Andreas", "via": "steam"}
        except Exception: pass
    try: os.startfile(name); return {"launched": name}
    except Exception: return {"error": f"could not launch {name}"}

@tool("open_url", "Open URL in browser", {"url": "string"})
def open_url(url):
    webbrowser.open(url); return {"opened": url}

@tool("open_folder", "Open folder in Explorer", {"path": "string"})
def open_folder(path):
    os.startfile(path); return {"opened": path}
