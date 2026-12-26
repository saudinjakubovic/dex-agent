# Security model

## Hardblocked forever (no prompt, no override)

- `C:\Windows\*`, `C:\Windows\System32\*`, `SysWOW64`, `WinSxS`
- `C:\ProgramData\*`, `C:\Boot`, `C:\Recovery`, `C:\System Volume Information`
- `pagefile.sys`, `hiberfil.sys`, `swapfile.sys`, `bootmgr`, `BOOTNXT`
- Registry `HKLM`, `HKCR`, `HKU\.DEFAULT`, `HKU\S-1-5-18/19/20`
- Shell verbs: `format`, `diskpart`, `bcdedit`, `bootrec`, `takeown`, `icacls`, `reg delete HKLM`, `sc stop/delete` on system services, `shutdown /s`, `taskkill /f /im explorer|lsass|csrss|wininit|services`

## Read / launch only

- `C:\Program Files\*`, `C:\Program Files (x86)\*`
- Games: Steam/Epic/GOG libraries auto-detected + user `[protected_paths]` in `dexagent.ini`

## Approval flow

Destructive tools pop the deck card:
- **✔ YES** — allow once
- **✔ ALWAYS** — allow this tool for the rest of this chat (stored in `sessionStorage`)
- **✘ NO** — deny

## Vision click safety

`click_safe` refuses to click if local OCR around `(x,y)` contains `cancel`, `purchase`, `buy`, `delete`, `uninstall`, `remove`, `close` unless `expect_text` matches or `force=true`.

`uia_click` invokes real Windows UI Automation `InvokePattern` buttons — exact control, never a guessed coordinate.

## Audit log

Every tool call logged in SQLite `~/.dex/actions.db` (`tool`, `args`, `ok`, `dry_run`, `error`, `duration_ms`, `reversible`).
Export last 200 via `export_actions_json {"limit":200}`.

## Token

- Fresh random token generated on every daemon start.
- Auto-copied to clipboard on start (v0.8.9+).
- Every WebSocket message checked for token; mismatch → `bad_token`, extension clears stored token and asks user to paste the new one.
