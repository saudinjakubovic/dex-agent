# Dex Agent v0.8.0 — Mega Command Engine

> **Dex Agent doesn't think. It does.**

Dex Agent is the open-source body for the AI you already use. It plugs into DeepSeek, ChatGPT, Claude, and Gemini and gives them hands on your Windows 10/11 machine.

You talk. It does. You watch.

## What is new in v0.8.0

- 3,000+ commands dynamically generated across categories (files, apps, settings, PowerShell Get/Test, services, registry, tasks, power, network, helpers, media, dev)
- Category-indexed list_commands:
  - list_commands {} -> category counts + top 40 core tools
  - list_commands {"category":"apps"} -> every app tool
  - list_commands {"query":"gpu"} -> fuzzy search across all commands
- Full PC control surface: open/kill apps, every Windows Settings page, registry HKCU read/write, service start/stop, scheduled tasks, Wi-Fi/firewall/proxy, power actions, files by extension, PowerShell Get/Test, git/npm/pip/docker, crypto/text/math helpers.
- Guard intact: C:\Windows, System32, ProgramData, HKLM/HKCR, format, diskpart, reg delete HKLM are hardblocked. Destructive tools pop YES / ALWAYS / NO.
- Auto-loop, multi-block queue, big-script chunking, debounced non-freezing observer, 12s watchdog, ALWAYS approval in chat.

## Categories

- core: ping, list_commands, reload_plugins
- fs/files: read/write/delete/hash by extension, zip, find, recent
- clean: scan_junk, clean_junk, broken shortcuts, recycle bin
- apps: open/kill 75+ apps, launch games, Steam, list apps
- settings: every ms-settings page (display, network, update, privacy, ...)
- ps: auto-wrapped PowerShell Get-* / Test-* cmdlets
- services: status/start/stop for common Windows services
- registry: HKCU-safe read/write (system hives hard-blocked)
- tasks: list/run/disable scheduled tasks
- power: shutdown, restart, sleep, hibernate, lock, logoff
- net: wifi, firewall, proxy, netstat, arp, dns, traceroute, speedtest
- sys: hardware, monitors, drives, uptime, updates, event logs
- helpers: base64, url, uuid, password, hash, json, csv, math, date
- dev: git, npm, pip, docker, run py/node, vscode, vercel
- web: web_search, check_url_safety, Defender-scanned download_file
- ui: mouse, keys, type_text, wallpaper, screen resolution

## How it works

1. Open DeepSeek / ChatGPT / Claude / Gemini.
2. Run dexagent.bat -> CMD opens with live log, fresh token every start.
3. Paste token into the floating DEX AGENT v0.8.0 deck -> hit Start.
4. Extension auto-calls list_commands {} -> AI sees the category index + top core tools -> replies Connected to Dex Agent.
5. You talk: open steam then search outlast, what's eating my RAM, fix GTA San Andreas crash, find RZL trainer and scan it.

## Safety

- System paths & dangerous verbs: hardblocked forever (no prompt, no override).
- Program Files & games: read/launch only.
- Everything else destructive: YES / ALWAYS (this chat) / NO card in the deck.
- Every call logged live in CMD + SQLite (~/.dex/actions.db).

## Install

    git clone https://github.com/saudinjakubovic/dex-agent.git
    cd dex-agent
    pip install -r daemon\requirements.txt
    dexagent.bat

Load extension/ unpacked in chrome://extensions, open your AI chat, paste token, hit Start.

## Plugins

Drop any .py with @tool into /plugins/ - hot-loaded live by the watcher, reload_plugins tool or reload button in the deck.

## License

MIT. Read the guard. Audit the log. Own your machine.

> **Dex Agent doesn't think. It does.**
