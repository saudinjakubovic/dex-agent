# Dex Agent — Command Reference (v0.9.9)

Run `list_commands {}` in chat to get the live count + category index.
Run `list_commands {"category":"<name>"}` to see all tools in a category.
Run `list_commands {"query":"<word>"}` to fuzzy-search across all commands.

## Categories

- core (~10)
- fs / files (~700+ — 110+ extensions × read/write/delete/exists/hash/size)
- clean (~10)
- apps (~360 — 90+ apps × open/kill/focus/restart)
- settings (~100 ms-settings: pages)
- ps (~80 PowerShell Get/Test/Resolve/Measure wrappers)
- services (~480 — 120+ services × status/start/stop/restart)
- registry (~60 HKCU safe read/write/delete)
- tasks (~80 scheduled tasks × run/disable)
- power (6)
- net / web (~40)
- sys (~120)
- vision (~20)
- ui (~15)
- dev (~25)
- helpers (~15)
- plugins (hot-loaded)

## Core examples

- `ping {}` → `{"pong": true}`
- `list_commands {}` → total + categories + top 40 core tools
- `list_commands {"category":"apps"}` → app tools
- `list_commands {"query":"gpu"}` → search all names/descriptions
- `reload_plugins {}` → hot-reload `/plugins/*.py`
- `dex_version {}` → version + tools count + plugins count
- `agent_health {}` → DB actions count, tools, plugins
- `export_actions_json {"limit":200}` → last N SQLite action rows

## Safety highlights

- All file tools call `guard_path` — system hardblocked, Program Files/games write-blocked.
- All shell commands call `guard_shell` — system paths + dangerous verbs hardblocked; off-allowlist triggers YES/ALWAYS/NO.
- Destructive tools pop the deck card automatically.

See `docs/security.md` and `docs/vision.md` for details.
