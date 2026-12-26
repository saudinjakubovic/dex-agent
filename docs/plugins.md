# Writing a Dex Agent plugin

Every plugin is a `.py` file in `/plugins/`. The daemon watches the folder and hot-loads changes within ~2 seconds.

## Minimal example

    from registry import tool

    @tool(
        "hello_plugin",
        "Say hello to someone",
        {"name": "string"},
        category="plugin",
    )
    def hello_plugin(name="world"):
        return {"ok": True, "message": f"Hello, {name}!"}

Save as `plugins/hello_plugin.py`, then either wait 2 seconds or press 🔄 in the deck (calls `reload_plugins`). The AI can now call `hello_plugin {"name":"Saudin"}`.

## Rules

- Use `guard_path` before touching files, `guard_shell` before running commands.
- Mark destructive tools with `destructive=True` — they will pop YES/ALWAYS/NO in the deck.
- Return JSON-serializable dicts. Avoid huge strings (>5,500 chars) — results are truncated before sending back to chat.
- Keep `params` as `{ "name": "type" }` — used by `list_commands` and the AI prompt.
- Don't bypass hardblocks or add telemetry.

## Debugging

If a plugin errors on load, the daemon logs:

    [PLUGIN ERROR] your_file.py: <error>

Call `list_plugins {}` to see loaded plugins and errors.
