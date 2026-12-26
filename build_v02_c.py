from pathlib import Path
R = Path.cwd()
def w(p, c):
    x = R / p; x.parent.mkdir(parents=True, exist_ok=True); x.write_text(c, encoding="utf-8"); print("wrote", p)

w("extension/manifest.json", '''{
  "manifest_version": 3,
  "name": "Dex Agent",
  "version": "0.2.0",
  "description": "Give your AI hands. Local, visible, system-safe.",
  "permissions": ["storage", "activeTab", "scripting"],
  "host_permissions": [
    "https://chat.deepseek.com/*",
    "https://chatgpt.com/*",
    "https://chat.openai.com/*",
    "https://claude.ai/*",
    "https://gemini.google.com/*"
  ],
  "background": { "service_worker": "background.js" },
  "content_scripts": [
    {
      "matches": [
        "https://chat.deepseek.com/*",
        "https://chatgpt.com/*",
        "https://chat.openai.com/*",
        "https://claude.ai/*",
        "https://gemini.google.com/*"
      ],
      "js": [
        "content/common.js",
        "content/deepseek.js",
        "content/chatgpt.js",
        "content/claude.js",
        "content/gemini.js"
      ],
      "css": ["content/deck.css"],
      "run_at": "document_idle"
    }
  ],
  "action": { "default_popup": "popup.html" }
}
''')

w("extension/background.js", '''chrome.runtime.onInstalled.addListener(() => {
  console.log("Dex Agent v0.2 installed");
});
''')

w("extension/popup.html", '''<!doctype html>
<html><head><meta charset="utf-8"><title>Dex Agent v0.2</title>
<style>body{background:#12121a;color:#eee;font-family:monospace;padding:12px;width:240px}
h3{margin:0 0 8px;color:#2ecc71}p{font-size:12px;color:#9a9ab0;margin:6px 0}</style>
</head><body>
<h3>DEX AGENT v0.2</h3>
<p>Floating Command Deck lives bottom-right on DeepSeek / ChatGPT / Claude / Gemini.</p>
<p>Start <b>dexagent.bat</b>, paste token in the deck, hit Start.</p>
</body></html>
''')

w("extension/popup.js", "console.log('Dex Agent v0.2');")

w("extension/content/deepseek.js", 'window.DEX && window.DEX.initBridge("DeepSeek");\n')
w("extension/content/chatgpt.js", 'window.DEX && window.DEX.initBridge("ChatGPT");\n')
w("extension/content/claude.js", 'window.DEX && window.DEX.initBridge("Claude");\n')
w("extension/content/gemini.js", 'window.DEX && window.DEX.initBridge("Gemini");\n')

w("extension/content/deck.css", '''#dex-deck {
  position: fixed; right: 18px; bottom: 18px; width: 360px; max-height: 470px;
  background: rgba(14, 14, 18, 0.96); color: #e8e8ee; border: 1px solid #2a2a35;
  border-radius: 14px; box-shadow: 0 12px 40px rgba(0,0,0,0.55);
  font-family: 'JetBrains Mono','Consolas',monospace; font-size: 12px;
  z-index: 2147483647; display: flex; flex-direction: column; overflow: hidden;
  backdrop-filter: blur(10px);
}
#dex-deck.collapsed { width: 172px; max-height: 44px; }
#dex-deck-header {
  display: flex; align-items: center; justify-content: space-between;
  padding: 10px 12px; background: linear-gradient(90deg, #15151d, #1c1c28);
  border-bottom: 1px solid #2a2a35; cursor: move; user-select: none;
}
#dex-deck.collapsed #dex-deck-header { border-bottom: none; }
.dex-title { display: flex; align-items: center; gap: 7px; font-weight: 700; letter-spacing: 0.5px; }
.dex-dot { width: 9px; height: 9px; border-radius: 50%; background: #e33; box-shadow: 0 0 8px rgba(238,51,51,0.7); }
.dex-dot.online { background: #2ecc71; box-shadow: 0 0 10px rgba(46,204,113,0.9); }
.dex-site { font-size: 10px; color: #8b8b9e; background: #23232f; padding: 2px 6px; border-radius: 6px; }
.dex-header-btns button { background: transparent; border: none; color: #8b8b9e; cursor: pointer; font-size: 14px; margin-left: 4px; }
.dex-header-btns button:hover { color: #fff; }
#dex-deck-body { padding: 10px 12px; overflow-y: auto; display: flex; flex-direction: column; gap: 8px; }
#dex-deck.collapsed #dex-deck-body { display: none; }
.dex-row { display: flex; gap: 6px; align-items: center; }
.dex-row input { flex: 1; background: #1a1a24; border: 1px solid #2e2e3d; color: #e8e8ee; padding: 6px 8px; border-radius: 8px; font-size: 11px; }
.dex-btn { background: #2b2b3d; border: 1px solid #3a3a50; color: #e8e8ee; padding: 6px 10px; border-radius: 8px; cursor: pointer; font-size: 11px; font-weight: 600; }
.dex-btn.primary { background: linear-gradient(135deg,#2ecc71,#27ae60); border-color: #2ecc71; color: #06140c; }
.dex-btn.stop { background: linear-gradient(135deg,#e74c3c,#c0392b); border-color: #e74c3c; color: #fff; }
.dex-btn:disabled { opacity: 0.4; cursor: not-allowed; }
.dex-stats { display: grid; grid-template-columns: repeat(3, 1fr); gap: 6px; }
.dex-stat { background: #1a1a24; border: 1px solid #262635; border-radius: 8px; padding: 6px; text-align: center; }
.dex-stat b { display: block; font-size: 13px; color: #2ecc71; }
.dex-stat span { font-size: 9px; color: #8b8b9e; text-transform: uppercase; letter-spacing: 0.4px; }
#dex-feed { background: #12121a; border: 1px solid #222230; border-radius: 8px; padding: 6px; max-height: 130px; overflow-y: auto; font-size: 10.5px; line-height: 1.45; }
.dex-feed-item { padding: 3px 4px; border-bottom: 1px solid #1c1c28; }
.dex-feed-item:last-child { border-bottom: none; }
.dex-feed-ok { color: #2ecc71; }
.dex-feed-err { color: #e74c3c; }
.dex-feed-dry { color: #f1c40f; }
.dex-quick { display: flex; flex-wrap: wrap; gap: 5px; }
.dex-quick button { background: #1f1f2b; border: 1px solid #303044; color: #b8b8cc; padding: 4px 8px; border-radius: 14px; font-size: 10px; cursor: pointer; }
.dex-quick button:hover { background: #2b2b3d; color: #fff; }
''')

print("FILE 3 PART A DONE (manifest/css/hosts)")