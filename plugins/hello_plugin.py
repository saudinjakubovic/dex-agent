"""Example Dex Agent plugin. Drop .py files like this in /plugins."""
from registry import tool

@tool("hello_plugin", "Say hello from a plugin", {"name": "string"}, category="plugin")
def hello_plugin(name="world"):
    return {"ok": True, "message": f"Hello, {name}! Loaded live from /plugins."}
