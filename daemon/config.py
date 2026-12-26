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
    cp = configparser.ConfigParser(interpolation=None)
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
    def db_path(self):
        raw = self._cp["daemon"]["db_path"]
        return str(Path(os.path.expandvars(raw)))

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