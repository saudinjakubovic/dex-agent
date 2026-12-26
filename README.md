Dex Agent
Dex Agent doesn't think. It does.

Dex Agent is the open-source body for the AI you already use. It plugs into DeepSeek, ChatGPT, Claude, and Gemini — and gives them hands on your Windows 10/11 machine.

You talk. It does. You watch.

"Open GTA San Andreas" → launches the game through Steam

"Clean up my PC, keep my games" → scans junk, frees space, never touches Steam/Epic/GOG/whitelists

"Make me a site and deploy to Vercel" → writes code, saves in VS Code, runs, deploys

"Find every TODO in my project" → does it

No copy-paste. No terminal dance. No cloud agent eating your files. Just you, your AI, and a live CMD window showing every move.

Why Dex Agent exists
Every AI today is a chat box. You talk, it talks back — you do the work.

The next wave is agents that actually do the work. But every serious one is cloud-locked, expensive, and creepy — your screen, your files, your machine, sent to someone else's server.

Dex Agent is the opposite:

We don't build AI. We build the agent — hands, bridge, guard.

The brain is the AI you already love. DeepSeek, ChatGPT, Claude, Gemini — your choice, your subscription, your model.

The hands are local. Your machine, your files, your rules.

The guard is in the code. Not in a prompt. Not in a policy. In the daemon, before any tool runs.

Dex Agent doesn't think. It does.

How it works
text
┌──────────────────────────────────────┐
│  BROWSER (DeepSeek / ChatGPT / ...)  │
│  ┌────────────────────────────────┐  │
│  │  Dex Agent extension           │  │
│  │  - sidebar panel               │  │
│  │  - Agent Mode toggle           │  │
│  │  - parses tool calls           │  │
│  │  - shows results inline        │  │
│  └────────────────────────────────┘  │
└──────────────────────────────────────┘
              │  WebSocket (localhost)
              ▼
┌──────────────────────────────────────┐
│  LOCAL DAEMON (the hands)            │
│  - visible CMD window (live log)     │
│  - tool registry                     │
│  - guard (system hardblock)          │
│  - exclusions (games, whitelists)    │
│  - SQLite action log + undo          │
└──────────────────────────────────────┘
Open DeepSeek. Sidebar shows Dex Agent — Offline. Run dexagent.bat.

CMD opens — live log. Sidebar flips to ● Online.

Toggle Agent Mode, type your task.

AI plans → emits tool call → daemon executes → result back in chat.

You see it in both chat and CMD.

Close the CMD and the agent dies. No ghost processes. You see everything.

Safety — the trust anchor
Dex Agent can do almost anything on your PC — open apps, launch games, run commands, clean junk, deploy code.

Except touch system files. That wall never moves.

The guard is in the daemon, before any tool runs. The AI cannot talk past it. The user cannot approve past it. The command never executes.

Layer 1 — System hardblock (never, for any action)
text
C:\Windows\*
C:\ProgramData\*
C:\Boot, C:\Recovery, C:\System Volume Information
C:\pagefile.sys, hiberfil.sys, swapfile.sys, bootmgr
Registry: HKLM, HKCR, HKU\.DEFAULT
Blocked for read, write, delete, launch — everything. No override flag. No admin bypass. Just no.

Layer 2 — Program Files (read + launch yes, write/delete no)
text
C:\Program Files\*
C:\Program Files (x86)\*
Installed apps live here. Dex Agent can find Steam, find the game, launch it — but never write, delete, or uninstall by hand.

Layer 3 — Game protection (soft exclusion, user-configurable)
text
Steam libraries   (auto-detected from libraryfolders.vdf)
Epic Games        (auto-detected)
GOG Galaxy        (auto-detected)
Your whitelisted folders  (dexagent.ini → [protected_paths])
Games are launchable, readable, never deletable or modifiable.

Shell guard — the backdoor is closed too
Even del C:\Windows\System32\foo.dll sent to run_shell is killed before spawn — allowlist + pattern blocklist + path resolver.

The AI gets back:

json
{"ok": false, "error": "system_protected", "message": "C:\\Windows is hard-blocked. Nothing was executed."}
The command never runs.

Everything is logged
Every call, result, block — printed live in CMD and written to SQLite (~/.dex/actions.db).

Install (Windows 10/11)
Requirements: Python 3.11+, Git, Chrome/Edge

bat
git clone https://github.com/saudinjakubovic/dex-agent.git
cd dex-agent
pip install -r daemon\requirements.txt
dexagent.bat
Then chrome://extensions → Developer mode → Load unpacked → extension/ → open DeepSeek → Pair → Start Agent.

Tools
Files & disk: read_file · write_file · list_dir · stat_path · scan_junk · disk_report · list_large_files · delete_folder

Apps & games: list_apps · launch_app · launch_steam_game · close_app · open_url · open_folder

System & media: run_shell (guarded) · clipboard_get · clipboard_set · media_control · screenshot · notify · list_processes · list_startup

Dev & deploy: git_op · deploy_vercel · open_in_vscode

Plugins — the moat
python
# daemon/tools/hello.py
TOOL = {
    "name": "hello",
    "description": "Say hello to someone",
    "params": {"name": "string"},
}
def run(name: str):
    return {"message": f"hello, {name}"}
Drop it in daemon/tools/, restart, the agent can use it. See docs/plugins.md.

Platform
Windows 10 / 11 — hardblock tuned to real Windows paths, env vars, registry, commands. macOS/Linux planned.

Roadmap
☑ v0.1 — daemon skeleton, guard, core tools, DeepSeek extension
□ v0.2 — ChatGPT + Claude adapters, plugin loader, undo
□ v0.3 — watch-folder automation, memory, power mode
□ v0.4 — macOS / Linux guard
□ v1.0 — plugin marketplace, one-click installer
Contributing
Easiest way in: write a tool. Ten lines, one manifest, one PR.

docs/plugins.md — write a Dex tool

protocol/CONTRACT.md — AI ↔ daemon protocol

docs/security.md — threat model, guard design

License
MIT. Read the guard. Audit the log. Own your machine.

Dex Agent doesn't think. It does.



