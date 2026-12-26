"""Dex Agent v0.8.0 - meta tools: ping + category-filtered list_commands."""
import registry
from registry import tool


@tool("ping", "Health check", {}, category="core")
def ping():
    return {"pong": True}


@tool("list_commands", "List available commands by category or search query", {"query": "string?", "category": "string?", "limit": "number?"}, category="core")
def list_commands(query=None, category=None, limit=60):
    all_names = registry.list_names()
    limit = int(limit or 60)

    # no filter -> return category index + top 40 used tools, not all 3000
    if not query and not category:
        cats = {}
        for n in all_names:
            t = registry.get(n)
            c = (t or {}).get("category", "core")
            cats[c] = cats.get(c, 0) + 1
        core_tools = []
        for n in all_names:
            t = registry.get(n)
            if (t or {}).get("category", "core") in ("core", "fs", "clean", "apps", "shell"):
                core_tools.append({
                    "name": n,
                    "description": (t or {}).get("description", ""),
                    "params": (t or {}).get("params", {}),
                    "destructive": bool((t or {}).get("destructive", False)),
                    "category": (t or {}).get("category", "core"),
                })
            if len(core_tools) >= 40:
                break
        return {
            "total_commands": len(all_names),
            "categories": cats,
            "core_tools": core_tools,
            "hint": "Call list_commands(category='<name>') or list_commands(query='<word>') to see more.",
        }

    results = []
    for n in all_names:
        t = registry.get(n)
        cat = (t or {}).get("category", "core")
        if category and cat.lower() != category.lower():
            continue
        if query:
            q = query.lower()
            desc = ((t or {}).get("description", "") or "").lower()
            if q not in n.lower() and q not in desc:
                continue
        results.append({
            "name": n,
            "description": (t or {}).get("description", ""),
            "params": (t or {}).get("params", {}),
            "destructive": bool((t or {}).get("destructive", False)),
            "category": cat,
        })
        if len(results) >= limit:
            break
    return {"count": len(results), "filters": {"query": query, "category": category}, "commands": results}
