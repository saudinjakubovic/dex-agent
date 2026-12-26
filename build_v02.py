from pathlib import Path
R = Path.cwd()
def w(p, c):
    x = R / p; x.parent.mkdir(parents=True, exist_ok=True); x.write_text(c, encoding="utf-8"); print("wrote", p)

w("daemon/requirements.txt", "websockets>=12.0\npsutil>=5.9\n")
w("daemon/__init__.py", "")
w("daemon/tools/__init__.py", "")

w("daemon/config.py", '''import configparser, os, secrets
from pathlib import Path
INI = Path(__file__).resolve().parent.parent / "dexagent.ini"
H = Path(os.environ.get("USERPROFILE", str(Path.home()))) / ".dex"
H.mkdir(parents=True, exist_ok=True)
def _load():
    cp = configparser.ConfigParser(interpolation=None)
    if INI.exists(): cp.read(INI, encoding="utf-8")
    else: cp["daemon"] = {"host":"127.0.0.1","port":"8765","token":"","log_level":"info","db_path":str(H/"actions.db")}
    if not cp.has_section("daemon"): cp["daemon"] = {}
    for k, v in {"host":"127.0.0.1","port":"8765","token":"","db_path":str(H/"actions.db")}.items():
        if k not in cp["daemon"] or not cp["daemon"][k]: cp["daemon"][k] = v
    if cp["daemon"]["token"] in ("","change-me-on-first-run"):
        cp["daemon"]["token"] = secrets.token_hex(16)
        with open(INI, "w", encoding="utf-8") as f: cp.write(f)
    return cp
_cp = _load()
class Config:
    host = _cp["daemon"]["host"]
    port = int(_cp["daemon"]["port"])
    token = _cp["daemon"]["token"]
    db_path = str(Path(os.path.expandvars(_cp["daemon"]["db_path"])))
    def protected_paths(self):
        out = []
        if "protected_paths" in _cp:
            for _, v in _cp["protected_paths"].items():
                if v.strip(): out.append(os.path.expandvars(v.strip()))
        return out
CONFIG = Config()
''')

w("daemon/guard.py", '''import os, re
from pathlib import Path
from config import CONFIG
class GuardError(Exception):
    def __init__(self, code, msg): super().__init__(msg); self.code = code; self.message = msg
HB_ENV = [r"%SystemRoot%", r"%windir%", r"%SystemDrive%\\Windows", r"%ProgramData%", r"%SystemDirectory%", r"C:\\Boot", r"C:\\Recovery", r"C:\\System Volume Information", r"C:\\PerfLogs", r"C:\\$Recycle.Bin", r"C:\\Users\\Default"]
HB_FILES = [r"C:\\pagefile.sys", r"C:\\hiberfil.sys", r"C:\\swapfile.sys", r"C:\\bootmgr", r"C:\\BOOTNXT"]
PF_ENV = [r"%ProgramFiles%", r"%ProgramFiles(x86)%"]
def _e(p): return os.path.expandvars(os.path.expanduser(p))
def _n(p):
    try: r = str(Path(_e(p)).resolve())
    except Exception: r = _e(p)
    return os.path.normcase(os.path.normpath(r))
def _u(n, r):
    rn = os.path.normcase(os.path.normpath(_e(r)))
    return n == rn or n.startswith(rn + os.sep)
def is_system_path(p):
    if not p: return False
    n = _n(p)
    if any(_u(n, e) for e in HB_ENV): return True
    if any(n == os.path.normcase(os.path.normpath(_e(f))) for f in HB_FILES): return True
    low = n.lower()
    return any(os.sep + x in low for x in ("system32","syswow64","winsxs"))
def is_program_files(p): return bool(p) and any(_u(_n(p), x) for x in PF_ENV)
def _games():
    out = []
    for root in [os.path.expandvars(r"%ProgramFiles(x86)%\\Steam"), os.path.expandvars(r"%ProgramFiles%\\Steam"), r"C:\\Steam", r"D:\\Steam"]:
        vdf = Path(root) / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            out.append(str(Path(root)/"steamapps"/"common"))
            try:
                for m in re.finditer(r'"path"\\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                    out.append(str(Path(m.group(1).replace("\\\\\\\\","\\\\"))/"steamapps"/"common"))
            except Exception: pass
    for p in [os.path.expandvars(r"%ProgramFiles%\\Epic Games"), r"C:\\Epic Games", os.path.expandvars(r"%ProgramFiles(x86)%\\GOG Galaxy\\Games")]:
        if Path(p).exists(): out.append(p)
    out.extend(CONFIG.protected_paths())
    return [str(Path(x)) for x in out if x]
GAMES = _games()
def is_game(p): return bool(p) and any(_u(_n(p), g) for g in GAMES)
WA = {"write","delete","uninstall","modify"}
def guard_path(p, action):
    if not p: raise GuardError("bad_path", "empty path")
    if is_system_path(p): raise GuardError("system_protected", f"{p} is a system path - hard-blocked.")
    if is_program_files(p) and action in WA: raise GuardError("program_files_protected", f"{p} under Program Files - {action} blocked.")
    if is_game(p) and action in WA: raise GuardError("game_protected", f"{p} is a protected game path - {action} blocked.")
    return True
ALLOW = {"python","python3","py","pip","pip3","node","npm","npx","yarn","pnpm","git","code","vercel","gh","ls","dir","cat","type","echo","mkdir","md","touch","cp","copy","xcopy","robocopy","curl","wget","ping","tree","find","findstr","grep","rg","where","which","python.exe","node.exe","git.exe","code.cmd","vercel.cmd","powershell","powershell.exe"}
BLOCK = [r"\\bformat\\b", r"\\bdiskpart\\b", r"\\bbcdedit\\b", r"\\bbootrec\\b", r"\\breg\\s+(add|delete|import|restore)\\s+hk(lm|cr|u\\\\)", r"\\btakeown\\b", r"\\bicacls\\b", r"\\bsc\\s+(stop|delete|config)\\b", r"\\bnet\\s+(user|localgroup|stop|start)\\b", r"\\bshutdown\\s+/[srf]", r"\\btaskkill\\s+/f\\s+/im\\s+(explorer|lsass|csrss|wininit|services|svchost)", r"powershell\\s+.*-enc", r"\\bcmd\\s+/c\\s+del\\s+/[fsq]", r"\\brd\\s+/s\\s+/q\\s+c:\\\\windows", r"\\bdel\\s+/f\\s+/s\\s+/q\\s+c:\\\\windows", r"\\brm\\s+-rf\\s+/(\\s|$)", r"base64\\s+-d\\s*\\|", r"\\.\\./\\.\\./\\.\\."]
def guard_shell(cmd):
    if not cmd or not cmd.strip(): raise GuardError("empty_command", "empty command")
    first = cmd.strip().split()[0].lower().strip('"').strip("'")
    if first not in ALLOW and os.path.basename(first) not in ALLOW: raise GuardError("command_not_allowed", f"'{first}' not allowlisted.")
    for pat in BLOCK:
        if re.search(pat, cmd, re.IGNORECASE): raise GuardError("command_blocked", f"blocked pattern: {pat}")
    for tok in re.split(r"\\s+", cmd):
        t = tok.strip('"').strip("'")
        if ("\\\\" in t or "/" in t or ":" in t) and len(t) > 1 and is_system_path(t):
            raise GuardError("system_protected", f"touches system path: {t}")
    return True
''')

w("daemon/db.py", '''import sqlite3, time
from config import CONFIG
SCHEMA = "CREATE TABLE IF NOT EXISTS actions (id INTEGER PRIMARY KEY AUTOINCREMENT, ts REAL, tool TEXT, args TEXT, ok INTEGER, dry_run INTEGER, error TEXT, result TEXT, duration_ms INTEGER);"
class DB:
    def __init__(self):
        self.conn = sqlite3.connect(CONFIG.db_path, check_same_thread=False)
        self.conn.executescript(SCHEMA); self.conn.commit()
    def log(self, tool, args, ok, dry_run, error=None, result=None, duration_ms=0):
        c = self.conn.execute("INSERT INTO actions (ts,tool,args,ok,dry_run,error,result,duration_ms) VALUES (?,?,?,?,?,?,?,?)",
                              (time.time(), tool, str(args), int(ok), int(dry_run), error, str(result), int(duration_ms)))
        self.conn.commit(); return c.lastrowid
''')

w("daemon/registry.py", '''import importlib, pkgutil
from pathlib import Path
R = {}
def tool(name, description="", params=None, destructive=False, category="core"):
    def d(fn): R[name] = {"name":name,"description":description,"params":params or {},"destructive":destructive,"category":category,"fn":fn}; return fn
    return d
def get(n): return R.get(n)
def list_names(): return sorted(R.keys())
def load_all():
    for m in pkgutil.iter_modules([str(Path(__file__).parent/"tools")]):
        importlib.import_module(f"tools.{m.name}")
    return list_names()
''')

w("daemon/main.py", '''import asyncio, json, sys, time
from pathlib import Path
import websockets
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config, guard, registry
from db import DB
C = config.CONFIG; DBI = DB()
G,R,Y,B,X = "\\033[92m","\\033[91m","\\033[93m","\\033[96m","\\033[0m"
def log(m, c=""): print(f"{c}[DEX]{X} {m}", flush=True)
async def handle(ws):
    log(f"client connected: {ws.remote_address}", G)
    try:
        async for raw in ws:
            try: msg = json.loads(raw)
            except Exception: await ws.send(json.dumps({"type":"error","error":"bad_json"})); continue
            if msg.get("token") != C.token:
                await ws.send(json.dumps({"type":"tool_result","id":msg.get("id"),"tool":msg.get("tool"),"ok":False,"error":"bad_token"})); continue
            if msg.get("type") == "ping": await ws.send(json.dumps({"type":"pong"}))
            elif msg.get("type") == "tool_call": await run_tool(ws, msg)
    except websockets.ConnectionClosed: pass
    finally: log("client disconnected", Y)
async def run_tool(ws, msg):
    tid = msg.get("id") or "0"; name = msg.get("tool"); args = msg.get("args") or {}; dry = msg.get("dry_run", False)
    log(f"<- {name} {json.dumps(args)[:160]}", B)
    t = registry.get(name)
    if not t:
        err = f"unknown tool: {name}"; log(f"-> BLOCKED: {err}", R)
        d = DBI.log(name, args, False, dry, error=err)
        await ws.send(json.dumps({"type":"tool_result","id":tid,"tool":name,"ok":False,"error":"unknown_tool","message":err,"log_id":d})); return
    if t["destructive"] and not dry and not msg.get("approved"): dry = True
    t0 = time.time()
    try:
        res = await asyncio.get_event_loop().run_in_executor(None, lambda: t["fn"](**args)); ok, err = True, None
    except guard.GuardError as e: ok, err, res = False, f"{e.code}: {e.message}", {"error":e.code}
    except Exception as e: ok, err, res = False, f"{type(e).__name__}: {e}", {"error":str(e)}
    dur = int((time.time()-t0)*1000)
    log(f"-> {'result' if ok else 'BLOCKED'} ({dur}ms): {err or json.dumps(res)[:200]}", G if ok else R)
    d = DBI.log(name, args, ok, dry, error=err, result=res, duration_ms=dur)
    await ws.send(json.dumps({"type":"tool_result","id":tid,"tool":name,"ok":ok,"dry_run":dry,"duration_ms":dur,"data":res,"error":err,"log_id":d}))
async def main():
    n = registry.load_all()
    log(f"tools loaded ({len(n)}): {', '.join(n)}")
    log(f"token: {C.token}", Y); log(f"listening on ws://{C.host}:{C.port}"); log("ready.")
    async with websockets.serve(handle, C.host, C.port): await asyncio.Future()
if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: log("shutdown", Y)
''')

print("FILE 1 DONE")