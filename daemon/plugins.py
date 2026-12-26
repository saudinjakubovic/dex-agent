"""Dex Agent v0.6.0 - live plugin loader. Drop .py in /plugins and it loads."""
import importlib.util
import sys
import time
import traceback
from pathlib import Path
import registry

ROOT = Path(__file__).resolve().parent.parent
PLUGINS_DIR = ROOT / "plugins"
PLUGINS_DIR.mkdir(parents=True, exist_ok=True)

_loaded = {}


def load_plugins(verbose=True):
    loaded_names = []
    errors = []
    for py in sorted(PLUGINS_DIR.glob("*.py")):
        if py.name.startswith("_"):
            continue
        mtime = py.stat().st_mtime
        if py.name in _loaded and _loaded[py.name] == mtime:
            continue
        mod_name = f"dex_plugin_{py.stem}"
        try:
            spec = importlib.util.spec_from_file_location(mod_name, py)
            mod = importlib.util.module_from_spec(spec)
            sys.modules[mod_name] = mod
            spec.loader.exec_module(mod)
            _loaded[py.name] = mtime
            loaded_names.append(py.stem)
        except Exception as e:
            errors.append({"file": py.name, "error": str(e), "trace": traceback.format_exc()[-500:]})
    if verbose and (loaded_names or errors):
        print(f"\033[96m[PLUGIN]\033[0m loaded: {loaded_names} errors: {len(errors)}", flush=True)
    return {"loaded": loaded_names, "errors": errors}


def start_watcher(interval=2.0):
    import threading

    def _loop():
        while True:
            time.sleep(interval)
            try:
                for py in PLUGINS_DIR.glob("*.py"):
                    if py.name.startswith("_"):
                        continue
                    mtime = py.stat().st_mtime
                    if _loaded.get(py.name) != mtime:
                        load_plugins()
                        break
            except Exception:
                pass

    t = threading.Thread(target=_loop, daemon=True)
    t.start()
