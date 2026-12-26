# Changelog

## 1.0.0 — first stable release
- Clean v1.0.0 Command Deck UI: tabs (Feed/Tools/Stats/Docs), Emergency ⛔ STOP, Auto-loop ON/OFF, Dry-run-all ON/OFF, YES/ALWAYS/NO approval card, inline vision previews.
- 6 useful quick actions: 🩺 System Check, 🧹 Scan Junk, 👁 What's On Screen, 🔎 Find App, ⬇ Safe Download, 🪟 Windows.
- New high-level tools: quick_system_check, quick_scan_clean, whats_on_screen, safe_download_url, smart_find_app, agent_report.
- 2,000+ category-indexed commands, 7 AI hosts, popup v3, token auto-copy on daemon start, install.ps1 (Desktop + Start Menu shortcuts + 7 browser launchers with preloaded extension), uninstall.ps1.
- Safety model locked: hardblock + YES/ALWAYS/NO + click_safe + UIA.

## 0.9.9
- Docs pack: README rewrite, docs/commands.md, docs/plugins.md, docs/security.md, docs/vision.md, ROADMAP.md, CHANGELOG.md
- Version bump everywhere to 0.9.9

## 0.9.2
- install.ps1: Python/Git checks, pip install, `~/.dex`, Desktop + Start Menu shortcuts, 7 browser launchers with `--load-extension`
- uninstall.ps1 (-Purge, -DeleteRepo)
- Mega engine expanded: ~2,000+ real commands across files/apps/settings/ps/services/registry/tasks/dev/helpers
- Registry exposes `_REGISTRY` for mega generator

## 0.9.1
- 7 AI hosts: DeepSeek, ChatGPT, Claude, Gemini, Grok, Perplexity, Copilot
- Popup opens all 7

## 0.9.0
- Deck tabs (Feed/Tools/Stats), Emergency STOP, dry-run-all toggle, approval sound, popup v2

## 0.8.9
- Token auto-copied to clipboard on daemon start
- wait_for_file, wait_for_process, wait_for_download, agent_health, clipboard_history, open_chat_url, speak, screen_record_start/stop

## 0.8.8
- Giant token banner in CMD, ThreadPoolExecutor async pool, DB auto-migration + export_actions_json, plugin error isolation, list_plugins/dex_version

## 0.8.7
- General vision engine: find_button_by_color (connected components), hover_scan_grid, ocr_crop, hover_and_read, uia_find_controls/uia_click, click_safe
- Stripped base64 from chat results (fixes "Content is too long"), truncate >5500 chars, no call cap, multi-block queue, debounced non-freezing observer

## 0.7.x
- web_search (DDG API/Lite/Bing), check_url_safety, Defender-scanned download_file, 60+ commands, category-indexed list_commands, write_file chunking, big-script support, bad_json feedback, 12s watchdog, stdin-safe shell

## 0.6.x
- Plugin hot-loader, clean_junk, kill_process_tree, faster auto-loop, auto-deps bat, ALWAYS approval in chat

## 0.5.0
- Arg sanitizer, real junk scanner, broken shortcut finder, grouped processes

## 0.4.0
- Auto-loop, auto list_commands handshake, multi-host (DeepSeek, ChatGPT, Claude, Gemini), smart find_app/launch_app

## 0.3.x
- YES/NO approval card, hardblock system paths, smart app/steam locator, stable DB migration

## 0.2.x
- Floating Command Deck, 35 tools, list_commands handshake, DeepSeek+ChatGPT+Claude+Gemini

## 0.1.0
- Daemon skeleton, guard, core tools, DeepSeek extension
