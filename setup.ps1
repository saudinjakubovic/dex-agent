$ErrorActionPreference = "Stop"
function WF($p, $c) {
  $full = Join-Path (Get-Location) $p
  $d = Split-Path $full -Parent
  if ($d -and !(Test-Path $d)) { New-Item -ItemType Directory -Path $d -Force | Out-Null }
  [System.IO.File]::WriteAllText($full, $c, [System.Text.UTF8Encoding]::new($false))
  Write-Host "wrote $p"
}

WF "README.md" "# Dex Agent`n`n> **Dex Agent doesn't think. It does.**`n`nDex Agent is the open-source **body** for the AI you already use. It plugs into DeepSeek, ChatGPT, Claude, and Gemini — and gives them **hands** on your Windows 10/11 machine.`n`nYou talk. It does. You watch.`n`n- *`"Open GTA San Andreas`"* -> launches the game through Steam`n- *`"Clean up my PC, keep my games`"* -> scans junk, frees space, never touches Steam/Epic/GOG/whitelists`n- *`"Make me a site and deploy to Vercel`"* -> writes code, saves in VS Code, runs, deploys`n`n## Install (Windows 10/11)`n`nRequirements: Python 3.11+, Git, Chrome/Edge`n`n```bat`ngit clone https://github.com/saudinjakubovic/dex-agent.git`ncd dex-agent`npip install -r daemon\requirements.txt`ndexagent.bat`n``` `n`nThen chrome://extensions -> Developer mode -> Load unpacked -> extension/ -> open DeepSeek -> Pair -> Start Agent.`n`n## Safety`n`nSystem files hardblocked. Program Files read/launch only. Games protected. Shell guarded. Everything logged.`n`n## License`n`nMIT.`n"

WF "LICENSE" "MIT License`n`nCopyright (c) 2026 Dex Agent contributors`n`nPermission is hereby granted, free of charge, to any person obtaining a copy of this software and associated documentation files (the `"Software`"), to deal in the Software without restriction, including without limitation the rights to use, copy, modify, merge, publish, distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the Software is furnished to do so, subject to the following conditions:`n`nThe above copyright notice and this permission notice shall be included in all copies or substantial portions of the Software.`n`nTHE SOFTWARE IS PROVIDED `"AS IS`", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.`n"

WF ".gitignore" "__pycache__/`n*.pyc`n*.pyo`n.venv/`nvenv/`nenv/`n.env`n*.db`n*.sqlite`n.dex/`nnode_modules/`ndist/`nbuild/`n*.log`n.DS_Store`nThumbs.db`n.idea/`n.vscode/`n*.swp`n"

WF "dexagent.bat" "@echo off`r`ntitle Dex Agent - live log`r`ncd /d `"%~dp0`"`r`nif not exist daemon\main.py (`r`n  echo [DEX] daemon\main.py not found. Run from repo root.`r`n  pause`r`n  exit /b 1`r`n)`r`npython daemon\main.py`r`npause`r`n"

WF "dexagent.ini" "[daemon]`nhost = 127.0.0.1`nport = 8765`ntoken = change-me-on-first-run`nlog_level = info`ndb_path = %USERPROFILE%\.dex\actions.db`n`n[guard]`nhardblock_system = true`nprotect_games = true`ndry_run_destructive = true`n`n[protected_paths]`n; add your cracked games folder here`n; my_cracked_games = C:\Users\me\Documents\Games`n`n[allowed_roots]`ndesktop = %USERPROFILE%\Desktop`ndocuments = %USERPROFILE%\Documents`ndownloads = %USERPROFILE%\Downloads`n"

WF "daemon\requirements.txt" "websockets>=12.0`npsutil>=5.9`n"
WF "daemon\__init__.py" ""
WF "daemon\tools\__init__.py" ""

WF "daemon\config.py" @"
"""Dex Agent - config loader."""
import configparser
import os
import secrets
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
INI_PATH = REPO_ROOT / "dexagent.ini"
DEX_HOME = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".dex"
DEX_HOME.mkdir(parents=True, exist_ok=True)

DEFAULTS = {
    "daemon": {
        "host": "127.0.0.1",
        "port": "8765",
        "token": "",
        "log_level": "info",
        "db_path": str(DEX_HOME / "actions.db"),
    },
    "guard": {
        "hardblock_system": "true",
        "protect_games": "true",
        "dry_run_destructive": "true",
    },
}


def _load():
    cp = configparser.ConfigParser()
    if INI_PATH.exists():
        cp.read(INI_PATH, encoding="utf-8")
    else:
        for section, vals in DEFAULTS.items():
            cp[section] = vals
    for section, vals in DEFAULTS.items():
        if section not in cp:
            cp[section] = {}
        for k, v in vals.items():
            if k not in cp[section]:
                cp[section][k] = v
    if not cp["daemon"].get("token") or cp["daemon"]["token"] in ("change-me-on-first-run", ""):
        cp["daemon"]["token"] = secrets.token_hex(16)
        _save(cp)
    return cp


def _save(cp):
    with open(INI_PATH, "w", encoding="utf-8") as f:
        cp.write(f)


class Config:
    def __init__(self):
        self._cp = _load()

    @property
    def host(self): return self._cp["daemon"]["host"]

    @property
    def port(self): return int(self._cp["daemon"]["port"])

    @property
    def token(self): return self._cp["daemon"]["token"]

    @property
    def db_path(self): return self._cp["daemon"]["db_path"]

    @property
    def hardblock(self): return self._cp["guard"].getboolean("hardblock_system")

    @property
    def protect_games(self): return self._cp["guard"].getboolean("protect_games")

    @property
    def dry_run_default(self): return self._cp["guard"].getboolean("dry_run_destructive")

    def protected_paths(self):
        out = []
        if "protected_paths" in self._cp:
            for k, v in self._cp["protected_paths"].items():
                if v.strip():
                    out.append(os.path.expandvars(v.strip()))
        return out

    def allowed_roots(self):
        out = []
        if "allowed_roots" in self._cp:
            for k, v in self._cp["allowed_roots"].items():
                if v.strip():
                    out.append(os.path.expandvars(v.strip()))
        return out


CONFIG = Config()
"@

WF "daemon\guard.py" @"
"""Dex Agent - the guard. System hardblock, Program Files, game protection, shell guard."""
import os
import re
from pathlib import Path
from config import CONFIG


class GuardError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


HARD_BLOCKED_ENV = [
    r"%SystemRoot%",
    r"%windir%",
    r"%SystemDrive%\Windows",
    r"%ProgramData%",
    r"%SystemDirectory%",
    r"C:\Boot",
    r"C:\Recovery",
    r"C:\System Volume Information",
    r"C:\PerfLogs",
    r"C:\$Recycle.Bin",
    r"C:\Users\Default",
]

HARD_BLOCKED_FILES = [
    r"C:\pagefile.sys",
    r"C:\hiberfil.sys",
    r"C:\swapfile.sys",
    r"C:\bootmgr",
    r"C:\BOOTNXT",
]

PROGRAM_FILES_ENV = [
    r"%ProgramFiles%",
    r"%ProgramFiles(x86)%",
]


def _expand(p):
    return os.path.expandvars(os.path.expanduser(p))


def _norm(p):
    try:
        resolved = str(Path(_expand(p)).resolve())
    except Exception:
        resolved = _expand(p)
    return os.path.normcase(os.path.normpath(resolved))


def _under(norm_path, root):
    root_n = os.path.normcase(os.path.normpath(_expand(root)))
    return norm_path == root_n or norm_path.startswith(root_n + os.sep)


def is_system_path(path):
    if not path:
        return False
    n = _norm(path)
    for env_p in HARD_BLOCKED_ENV:
        if _under(n, env_p):
            return True
    for f in HARD_BLOCKED_FILES:
        if n == os.path.normcase(os.path.normpath(_expand(f))):
            return True
    lower = n.lower()
    for name in ("system32", "syswow64", "winsxs"):
        if os.sep + name in lower:
            return True
    return False


def is_program_files(path):
    if not path:
        return False
    n = _norm(path)
    return any(_under(n, pf) for pf in PROGRAM_FILES_ENV)


def _auto_detect_game_paths():
    paths = []
    steam_roots = [
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam"),
        os.path.expandvars(r"%ProgramFiles%\Steam"),
        r"C:\Steam",
        r"D:\Steam",
    ]
    for root in steam_roots:
        vdf = Path(root) / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            paths.append(str(Path(root) / "steamapps" / "common"))
            try:
                txt = vdf.read_text(encoding="utf-8", errors="ignore")
                for m in re.finditer(r'"path"\s+"([^"]+)"', txt):
                    lib = m.group(1).replace("\\\\", "\\")
                    paths.append(str(Path(lib) / "steamapps" / "common"))
            except Exception:
                pass
    epics = [
        os.path.expandvars(r"%ProgramFiles%\Epic Games"),
        r"C:\Epic Games",
    ]
    paths.extend([p for p in epics if Path(p).exists()])
    gog = os.path.expandvars(r"%ProgramFiles(x86)%\GOG Galaxy\Games")
    if Path(gog).exists():
        paths.append(gog)
    paths.extend(CONFIG.protected_paths())
    return [str(Path(p)) for p in paths if p]


GAME_PATHS = _auto_detect_game_paths()


def is_protected_game_path(path):
    if not CONFIG.protect_games or not path:
        return False
    n = _norm(path)
    for gp in GAME_PATHS:
        if _under(n, gp):
            return True
    return False


WRITE_ACTIONS = {"write", "delete", "uninstall", "modify"}


def guard_path(path, action):
    if not path:
        raise GuardError("bad_path", "empty path")
    if is_system_path(path):
        raise GuardError("system_protected", f"{path} is a system path - hard-blocked.")
    if is_program_files(path):
        if action in WRITE_ACTIONS:
            raise GuardError("program_files_protected", f"{path} is under Program Files - {action} blocked.")
        return True
    if is_protected_game_path(path):
        if action in WRITE_ACTIONS:
            raise GuardError("game_protected", f"{path} is a protected game path - {action} blocked.")
        return True
    return True


SHELL_ALLOWLIST = {
    "python", "python3", "py", "pip", "pip3",
    "node", "npm", "npx", "yarn", "pnpm",
    "git", "code", "vercel", "gh",
    "ls", "dir", "cat", "type", "echo", "mkdir", "md", "touch",
    "cp", "copy", "xcopy", "robocopy", "curl", "wget", "ping",
    "tree", "find", "findstr", "grep", "rg", "where", "which",
    "python.exe", "node.exe", "git.exe", "code.cmd", "vercel.cmd",
}

SHELL_BLOCK_PATTERNS = [
    r"\bformat\b",
    r"\bdiskpart\b",
    r"\bbcdedit\b",
    r"\bbootrec\b",
    r"\breg\s+(add|delete|import|restore)\s+hk(lm|cr|u\\)",
    r"\btakeown\b",
    r"\bicacls\b",
    r"\bsc\s+(stop|delete|config)\b",
    r"\bnet\s+(user|localgroup|stop|start)\b",
    r"\bshutdown\s+/[srf]",
    r"\btaskkill\s+/f\s+/im\s+(explorer|lsass|csrss|wininit|services|svchost)",
    r"powershell\s+.*-enc",
    r"\bcmd\s+/c\s+del\s+/[fsq]",
    r"\brd\s+/s\s+/q\s+c:\\windows",
    r"\bdel\s+/f\s+/s\s+/q\s+c:\\windows",
    r"\brm\s+-rf\s+/(\s|$)",
    r"base64\s+-d\s*\|",
    r"\.\./\.\./\.\.",
]


def _looks_like_path(tok):
    return ("\\" in tok or "/" in tok or ":" in tok) and len(tok) > 1


def guard_shell(cmd):
    if not cmd or not cmd.strip():
        raise GuardError("empty_command", "empty command")
    first = cmd.strip().split()[0].lower().strip('"').strip("'")
    base = os.path.basename(first)
    if first not in SHELL_ALLOWLIST and base not in SHELL_ALLOWLIST:
        raise GuardError("command_not_allowed", f"'{first}' is not allowlisted.")
    for pat in SHELL_BLOCK_PATTERNS:
        if re.search(pat, cmd, re.IGNORECASE):
            raise GuardError("command_blocked", f"command matches blocked pattern: {pat}")
    for tok in re.split(r"\s+", cmd):
        t = tok.strip('"').strip("'")
        if _looks_like_path(t) and is_system_path(t):
            raise GuardError("system_protected", f"command touches system path: {t}")
    return True
"@

WF "daemon\db.py" @"
"""Dex Agent - SQLite action log."""
import sqlite3
import time
from pathlib import Path
from config import CONFIG

SCHEMA = '''
CREATE TABLE IF NOT EXISTS actions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ts REAL NOT NULL,
    tool TEXT NOT NULL,
    args TEXT,
    ok INTEGER NOT NULL,
    dry_run INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    result TEXT,
    reversible INTEGER NOT NULL DEFAULT 0,
    undone INTEGER NOT NULL DEFAULT 0
);
'''


class DB:
    def __init__(self, path=None):
        self.path = path or CONFIG.db_path
        Path(self.path).parent.mkdir(parents=True, exist_ok=True)
        self.conn = sqlite3.connect(self.path, check_same_thread=False)
        self.conn.executescript(SCHEMA)
        self.conn.commit()

    def log(self, tool, args, ok, dry_run, error=None, result=None, reversible=False):
        cur = self.conn.execute(
            "INSERT INTO actions (ts, tool, args, ok, dry_run, error, result, reversible) VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (time.time(), tool, str(args), 1 if ok else 0, 1 if dry_run else 0, error, str(result), 1 if reversible else 0),
        )
        self.conn.commit()
        return cur.lastrowid

    def get(self, log_id):
        return self.conn.execute("SELECT * FROM actions WHERE id = ?", (log_id,)).fetchone()

    def mark_undone(self, log_id):
        self.conn.execute("UPDATE actions SET undone = 1 WHERE id = ?", (log_id,))
        self.conn.commit()
"@

WF "daemon\registry.py" @"
"""Dex Agent - tool registry."""
import importlib
import pkgutil
from pathlib import Path

_REGISTRY = {}


def tool(name, description="", params=None, destructive=False):
    def deco(fn):
        _REGISTRY[name] = {
            "name": name,
            "description": description,
            "params": params or {},
            "destructive": destructive,
            "fn": fn,
        }
        return fn
    return deco


def get(name): return _REGISTRY.get(name)
def all_tools(): return dict(_REGISTRY)
def list_names(): return sorted(_REGISTRY.keys())


def load_all():
    here = Path(__file__).parent / "tools"
    for mod in pkgutil.iter_modules([str(here)]):
        importlib.import_module(f"tools.{mod.name}")
    return list_names()
"@

WF "daemon\main.py" @"
"""Dex Agent - daemon entry point. WebSocket server + live CMD log."""
import asyncio
import json
import sys
from pathlib import Path
import websockets

sys.path.insert(0, str(Path(__file__).resolve().parent))
import config, guard, registry
from db import DB

C = config.CONFIG
DBI = DB()
G, R, Y, B, X = "\033[92m", "\033[91m", "\033[93m", "\033[96m", "\033[0m"


def log(msg, color=""):
    print(f"{color}[DEX]{X} {msg}", flush=True)


async def handle(ws):
    log(f"client connected: {ws.remote_address}", G)
    try:
        async for raw in ws:
            try: msg = json.loads(raw)
            except Exception:
                await ws.send(json.dumps({"type": "error", "error": "bad_json"}))
                continue
            if msg.get("token") != C.token:
                await ws.send(json.dumps({"type": "tool_result", "id": msg.get("id"), "ok": False, "error": "bad_token", "message": "pairing token mismatch"}))
                continue
            if msg.get("type") == "ping":
                await ws.send(json.dumps({"type": "pong"}))
            elif msg.get("type") == "tool_call":
                await run_tool(ws, msg)
    except websockets.ConnectionClosed:
        pass
    finally:
        log("client disconnected", Y)


async def run_tool(ws, msg):
    tid = msg.get("id") or "0"
    name = msg.get("tool")
    args = msg.get("args") or {}
    dry_run = msg.get("dry_run", False)
    log(f"<- tool_call: {name} {json.dumps(args)[:160]}", B)
    t = registry.get(name)
    if not t:
        await ws.send(json.dumps({"type": "tool_result", "id": tid, "ok": False, "error": "unknown_tool"}))
        return
    try:
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(None, lambda: t["fn"](**args))
        ok, err = True, None
    except guard.GuardError as e:
        ok, err, result = False, f"{e.code}: {e.message}", {"error": e.code}
    except Exception as e:
        ok, err, result = False, f"{type(e).__name__}: {e}", {"error": str(e)}
    log(f"-> {'result' if ok else 'BLOCKED'}: {err or str(result)[:160]}", G if ok else R)
    dbid = DBI.log(name, args, ok, dry_run, error=err, result=result)
    await ws.send(json.dumps({"type": "tool_result", "id": tid, "ok": ok, "dry_run": dry_run, "data": result, "error": err, "log_id": dbid}))


async def main():
    names = registry.load_all()
    log(f"tools loaded: {', '.join(names)}")
    log(f"token: {C.token}", Y)
    log(f"listening on ws://{C.host}:{C.port}")
    log("ready. waiting for extension...")
    async with websockets.serve(handle, C.host, C.port):
        await asyncio.Future()


if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: log("shutdown", Y)
"@

WF "daemon\tools\ping.py" @"
from registry import tool

@tool("ping", "Health check", {})
def ping():
    return {"pong": True}
"@

WF "daemon\tools\fs.py" @"
import os, shutil
from pathlib import Path
from guard import guard_path
from registry import tool

@tool("read_file", "Read a file", {"path": "string"})
def read_file(path):
    guard_path(path, "read")
    return {"content": Path(path).read_text(encoding="utf-8", errors="replace")}

@tool("write_file", "Write a file", {"path": "string", "content": "string"}, destructive=True)
def write_file(path, content):
    guard_path(path, "write")
    p = Path(path); p.parent.mkdir(parents=True, exist_ok=True); p.write_text(content, encoding="utf-8")
    return {"written": str(p), "bytes": len(content)}

@tool("list_dir", "List a directory", {"path": "string"})
def list_dir(path):
    guard_path(path, "list")
    return {"entries": [e.name for e in Path(path).iterdir()]}

@tool("stat_path", "Stat a path", {"path": "string"})
def stat_path(path):
    guard_path(path, "stat")
    p = Path(path)
    if not p.exists(): return {"exists": False}
    st = p.stat()
    return {"exists": True, "size": st.st_size, "mtime": st.st_mtime, "is_dir": p.is_dir()}

@tool("delete_folder", "Delete a folder", {"path": "string", "dry_run": "bool"}, destructive=True)
def delete_folder(path, dry_run=True):
    guard_path(path, "delete")
    p = Path(path)
    if not p.exists(): return {"exists": False}
    if dry_run: return {"dry_run": True, "would_delete": str(p)}
    shutil.rmtree(p)
    return {"deleted": str(p)}

@tool("scan_junk", "Scan temp/cache junk", {"paths": "array?"})
def scan_junk(paths=None):
    candidates = paths or [os.path.expandvars(r"%TEMP%"), os.path.expandvars(r"%LOCALAPPDATA%\Temp")]
    total = items = 0
    for c in candidates:
        p = Path(c)
        if not p.exists(): continue
        for root, _, files in os.walk(p):
            for f in files:
                try: total += (Path(root) / f).stat().st_size; items += 1
                except Exception: pass
    return {"junk_bytes": total, "items": items}
"@

WF "daemon\tools\shell.py" @"
import subprocess
from guard import guard_shell
from registry import tool

@tool("run_shell", "Run a shell command (guarded)", {"cmd": "string", "cwd": "string?", "timeout": "number?"}, destructive=True)
def run_shell(cmd, cwd=None, timeout=60):
    guard_shell(cmd)
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return {"exit": r.returncode, "stdout": r.stdout[:5000], "stderr": r.stderr[:2000]}
"@

WF "daemon\tools\apps.py" @"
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
"@

WF "scripts\client_test.py" @"
import asyncio, json, sys, websockets

async def main():
    token = sys.argv[1] if len(sys.argv) > 1 else 'change-me-on-first-run'
    async with websockets.connect('ws://127.0.0.1:8765') as ws:
        await ws.send(json.dumps({'type': 'ping'}))
        print('server:', await ws.recv())
        await ws.send(json.dumps({'type': 'tool_call', 'id': '1', 'token': token, 'tool': 'ping', 'args': {}}))
        print('ping:', await ws.recv())
        await ws.send(json.dumps({'type': 'tool_call', 'id': '2', 'token': token, 'tool': 'run_shell', 'args': {'cmd': 'del C:\\\\Windows\\\\System32\\\\foo.dll'}}))
        print('blocked:', await ws.recv())

if __name__ == '__main__':
    asyncio.run(main())
"@

WF "extension\manifest.json" @'
{
  "manifest_version": 3,
  "name": "Dex Agent",
  "version": "0.1.0",
  "description": "Give your AI hands.",
  "permissions": ["storage", "activeTab"],
  "host_permissions": ["https://chat.deepseek.com/*"],
  "background": { "service_worker": "background.js" },
  "content_scripts": [
    {
      "matches": ["https://chat.deepseek.com/*"],
      "js": ["content/common.js", "content/deepseek.js"],
      "css": ["content/sidebar.css"]
    }
  ],
  "action": { "default_popup": "popup.html" }
}
'@

WF "extension\popup.html" '<!doctype html><html><head><meta charset="utf-8"><title>Dex Agent</title></head><body><h3>Dex Agent</h3><p>Sidebar lives on DeepSeek.</p></body></html>'
WF "extension\popup.js" "console.log('Dex Agent popup');"

WF "extension\background.js" @'
const DAEMON_URL = "ws://127.0.0.1:8765";
let ws = null;
function connect() {
  if (ws && ws.readyState === WebSocket.OPEN) return;
  ws = new WebSocket(DAEMON_URL);
  ws.onopen = () => chrome.runtime.sendMessage({ type: "dex_status", online: true });
  ws.onclose = () => chrome.runtime.sendMessage({ type: "dex_status", online: false });
}
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "dex_connect") { connect(); sendResponse({ ok: true }); }
  if (msg.type === "dex_send" && ws) { ws.send(JSON.stringify(msg.payload)); sendResponse({ ok: true }); }
  return true;
});
'@

WF "extension\content\sidebar.css" @'
#dex-sidebar {
  position: fixed; left: 0; top: 80px; width: 220px;
  background: #111; color: #eee; font-family: monospace;
  border-right: 1px solid #333; padding: 12px; z-index: 99999;
}
#dex-sidebar .dot { display:inline-block; width:8px; height:8px; border-radius:50%; margin-right:6px; }
#dex-sidebar .offline { background:#e33; }
#dex-sidebar .online { background:#3e3; }
'@

WF "extension\content\common.js" @'
window.DEX = window.DEX || {};
window.DEX.parseToolCalls = function(text) {
  const re = /```dex\s*([\s\S]*?)```/g;
  const out = [];
  let m;
  while ((m = re.exec(text)) !== null) {
    try { out.push(JSON.parse(m[1].trim())); } catch (e) {}
  }
  return out;
};
'@

WF "extension\content\deepseek.js" @'
(function() {
  const sidebar = document.createElement("div");
  sidebar.id = "dex-sidebar";
  sidebar.innerHTML = `
    <div><span class="dot offline" id="dex-dot"></span><b>DEX AGENT</b></div>
    <div id="dex-status">Offline</div>
    <button id="dex-start" disabled>Start</button>
    <div id="dex-hint">Run dexagent.bat to start daemon</div>
  `;
  document.body.appendChild(sidebar);
  chrome.runtime.sendMessage({ type: "dex_connect" });
  chrome.runtime.onMessage.addListener((msg) => {
    if (msg.type === "dex_status") {
      document.getElementById("dex-dot").className = "dot " + (msg.online ? "online" : "offline");
      document.getElementById("dex-status").textContent = msg.online ? "Online" : "Offline";
      document.getElementById("dex-start").disabled = !msg.online;
      document.getElementById("dex-hint").textContent = msg.online ? "Agent ready" : "Run dexagent.bat to start daemon";
    }
  });
})();
'@

WF "docs\plugins.md" "# Writing a Dex Agent tool`n`nEvery tool is a small Python file in daemon/tools/:`n`n``````python`nfrom registry import tool`n`n@tool(`"hello`", `"Say hello`", {`"name`": `"string`"})`ndef hello(name):`n    return {`"message`": f`"hello, {name}`"}`n```````n`nRestart the daemon."
WF "docs\security.md" "# Dex Agent - Security model`n`n- Layer 1: system hardblock (C:\Windows, ProgramData, Boot, Registry HKLM/HKCR)`n- Layer 2: Program Files - read/launch only`n- Layer 3: game protection (Steam/Epic/GOG/whitelists)`n- Shell guard: allowlist + block patterns + path resolver"
WF "docs\architecture.md" "# Dex Agent Architecture`n`nExtension (browser) -> WebSocket -> Daemon (localhost:8765) -> tools + guard + SQLite log."
WF "protocol\CONTRACT.md" "# Dex Agent Protocol Contract v1`n`nTool calls are emitted as `` ```dex {`"tool`": ..., `"args`": ...} ``` `` blocks. One per message. Daemon returns tool_result over WebSocket."
WF "protocol\schema.json" '{"$schema":"http://json-schema.org/draft-07/schema#","title":"Dex Agent Wire Protocol v1"}'
WF "tests\test_guard.py" "from daemon.guard import is_system_path, guard_shell, GuardError`n`ndef test_system_block():`n    assert is_system_path(r'C:\\Windows\\System32')`n`ndef test_shell_block():`n    try:`n        guard_shell('del C:\\\\Windows\\\\System32\\\\foo.dll')`n        assert False`n    except GuardError:`n        assert True"
WF "tests\test_registry.py" "from daemon import registry`n`ndef test_registry_has_ping():`n    registry.load_all()`n    assert 'ping' in registry.list_names()"
WF "tests\test_daemon.py" "def test_placeholder():`n    assert True"
WF "scripts\install.sh" "#!/usr/bin/env bash`npip install -r daemon/requirements.txt"
WF ".github\workflows\ci.yml" "name: CI`non: [push, pull_request]`njobs:`n  test:`n    runs-on: windows-latest`n    steps:`n      - uses: actions/checkout@v4`n      - uses: actions/setup-python@v5`n        with: { python-version: '3.11' }`n      - run: pip install -r daemon/requirements.txt pytest`n      - run: pytest tests"
WF ".github\ISSUE_TEMPLATE\bug.md" "---`nname: Bug report`nabout: Report a bug`n---"
WF ".github\ISSUE_TEMPLATE\feature.md" "---`nname: Feature request`nabout: Suggest a tool or feature`n---"

Write-Host "`nDONE. Repo skeleton written." -ForegroundColor Green