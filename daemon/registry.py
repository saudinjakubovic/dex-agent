import importlib, pkgutil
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
