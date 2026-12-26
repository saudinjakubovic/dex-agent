# Dex Agent v0.9.9

> **Dex Agent doesn't think. It does.**

Dex Agent is the open-source **body** for the AI you already use. It plugs into **DeepSeek, ChatGPT, Claude, Gemini, Grok, Perplexity, and Microsoft Copilot** and gives them **hands** on your Windows 10/11 machine.

You talk. It does. You watch.

---

## Install (Windows 10/11)

Requirements: Python 3.11+, Git, Chrome/Edge/Brave.

Option A — one-command installer (recommended):

    powershell -ExecutionPolicy Bypass -File .\install.ps1

It creates:
- Desktop shortcut **Dex Agent** (starts `dexagent.bat`, token auto-copies to clipboard)
- Desktop + Start Menu browser launchers for all 7 AI hosts with `--load-extension="<repo>\extension"` — **the deck loads automatically**, no `chrome://extensions` needed.

Option B — manual:

    git clone https://github.com/saudinjakubovic/dex-agent.git
    cd dex-agent
    pip install -r daemon\requirements.txt
    dexagent.bat

Load `extension/` unpacked in `chrome://extensions`, open any supported AI host, paste the token from CMD (auto-copied to clipboard), click **Start**.

---

## Quickstart

1. Double-click **Dex Agent** (or run `dexagent.bat`) → CMD opens, giant token banner, token copied to clipboard.
2. Double-click **DeepSeek (Dex Agent)** (or ChatGPT/Claude/Gemini/Grok/Perplexity/Copilot launcher) → browser opens with deck bottom-right.
3. Paste token with **Ctrl+V** → click **Start**.
4. Type your task in the chat. The AI emits a ````dex```` JSON block → daemon executes → `[DEX RESULT]` auto-sends back.

Example tasks:
- `open Steam and search Outlast`
- `what's eating my RAM?`
- `scan junk and tell me how much space I can free`
- `find RZL trainer for GTA San Andreas, check URL safety, download to quarantine and scan with Defender`
- `fix GTA San Andreas crash` (real run: found conflicting ASI plugin, disabled, relaunched, verified `WorkingSet64`, `MainWindowHandle`, `Responding=true`)
- `install Granny on Steam` (CEF dialog, no OCR/UIA controls → `find_button_by_color` found the blue Install button blob → `click_safe` refused Cancel and clicked Install → download started)

---

## 2,000+ built-in commands (category-indexed)

`list_commands {}` returns total count, category index, and top 40 core tools.
`list_commands {"category":"apps"}` or `list_commands {"query":"gpu"}` drills down.

Categories:
- **core** — ping, list_commands, reload_plugins, list_plugins, dex_version, export_actions_json
- **fs / files** — read/write/delete/exists/hash/size by extension (110+ extensions), zip, find, recent
- **clean** — scan_junk, clean_junk, broken shortcuts, disk_report, large files, recycle bin
- **apps** — open/kill/focus/restart for 90+ apps, launch games/Steam, find_app, list_apps, uninstall
- **settings** — 100+ `ms-settings:` pages (display, network, update, privacy, gaming, backup, ...)
- **ps** — auto-wrapped PowerShell `Get-*` / `Test-*` / `Resolve-*` / `Measure-*`
- **services** — status/start/stop/restart for 120+ Windows services
- **registry** — HKCU-safe read/write/delete for 20+ keys (HKLM/HKCR hard-blocked)
- **tasks** — run/disable 40 scheduled tasks
- **power** — shutdown, restart, sleep, hibernate, lock, logoff
- **net / web** — wifi, firewall, proxy, netstat, arp, dns, traceroute, speedtest, web_search, check_url_safety, Defender-scanned download_file
- **sys** — system_info, processes, battery, network, clipboard, screenshot, startup, disks, uptime, updates, event logs
- **vision** — capture_screen_vision, ocr_crop, find_text_on_screen, find_button_by_color, hover_scan_grid, hover_and_read, uia_find_controls, uia_click, click_text, click_safe, verify_click, wait_for_text
- **ui** — mouse_move, mouse_click, type_text, send_keys, focus_window, list_windows, speak
- **dev** — git/npm/pip/docker/vercel/vscode, run py/node scripts
- **helpers** — base64, url, uuid, password, hash (sha1/256/512/md5), json, csv, math, date
- **plugins** — anything dropped in `/plugins/*.py` hot-loads within 2s

---

## Safety — hardblock + YES/ALWAYS/NO

Hard-blocked forever (never asks, never runs):
- `C:\Windows\*`, `C:\ProgramData\*`, `C:\Boot`, `C:\Recovery`, `C:\System Volume Information`
- Registry `HKLM`, `HKCR`, `HKU\.DEFAULT`
- Shell: `format`, `diskpart`, `bcdedit`, `takeown`, `icacls`, `reg delete HKLM`, `shutdown /s`, `taskkill /f /im explorer`

Read/launch only:
- `C:\Program Files\*`, `C:\Program Files (x86)\*`
- Games: Steam/Epic/GOG libraries + user whitelists (`dexagent.ini` → `[protected_paths]`)

Destructive tools pop the deck card:
- **✔ YES** — allow this one run
- **✔ ALWAYS** — allow this tool for the rest of this chat
- **✘ NO** — deny, tells AI user denied

Vision click safety (`click_safe`): refuses to click if OCR around cursor contains `cancel / purchase / buy / delete / uninstall / remove / close` unless `expect_text` matches.

Every action printed live in CMD + logged in SQLite (`~/.dex/actions.db`).

---

## Plugins

Drop a `.py` file in `/plugins/`:

    from registry import tool

    @tool("hello_plugin", "Say hello", {"name": "string"}, category="plugin")
    def hello_plugin(name="world"):
        return {"ok": True, "message": f"Hello, {name}!"}

Daemon hot-loads within 2 seconds or click 🔄 in the deck. See `docs/plugins.md`.

---

## Docs

- `docs/commands.md` — full command reference by category
- `docs/plugins.md` — write your own tool
- `docs/security.md` — guard model, approval flow, `click_safe`, UIA
- `docs/vision.md` — OCR, color-blob button finder, hover grid, safe click
- `ROADMAP.md` — v1.0.0 + future plans
- `CHANGELOG.md` — every version

---

## License

MIT. Read the guard. Audit the log. Own your machine.

> **Dex Agent doesn't think. It does.**
