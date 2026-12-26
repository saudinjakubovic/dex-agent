"""Dex Agent v0.6.2 - guard. System hardblocks + YES/NO approval (no loops)."""
import os
import re
from pathlib import Path
from config import CONFIG


class GuardError(Exception):
    def __init__(self, code, message):
        super().__init__(message)
        self.code = code
        self.message = message


class NeedsApproval(Exception):
    def __init__(self, message, cmd):
        super().__init__(message)
        self.message = message
        self.cmd = cmd


APPROVED_ONCE = False


def set_approved(val: bool):
    global APPROVED_ONCE
    APPROVED_ONCE = val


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
        r = str(Path(_expand(p)).resolve())
    except Exception:
        r = _expand(p)
    return os.path.normcase(os.path.normpath(r))


def _under(n, root):
    rn = os.path.normcase(os.path.normpath(_expand(root)))
    return n == rn or n.startswith(rn + os.sep)


def is_system_path(path):
    if not path:
        return False
    n = _norm(path)
    if any(_under(n, e) for e in HARD_BLOCKED_ENV):
        return True
    if any(n == os.path.normcase(os.path.normpath(_expand(f))) for f in HARD_BLOCKED_FILES):
        return True
    low = n.lower()
    return any(os.sep + x in low for x in ("system32", "syswow64", "winsxs"))


def is_program_files(path):
    if not path:
        return False
    n = _norm(path)
    return any(_under(n, pf) for pf in PROGRAM_FILES_ENV)


def _auto_detect_game_paths():
    paths = []
    for root in [
        os.path.expandvars(r"%ProgramFiles(x86)%\Steam"),
        os.path.expandvars(r"%ProgramFiles%\Steam"),
        r"C:\Steam",
        r"D:\Steam",
        r"E:\Steam",
    ]:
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
    for p in [
        os.path.expandvars(r"%ProgramFiles%\Epic Games"),
        r"C:\Epic Games",
        os.path.expandvars(r"%ProgramFiles(x86)%\GOG Galaxy\Games"),
    ]:
        if Path(p).exists():
            paths.append(p)
    paths.extend(CONFIG.protected_paths())
    return [str(Path(p)) for p in paths if p]


GAME_PATHS = _auto_detect_game_paths()


def is_protected_game_path(path):
    if not path or not CONFIG.protect_games:
        return False
    n = _norm(path)
    return any(_under(n, gp) for gp in GAME_PATHS)


WRITE_ACTIONS = {"write", "delete", "uninstall", "modify"}


def guard_path(path, action):
    if not path:
        raise GuardError("bad_path", "empty path")
    if is_system_path(path):
        raise GuardError("system_protected", f"{path} is a system path - hard-blocked.")
    if is_program_files(path) and action in WRITE_ACTIONS:
        raise GuardError("program_files_protected", f"{path} under Program Files - {action} blocked.")
    if is_protected_game_path(path) and action in WRITE_ACTIONS:
        raise GuardError("game_protected", f"{path} is a protected game path - {action} blocked.")
    return True


SHELL_ALLOWLIST = {
    "python", "python3", "py", "pip", "pip3",
    "node", "npm", "npx", "yarn", "pnpm",
    "git", "code", "vercel", "gh",
    "ls", "dir", "cat", "type", "echo", "mkdir", "md", "touch",
    "cp", "copy", "xcopy", "robocopy", "curl", "wget", "ping",
    "tree", "find", "findstr", "grep", "rg", "where", "which",
    "python.exe", "node.exe", "git.exe", "code.cmd", "vercel.cmd",
    "powershell", "powershell.exe", "start", "start-process",
}

HARD_BLOCKED_SHELL = [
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

    # 1. System path in command -> ALWAYS hard block, never prompt
    for tok in re.split(r"\s+", cmd):
        t = tok.strip('"').strip("'")
        if _looks_like_path(t) and is_system_path(t):
            raise GuardError("system_protected", f"command touches system path: {t}")

    # 2. Hard-blocked dangerous verbs -> ALWAYS hard block, never prompt
    for pat in HARD_BLOCKED_SHELL:
        if re.search(pat, cmd, re.IGNORECASE):
            raise GuardError("command_blocked", f"blocked pattern: {pat}")

    # 3. Not on allowlist -> ask user YES / NO, unless user already approved this run
    first = cmd.strip().split()[0].lower().strip('"').strip("'")
    base = os.path.basename(first)
    if first not in SHELL_ALLOWLIST and base not in SHELL_ALLOWLIST:
        if APPROVED_ONCE:
            return True
        raise NeedsApproval(f"'{first}' is not on the allowlist - allow this command?", cmd)

    return True