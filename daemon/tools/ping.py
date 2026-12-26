import registry
from registry import tool

@tool("ping", "Health check", {}, category="core")
def ping():
    return {"pong": True}

@tool("list_commands", "List every available command, params and description", {}, category="core")
def list_commands():
    out = []
    for name in registry.list_names():
        t = registry.get(name)
        out.append({
            "name": name,
            "description": t.get("description", ""),
            "params": t.get("params", {}),
            "destructive": bool(t.get("destructive", False)),
            "category": t.get("category", "core"),
        })
    return {"count": len(out), "commands": out}
