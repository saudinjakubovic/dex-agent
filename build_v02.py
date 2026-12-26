from pathlib import Path

ROOT = Path.cwd()

def wf(path, content):
    p = ROOT / path
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")
    print("wrote", path)

# ================= ROOT =================

wf("README.md", """# Dex Agent v0.2

> **Dex Agent doesn't think. It does.**

Dex Agent is the open-source **body** for the AI you already use. It plugs into **DeepSeek, ChatGPT, Claude, and Gemini** and gives them **hands** on your Windows 10/11 machine.

## What's new in v0.2

- Floating draggable **Command Deck** UI (bottom-right) with live feed, session stats (commands, tokens, blocked), and quick actions
- Support for **4 AI hosts**: DeepSeek, ChatGPT, Claude, Gemini
- **35 tools** (files, shell, apps, games, system info, processes, battery, network, clipboard, screenshot, media, git, vercel, vscode, zip)
- Mandatory **`list_commands`** handshake on Start: AI reads all commands and says "I'm ready to work on your computer"
- Token-cost estimation per tool call + session total
- Hardblock system files, protect games, dry-run destructive tools, max 15 calls per turn

## Install (Windows 10/11)

Requirements: Python 3.11+, Git, Chrome/Edge

```bat
git clone https://github.com/saudinjakubovic/dex-agent.git
cd dex-agent
pip install -r daemon/requirements.txt
dexagent.bat