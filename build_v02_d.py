from pathlib import Path
R = Path.cwd()
def w(p, c):
    x = R / p; x.parent.mkdir(parents=True, exist_ok=True); x.write_text(c, encoding="utf-8"); print("wrote", p)

w("extension/content/common.js", r'''// Dex Agent v0.2 - floating Command Deck + bridge
window.DEX = window.DEX || {};
const DEX_URL = "ws://127.0.0.1:8765";

const META = {
  ping:["⚡","core",20], list_commands:["📜","core",120],
  read_file:["📄","fs",60], write_file:["✍️","fs",90], list_dir:["📁","fs",50],
  stat_path:["📊","fs",30], delete_folder:["🗑️","fs",40], find_file:["🔎","fs",70],
  zip_folder:["🗜️","fs",40], unzip_file:["📦","fs",40],
  scan_junk:["🧹","clean",80], disk_report:["💾","clean",120], list_large_files:["📦","clean",70],
  run_shell:["💻","shell",50],
  system_info:["🖥️","sys",90], list_processes:["⚙️","sys",90], list_startup:["🚀","sys",70],
  battery_status:["🔋","sys",30], network_info:["🌐","sys",60], screenshot:["📸","sys",40],
  clipboard_get:["📋","sys",30], clipboard_set:["📋","sys",30], notify:["🔔","sys",20],
  kill_process:["⛔","sys",30],
  launch_app:["🚀","apps",30], launch_steam_game:["🎮","apps",30], open_url:["🌐","apps",20],
  open_folder:["📂","apps",20], list_apps:["📦","apps",100], uninstall_app:["🗑️","apps",40],
  media_control:["🎵","media",20],
  open_in_vscode:["🧩","dev",20], git_status:["🌿","dev",60], git_commit:["✅","dev",50],
  git_push:["⬆️","dev",50], deploy_vercel:["▲","dev",80],
};

window.DEX.initBridge = function (site) {
  if (document.getElementById("dex-deck")) return;

  let ws = null, agentMode = false, busy = false, callsThisTurn = 0;
  const sent = new Set();
  const stats = { cmds: 0, tokens: 0, blocked: 0 };

  const deck = document.createElement("div");
  deck.id = "dex-deck";
  deck.innerHTML = `
    <div id="dex-deck-header">
      <div class="dex-title">
        <span class="dex-dot" id="dex-dot"></span>
        <span>DEX AGENT</span>
        <span class="dex-site">${site}</span>
      </div>
      <div class="dex-header-btns"><button id="dex-min">—</button></div>
    </div>
    <div id="dex-deck-body">
      <div class="dex-row">
        <input id="dex-token" placeholder="paste token from CMD" />
        <button id="dex-start" class="dex-btn primary" disabled>Start</button>
      </div>
      <div id="dex-hint" style="font-size:10px;color:#8b8b9e;">Run dexagent.bat to start daemon</div>
      <div class="dex-stats">
        <div class="dex-stat"><b id="dex-s-cmds">0</b><span>commands</span></div>
        <div class="dex-stat"><b id="dex-s-tok">0</b><span>tokens</span></div>
        <div class="dex-stat"><b id="dex-s-blk">0</b><span>blocked</span></div>
      </div>
      <div class="dex-quick">
        <button data-p="ping the agent">⚡ Ping</button>
        <button data-p="scan junk and tell me how much space I can free">🧹 Scan Junk</button>
        <button data-p="show disk report of my user folder">💾 Disk Report</button>
        <button data-p="open GTA San Andreas">🎮 Open GTA</button>
        <button data-p="system info">🖥️ System Info</button>
      </div>
      <div id="dex-feed"></div>
    </div>`;
  document.body.appendChild(deck);

  const dot = document.getElementById("dex-dot");
  const tokIn = document.getElementById("dex-token");
  const btn = document.getElementById("dex-start");
  const hint = document.getElementById("dex-hint");
  const feed = document.getElementById("dex-feed");

  const hdr = document.getElementById("dex-deck-header");
  let drag = false, ox = 0, oy = 0;
  hdr.addEventListener("mousedown", (e) => {
    if (e.target.tagName === "BUTTON") return;
    drag = true;
    const r = deck.getBoundingClientRect();
    ox = e.clientX - r.left; oy = e.clientY - r.top;
    deck.style.right = "auto"; deck.style.bottom = "auto";
    deck.style.left = r.left + "px"; deck.style.top = r.top + "px";
  });
  window.addEventListener("mousemove", (e) => {
    if (!drag) return;
    deck.style.left = (e.clientX - ox) + "px";
    deck.style.top = (e.clientY - oy) + "px";
  });
  window.addEventListener("mouseup", () => drag = false);

  document.getElementById("dex-min").addEventListener("click", () => {
    deck.classList.toggle("collapsed");
    document.getElementById("dex-min").textContent = deck.classList.contains("collapsed") ? "+" : "—";
  });

  function addFeed(t, cls = "") {
    const d = document.createElement("div");
    d.className = "dex-feed-item " + cls;
    d.textContent = t;
    feed.appendChild(d);
    feed.scrollTop = feed.scrollHeight;
  }

  function refresh() {
    document.getElementById("dex-s-cmds").textContent = stats.cmds;
    document.getElementById("dex-s-tok").textContent = stats.tokens;
    document.getElementById("dex-s-blk").textContent = stats.blocked;
  }

  function getTok() { return (tokIn.value || "").trim(); }

  function setOnline(ok) {
    dot.className = "dex-dot" + (ok ? " online" : "");
    btn.disabled = !ok;
    hint.textContent = ok
      ? (getTok() ? "Connected — token set" : "Connected — paste token from CMD")
      : "Run dexagent.bat to start daemon";
  }

  chrome.storage.local.get(["dex_token"], (r) => {
    if (r.dex_token) { tokIn.value = r.dex_token; if (ws && ws.readyState === 1) setOnline(true); }
  });
  tokIn.addEventListener("input", () => {
    chrome.storage.local.set({ dex_token: tokIn.value.trim() });
    if (ws && ws.readyState === 1) setOnline(true);
  });

  function connect() {
    if (ws && (ws.readyState === 0 || ws.readyState === 1)) return;
    try {
      ws = new WebSocket(DEX_URL);
      ws.onopen = () => { setOnline(true); addFeed("daemon connected", "dex-feed-ok"); };
      ws.onclose = () => { setOnline(false); ws = null; busy = false; };
      ws.onerror = () => setOnline(false);
      ws.onmessage = (ev) => {
        try {
          const m = JSON.parse(ev.data);
          if (m.type === "tool_result") onResult(m);
        } catch (e) {}
      };
    } catch (e) { setOnline(false); }
  }
  setInterval(connect, 1500);
  connect();

  function editor() {
    return document.querySelector('div[contenteditable="true"]')
      || document.querySelector("textarea")
      || document.querySelector('[role="textbox"]');
  }

  function sendChat(text) {
    const el = editor();
    if (!el) { addFeed("editor not found — click chat box", "dex-feed-err"); return; }
    el.focus();
    if (el.tagName === "TEXTAREA") {
      const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
      setter.call(el, text);
      el.dispatchEvent(new Event("input", { bubbles: true }));
    } else {
      el.innerText = text;
      el.dispatchEvent(new InputEvent("input", { bubbles: true, data: text, inputType: "insertText" }));
    }
    setTimeout(() => {
      const sb = document.querySelector('button[data-testid="send-button"], button[aria-label*="Send"], div[role="button"][aria-label*="Send"], button[type="submit"]');
      if (sb && !sb.disabled) sb.click();
      else el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
    }, 350);
  }

  function contract() {
    return [
      "[SYSTEM BRIDGE: DEX AGENT v0.2]",
      "A local Windows command runner is attached. You do NOT execute anything yourself.",
      "To call a tool, output ONE block:",
      "```dex",
      '{"tool":"<name>","args":{...},"reason":"<short why>"}',
      "```",
      "Rules:",
      "1. One ```dex block per reply, then STOP.",
      "2. Wait for [DEX RESULT] before next tool.",
      "3. Never claim you ran a tool — the runner does.",
      "4. Do NOT explore random files unless the user asked.",
      "5. Max 15 tool calls per user request.",
      "6. After [DEX RESULT], either call the next needed tool OR answer in plain text with NO ```dex block.",
      "",
      "MANDATORY FIRST STEP:",
      "Call list_commands with {} right now. Read the returned tool list.",
      "Then reply exactly: 'Connected to Dex Agent. I can see <N> commands. I'm ready to work on your computer — what do you want me to do?'"
    ].join("\n");
  }

  btn.addEventListener("click", () => {
    agentMode = !agentMode;
    btn.textContent = agentMode ? "Stop" : "Start";
    btn.className = "dex-btn " + (agentMode ? "stop" : "primary");
    addFeed(agentMode ? "Agent Mode ON" : "Agent Mode OFF", "dex-feed-ok");
    if (agentMode) {
      callsThisTurn = 0;
      sent.clear();
      sendChat(contract());
    }
  });

  deck.querySelectorAll(".dex-quick button").forEach((b) => {
    b.addEventListener("click", () => {
      if (!agentMode) { addFeed("start agent first", "dex-feed-err"); return; }
      callsThisTurn = 0;
      sendChat(b.dataset.p);
    });
  });

  function hash(s) {
    let h = 0;
    for (let i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0;
    return String(h);
  }

  function sendTool(obj) {
    const token = getTok();
    if (!token) { addFeed("no token set", "dex-feed-err"); return; }
    const meta = META[obj.tool] || ["🔧", "core", 40];
    addFeed(`${meta[0]} -> ${obj.tool}`, "");
    ws.send(JSON.stringify({
      type: "tool_call", id: String(Date.now()), token,
      tool: obj.tool, args: obj.args || {}, reason: obj.reason || "",
    }));
  }

  function onResult(m) {
    busy = false;
    const meta = META[m.tool] || ["🔧", "core", 40];
    const est = meta[2] + Math.ceil(JSON.stringify(m).length / 4);
    stats.tokens += est;
    stats.cmds += 1;
    if (!m.ok) { stats.blocked += 1; addFeed(`✗ ${m.error || "blocked"}`, "dex-feed-err"); }
    else if (m.dry_run) addFeed("↻ dry-run ok", "dex-feed-dry");
    else addFeed(`✓ result ok (~${est} tok)`, "dex-feed-ok");
    refresh();
    sendChat(`[DEX RESULT] ${JSON.stringify(m)}`);
  }

  new MutationObserver(() => {
    if (!agentMode || busy || !ws || ws.readyState !== 1 || callsThisTurn >= 15) return;
    if (!getTok()) return;
    for (const el of document.querySelectorAll("pre code, pre, code")) {
      const txt = (el.innerText || el.textContent || "").trim();
      if (!txt || !txt.includes('"tool"') || txt.length > 500) continue;
      const clean = txt.replace(/^```dex\s*/i, "").replace(/```$/g, "").trim();
      try {
        const obj = JSON.parse(clean);
        if (obj && obj.tool) {
          const h = hash(clean);
          if (sent.has(h)) continue;
          sent.add(h);
          busy = true;
          callsThisTurn += 1;
          sendTool(obj);
          return;
        }
      } catch (e) {}
    }
  }).observe(document.body, { childList: true, subtree: true, characterData: true });
};
''')

print("FILE 4 DONE — all v0.2 files written")