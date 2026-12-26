# Dex Agent - Security model

- Layer 1: system hardblock (C:\Windows, ProgramData, Boot, Registry HKLM/HKCR)
- Layer 2: Program Files - read/launch only
- Layer 3: game protection (Steam/Epic/GOG/whitelists)
- Shell guard: allowlist + block patterns + path resolver
