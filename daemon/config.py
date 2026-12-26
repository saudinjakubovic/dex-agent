import configparser, os, secrets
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
