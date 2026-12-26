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
