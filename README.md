# Dex Agent v1.0.0 — Release

> **Dex Agent doesn't think. It does.**

Dex Agent is the open-source **body** for the AI you already use. It plugs into **DeepSeek, ChatGPT, Claude, Gemini, Grok, Perplexity, and Microsoft Copilot** and gives them **hands** on your Windows 10/11 machine.

You talk. It does. You watch.

---

## Install (Windows 10/11)

Requirements: Python 3.11+, Git, Chrome/Edge/Brave.

**One-command installer (recommended):**

    powershell -ExecutionPolicy Bypass -File .\install.ps1

It creates:
- Desktop shortcut **Dex Agent** → starts `dexagent.bat` (token auto-copies to clipboard)
- Desktop + Start Menu browser launchers for all 7 AI hosts with `--load-extension="<repo>\extension"` — the deck loads automatically

**Manual:**

    git clone https://github.com/saudinjakubovic/dex-agent.git
    cd dex-agent
    pip install -r daemon\requirements.txt
    dexagent.bat

Load `extension/` unpacked in `chrome://extensions`, open an AI host, paste token (Ctrl+V), click **Start**.

---

## Quickstart

1. Double-click **Dex Agent** → CMD opens with big token banner + token auto-copied to clipboard.
2. Double-click **DeepSeek (Dex Agent)** (or ChatGPT/Claude/Gemini/Grok/Perplexity/Copilot launcher).
3. Paste token in the bottom-right deck (Ctrl+V) → click **Start**.
4. Talk to the AI normally. It emits a ````dex```` JSON block → daemon executes → `[DEX RESULT]` auto-sends back.

---

## Useful quick actions in deck (v1.0.0)

- **🩺 System Check** — OS, CPU, RAM, disks, battery, uptime, top 5 RAM processes
- **🧹 Scan Junk** — safe Windows junk scan with sizes
- **👁 What's On Screen** — screenshot + OCR sample + cursor + active window
- **🔎 Find App** — smart word/alias locator (Start Menu, Steam, Registry, drives)
- **⬇ Safe Download** — `check_url_safety` + quarantine + Defender scan
- **🪟 Windows** — list visible windows

Plus tabs `Feed | Tools | Stats | Docs`, Emergency ⛔ STOP, Auto-loop ON/OFF, Dry-run-all ON/OFF, YES / ALWAYS (this chat) / NO approval card.

---

## 2,000+ built-in commands (category-indexed)

`list_commands {}` → total count, categories, top 30 core tools.
`list_commands {"category":"apps"}` / `list_commands {"query":"gpu"}` → drill down.

Categories: `core`, `fs/files`, `clean`, `apps`, `settings`, `ps`, `services`, `registry`, `tasks`, `power`, `net/web`, `sys`, `vision`, `ui`, `dev`, `helpers`, `plugins`.

---

## Safety

- **Hardblocked forever**: `C:\Windows`, `C:\ProgramData`, `C:\Boot`, `C:\Recovery`, `HKLM`, `HKCR`, `format`, `diskpart`, `reg delete HKLM`, `shutdown /s`...
- **Program Files & games**: read/launch only.
- **Destructive tools**: YES / ALWAYS (this chat) / NO card in deck.
- **`click_safe`**: refuses Cancel / Purchase / Delete / Uninstall near cursor unless `expect_text` matches.
- **Log**: live in CMD + SQLite `~/.dex/actions.db` (`export_actions_json`).

---

## Plugins

Drop any `.py` with `@tool` into `/plugins/` → hot-loads within 2s or 🔄 in deck. See `docs/plugins.md`.

---

## Docs

`docs/commands.md` · `docs/plugins.md` · `docs/security.md` · `docs/vision.md` · `ROADMAP.md` · `CHANGELOG.md`

---

## License

MIT. Read the guard. Audit the log. Own your machine.

> **Dex Agent doesn't think. It does.**
