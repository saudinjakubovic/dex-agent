# Dex Agent

> Dex Agent doesn't think. It does.

Dex Agent is the open-source body for the AI you already use. It plugs into DeepSeek, ChatGPT, Claude, and Gemini - and gives them hands on your Windows 10/11 machine.

You talk. It does. You watch.

- "Open GTA San Andreas" -> launches the game through Steam
- "Clean up my PC, keep my games" -> scans junk, frees space, never touches Steam/Epic/GOG/whitelists
- "Make me a site and deploy to Vercel" -> writes code, saves in VS Code, runs, deploys

## Install (Windows 10/11)

Requirements: Python 3.11+, Git, Chrome/Edge

    git clone https://github.com/saudinjakubovic/dex-agent.git
    cd dex-agent
    pip install -r daemon/requirements.txt
    dexagent.bat

Then chrome://extensions -> Developer mode -> Load unpacked -> extension/ -> open DeepSeek -> Pair -> Start Agent.

## Safety

System files hardblocked. Program Files read/launch only. Games protected. Shell guarded. Everything logged.

## License

MIT.
