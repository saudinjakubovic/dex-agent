"""Dex Agent v0.8.8 - plugin loader with error isolation."""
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
_errors = {}


def load_plugins(verbose=True):
    loaded_names, errors = [], []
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
            _errors.pop(py.name, None)
        except Exception as e:
            err = {"file": py.name, "error": str(e), "trace": traceback.format_exc()[-500:]}
            errors.append(err)
            _errors[py.name] = err
    if verbose and (loaded_names or errors):
        print(f"\033[96m[PLUGIN]\033[0m loaded: {loaded_names} errors: {len(errors)}", flush=True)
        for er in errors:
            print(f"\033[91m[PLUGIN ERROR]\033[0m {er['file']}: {er['error']}", flush=True)
    return {"loaded": loaded_names, "errors": errors}


def list_loaded():
    return {"loaded": sorted(_loaded.keys()), "errors": list(_errors.values())}


def start_watcher(interval=2.0):
    import threading

    def _loop():
        while True:
            time.sleep(interval)
            try:
                for py in PLUGINS_DIR.glob("*.py"):
                    if py.name.startswith("_"):
                        continue
                    if _loaded.get(py.name) != py.stat().st_mtime:
                        load_plugins()
                        break
            except Exception:
                pass

    threading.Thread(target=_loop, daemon=True).start()
