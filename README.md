# Dex Agent v0.7.0

> **Dex Agent doesn't think. It does.**

Dex Agent is the open-source body for the AI you already use. It plugs into DeepSeek, ChatGPT, Claude, and Gemini and gives them hands on your Windows 10/11 machine.

You talk. It does. You watch.

## Proof it works

### 1. Fixed GTA San Andreas crash in 2 minutes
- GTA SA was crashing on launch (0xc0000005 access violation).
- Told DeepSeek: "check everything and fix it."
- Dex Agent inspected running processes, found conflicting GTA SA WidescreenFix.asi / vorbisFile.dll, disabled it, relaunched gta_sa.exe, verified WorkingSet64 39.5 MB, MainWindowHandle 7210236, Responding true.
- GTA San Andreas window came up clean.

### 2. Chained real PC actions
- "launch steam then search outlast in it" -> launch_app + open_url("steam://openurl/...") -> opened Outlast store page.
- "what's eating my RAM?" -> grouped list_processes -> VS Code x7 (~1.7 GB), Brave, MemCompression, Defender.
- "kill steam" -> kill_process / kill_process_tree.

### 3. Safe web download (v0.7.0)
- web_search -> check_url_safety (HTTPS, TLD, DNS, HEAD) -> download_file (quarantine + SHA-256 + Windows Defender MpCmdRun.exe scan + dangerous ext check).

## 60+ built-in tools

Core: ping, list_commands, reload_plugins

Files: read_file, write_file, list_dir, stat_path, delete_folder, find_file, zip_folder, unzip_file, file_hash, recent_files

Cleanup: scan_junk, clean_junk, find_broken_shortcuts, disk_report, list_large_files, recycle_bin_size, empty_recycle_bin

Apps & games: find_app, launch_app, launch_steam_game, open_url, open_folder, list_apps, uninstall_app

System: system_info, list_processes, kill_process, kill_process_tree, list_startup, add_startup, remove_startup, battery_status, network_info, list_services, restart_service, wifi_info, disk_health, list_env_vars, list_windows, focus_window, lock_pc, sleep_pc, port_check, ping_host, public_ip, dns_flush

Media: screenshot, clipboard_get, clipboard_set, notify, media_control, set_volume, mute_toggle

Dev: run_shell (guarded), open_in_vscode, git_status, git_commit, git_push, deploy_vercel

Web: web_search, check_url_safety, download_file

Plugins: drop any .py with @tool in /plugins/ -> hot-loads live.

## Safety - hardblock + YES / ALWAYS / NO

- System files (C:\Windows, System32, ProgramData, Boot, Recovery, Registry HKLM/HKCR, format, diskpart, reg delete HKLM) -> ALWAYS hard-blocked. Never asks. Never runs.
- Program Files -> read/launch only.
- Games (Steam/Epic/GOG/whitelists) -> launch/read OK, never delete/modify.
- Everything else -> deck approval card: YES / ALWAYS (this chat) / NO.

## Install (Windows 10/11)

    git clone https://github.com/saudinjakubovic/dex-agent.git
    cd dex-agent
    pip install -r daemon\requirements.txt
    dexagent.bat

Load extension/ unpacked in chrome://extensions, open DeepSeek / ChatGPT / Claude / Gemini, paste token from CMD, hit Start.

## License

MIT. Read the guard. Audit the log. Own your machine.
