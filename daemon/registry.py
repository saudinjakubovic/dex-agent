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
