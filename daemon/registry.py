"""Dex Agent v0.9.2 - tool registry with public dict for mega generator."""
import importlib
import pkgutil
from pathlib import Path

_REGISTRY = {}
TOOLS = _REGISTRY


def tool(name, description="", params=None, destructive=False, category="core"):
    def deco(fn):
        _REGISTRY[name] = {
            "name": name,
            "description": description,
            "params": params or {},
            "destructive": destructive,
            "category": category,
            "fn": fn,
        }
        return fn
    return deco


def get(name):
    return _REGISTRY.get(name)


def all_tools():
    return dict(_REGISTRY)


def list_names():
    return sorted(_REGISTRY.keys())


def load_all():
    here = Path(__file__).parent / "tools"
    for mod in pkgutil.iter_modules([str(here)]):
        importlib.import_module(f"tools.{mod.name}")
    return list_names()