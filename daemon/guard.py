import os, re
from pathlib import Path
from config import CONFIG
class GuardError(Exception):
    def __init__(self, code, msg): super().__init__(msg); self.code = code; self.message = msg
HB_ENV = [r"%SystemRoot%", r"%windir%", r"%SystemDrive%\Windows", r"%ProgramData%", r"%SystemDirectory%", r"C:\Boot", r"C:\Recovery", r"C:\System Volume Information", r"C:\PerfLogs", r"C:\$Recycle.Bin", r"C:\Users\Default"]
HB_FILES = [r"C:\pagefile.sys", r"C:\hiberfil.sys", r"C:\swapfile.sys", r"C:\bootmgr", r"C:\BOOTNXT"]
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
    for root in [os.path.expandvars(r"%ProgramFiles(x86)%\Steam"), os.path.expandvars(r"%ProgramFiles%\Steam"), r"C:\Steam", r"D:\Steam"]:
        vdf = Path(root) / "steamapps" / "libraryfolders.vdf"
        if vdf.exists():
            out.append(str(Path(root)/"steamapps"/"common"))
            try:
                for m in re.finditer(r'"path"\s+"([^"]+)"', vdf.read_text(encoding="utf-8", errors="ignore")):
                    out.append(str(Path(m.group(1).replace("\\\\","\\"))/"steamapps"/"common"))
            except Exception: pass
    for p in [os.path.expandvars(r"%ProgramFiles%\Epic Games"), r"C:\Epic Games", os.path.expandvars(r"%ProgramFiles(x86)%\GOG Galaxy\Games")]:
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
BLOCK = [r"\bformat\b", r"\bdiskpart\b", r"\bbcdedit\b", r"\bbootrec\b", r"\breg\s+(add|delete|import|restore)\s+hk(lm|cr|u\\)", r"\btakeown\b", r"\bicacls\b", r"\bsc\s+(stop|delete|config)\b", r"\bnet\s+(user|localgroup|stop|start)\b", r"\bshutdown\s+/[srf]", r"\btaskkill\s+/f\s+/im\s+(explorer|lsass|csrss|wininit|services|svchost)", r"powershell\s+.*-enc", r"\bcmd\s+/c\s+del\s+/[fsq]", r"\brd\s+/s\s+/q\s+c:\\windows", r"\bdel\s+/f\s+/s\s+/q\s+c:\\windows", r"\brm\s+-rf\s+/(\s|$)", r"base64\s+-d\s*\|", r"\.\./\.\./\.\."]
def guard_shell(cmd):
    if not cmd or not cmd.strip(): raise GuardError("empty_command", "empty command")
    first = cmd.strip().split()[0].lower().strip('"').strip("'")
    if first not in ALLOW and os.path.basename(first) not in ALLOW: raise GuardError("command_not_allowed", f"'{first}' not allowlisted.")
    for pat in BLOCK:
        if re.search(pat, cmd, re.IGNORECASE): raise GuardError("command_blocked", f"blocked pattern: {pat}")
    for tok in re.split(r"\s+", cmd):
        t = tok.strip('"').strip("'")
        if ("\\" in t or "/" in t or ":" in t) and len(t) > 1 and is_system_path(t):
            raise GuardError("system_protected", f"touches system path: {t}")
    return True
