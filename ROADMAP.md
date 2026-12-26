# Dex Agent Roadmap

## v0.9.9 — current (pre-1.0 docs + polish)
- Docs pack: README, commands, plugins, security, vision
- 2,000+ commands across categories (files, apps, settings, ps, services, registry, tasks, power, dev, helpers)
- 7 AI hosts, deck tabs, Emergency STOP, dry-run-all, approval sound, popup v2
- `install.ps1` + `uninstall.ps1`, desktop + Start Menu shortcuts, 7 browser launchers with preloaded extension

## v1.0.0 — first stable release
- Tag `v1.0.0`, GitHub Release zip + SHA256
- Installer verified clean on fresh Windows 10/11
- Extension zip for Chrome Web Store / Edge Add-ons submission (icons, description, screenshots)
- Final README + docs + LICENSE

## v1.x — future
- MCP bridge (expose Dex tools to any MCP client, and consume MCP servers)
- Local LLM mode via Ollama (100% offline agent)
- macOS and Linux guards (path lists for /System, /usr, /etc, /bin, /lib, /boot)
- Plugin marketplace (`plugins/community/`)
- Better vision: template matching, OCR on rotated/scaled UIs
- Multi-agent parallel execution per tab
