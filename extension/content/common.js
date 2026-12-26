// Dex Agent v1.0.0 - clean deck UI, 6 useful quick actions, tabs, clipboard token paste
window.DEX = window.DEX || {};
const DEX_URL = "ws://127.0.0.1:8765";

const META = {
  ping:["⚡","core",20], list_commands:["📜","core",120], reload_plugins:["🔄","core",30],
  quick_system_check:["🩺","core",120], quick_scan_clean:["🧹","core",90], whats_on_screen:["👁️","vision",200],
  safe_download_url:["⬇️","web",120], smart_find_app:["🔎","apps",40], agent_report:["❤️","core",40],
  find_app:["🔎","apps",40], launch_app:["🚀","apps",30], launch_steam_game:["🎮","apps",30],
  open_url:["🌐","apps",20], open_folder:["📂","apps",20], list_apps:["📦","apps",100],
  read_file:["📄","fs",60], write_file:["✍️","fs",90], list_dir:["📁","fs",50], stat_path:["📊","fs",30],
  delete_folder:["🗑️","fs",40], find_file:["🔎","fs",70], zip_folder:["🗜️","fs",40], unzip_file:["📦","fs",40],
  scan_junk:["🧹","clean",80], clean_junk:["✨","clean",90], find_broken_shortcuts:["🧩","clean",70],
  disk_report:["💾","clean",120], list_large_files:["📦","clean",70], recycle_bin_size:["🗑️","clean",30],
  empty_recycle_bin:["🗑️","clean",30],
  run_shell:["💻","shell",50],
  system_info:["🖥️","sys",90], list_processes:["⚙️","sys",90], list_startup:["🚀","sys",70],
  battery_status:["🔋","sys",30], network_info:["🌐","sys",60], screenshot:["📸","sys",40],
  clipboard_get:["📋","sys",30], clipboard_set:["📋","sys",30], notify:["🔔","sys",20],
  kill_process:["⛔","sys",30], kill_process_tree:["⛔","sys",30], dns_flush:["🌐","sys",20],
  web_search:["🌐","web",80], check_url_safety:["🔍","web",50], download_file:["⬇️","web",120],
  list_windows:["🪟","sys",70], focus_window:["🪟","sys",20], set_volume:["🔊","media",20],
  mute_toggle:["🔇","media",20], lock_pc:["🔒","sys",10], sleep_pc:["💤","sys",10],
  list_services:["⚙️","sys",100], restart_service:["⚙️","sys",30], wifi_info:["📶","sys",80],
  disk_health:["💽","sys",80], list_env_vars:["🌿","sys",120], recent_files:["🕒","fs",90],
  add_startup:["🚀","sys",30], remove_startup:["🚀","sys",30], file_hash:["🔐","fs",40],
  ping_host:["📡","sys",40], port_check:["🔌","sys",30], public_ip:["🌍","sys",20],
  get_screen_resolution:["🖥️","sys",10], mouse_move:["🖱️","ui",10], mouse_click:["🖱️","ui",10],
  type_text:["⌨️","ui",20], send_keys:["⌨️","ui",20],
  cursor_position:["🖱️","vision",10], capture_screen_vision:["👁️","vision",200],
  screenshot_region:["📸","vision",80], screen_ocr:["🔍","vision",150],
  find_text_on_screen:["🎯","vision",150], click_text:["🖱️","vision",60],
  type_into_field:["⌨️","vision",60], verify_click:["✅","vision",80], wait_for_text:["⏳","vision",40],
  hover_and_read:["🖱️","vision",80], uia_find_controls:["🪟","vision",100],
  uia_click:["🪟","vision",40], click_safe:["🛡️","vision",50],
  ocr_crop:["🔍","vision",120], find_button_by_color:["🎨","vision",100], hover_scan_grid:["🖱️","vision",150],
  wait_for_file:["⏳","sys",30], wait_for_process:["⏳","sys",30], wait_for_download:["⏳","sys",60],
  clipboard_history:["📋","sys",40], open_chat_url:["🌐","apps",20], speak:["🔊","sys",30],
  screen_record_start:["🎥","vision",60], screen_record_stop:["🎥","vision",30],
  open_in_vscode:["🧩","dev",20], git_status:["🌿","dev",60], git_commit:["✅","dev",50],
  git_push:["⬆️","dev",50], deploy_vercel:["▲","dev",80],
};

window.DEX.initBridge = function () {
  const host = location.hostname;
  const site =
    host.includes("chatgpt") || host.includes("openai") ? "ChatGPT" :
    host.includes("deepseek") ? "DeepSeek" :
    host.includes("claude") ? "Claude" :
    host.includes("gemini") ? "Gemini" :
    host.includes("grok") ? "Grok" :
    host.includes("perplexity") ? "Perplexity" :
    host.includes("copilot") ? "Copilot" : host;

  const old = document.getElementById("dex-deck");
  if (old) old.remove();

  let ws = null, agentMode = false, autoSend = true, busy = false;
  let busyTimer = null, lastCommandPrompt = "";
  let lastToolPayload = null, pendingApproval = null;
  const toolQueue = [];
  const sent = new Set();
  const scannedEls = new WeakSet();
  const stats = { cmds: 0, tokens: 0, blocked: 0 };

  const alwaysApproved = new Set();
  try {
    const saved = sessionStorage.getItem("dex_always_" + site);
    if (saved) JSON.parse(saved).forEach((t) => alwaysApproved.add(t));
  } catch (e) {}
  function saveAlways() {
    try { sessionStorage.setItem("dex_always_" + site, JSON.stringify([...alwaysApproved])); } catch (e) {}
  }

  const deck = document.createElement("div");
  deck.id = "dex-deck";
  deck.innerHTML = `
    <div id="dex-deck-header">
      <div class="dex-title">
        <span class="dex-dot" id="dex-dot"></span>
        <span>DEX AGENT v1.0.1</span>
        <span class="dex-site">${site}</span>
      </div>
      <div class="dex-header-btns">
        <button id="dex-stop-all" title="Emergency STOP" style="color:#e74c3c;font-weight:700;font-size:15px;">⛔</button>
        <button id="dex-min">—</button>
      </div>
    </div>
    <div id="dex-deck-body">
      <div class="dex-row">
        <input id="dex-token" placeholder="paste token (auto-copied from CMD)" />
        <button id="dex-start" class="dex-btn primary" disabled>Start</button>
      </div>
      <div id="dex-hint" style="font-size:10px;color:#8b8b9e;">Run dexagent.bat → token auto-copies → Ctrl+V here</div>

      <div class="dex-row">
        <button id="dex-auto" class="dex-btn" style="flex:1;background:#1f3a2c;border-color:#2ecc71;color:#2ecc71;">Auto: ON</button>
        <button id="dex-dry" class="dex-btn" style="flex:1;">Dry-run: OFF</button>
        <button id="dex-reload" class="dex-btn" title="Reload plugins">🔄</button>
        <button id="dex-send" class="dex-btn" style="flex:1;background:#3b3b52;border-color:#ffb86c;color:#ffb86c;">📨 Send</button>
      </div>
      <div id="dex-pending" style="font-size:10px;color:#ffb86c;display:none;">Pending — press Send</div>

      <div id="dex-approval" style="display:none;border:1px solid #ffb86c;background:#241a0e;padding:8px;border-radius:8px;font-size:11px;color:#ffd7a1;">
        <div id="dex-approval-reason" style="margin-bottom:6px;"></div>
        <code id="dex-approval-cmd" style="display:block;background:#111;padding:4px;border-radius:4px;color:#9f9;word-break:break-all;margin-bottom:6px;"></code>
        <div style="display:flex;gap:6px;">
          <button id="dex-approve-yes" class="dex-btn" style="flex:1;background:#2ecc71;color:#06140c;border-color:#2ecc71;">✔ YES</button>
          <button id="dex-approve-always" class="dex-btn" style="flex:1.3;background:#3498db;color:#fff;border-color:#3498db;">✔ ALWAYS</button>
          <button id="dex-approve-no" class="dex-btn" style="flex:1;background:#e74c3c;color:#fff;border-color:#e74c3c;">✘ NO</button>
        </div>
      </div>

      <div class="dex-row" style="margin-top:4px;">
        <button id="dex-tab-feed" class="dex-btn" style="flex:1;background:#2ecc71;color:#06140c;">Feed</button>
        <button id="dex-tab-tools" class="dex-btn" style="flex:1;">Tools</button>
        <button id="dex-tab-stats" class="dex-btn" style="flex:1;">Stats</button>
        <button id="dex-tab-docs" class="dex-btn" style="flex:1;">Docs</button>
      </div>

      <div class="dex-quick">
        <button data-p="run quick system check and tell me the summary">🩺 System Check</button>
        <button data-p="scan junk and tell me how much space I can free">🧹 Scan Junk</button>
        <button data-p="what is on my screen right now?">👁 What's On Screen</button>
        <button data-p="find app: notepad">🔎 Find App</button>
        <button data-p="safely download this URL and scan with defender: ">⬇ Safe Download</button>
        <button data-p="list all open windows">🪟 Windows</button>
      </div>

      <div class="dex-stats">
        <div class="dex-stat"><b id="dex-s-cmds">0</b><span>commands</span></div>
        <div class="dex-stat"><b id="dex-s-tok">0</b><span>tokens</span></div>
        <div class="dex-stat"><b id="dex-s-blk">0</b><span>blocked</span></div>
      </div>

      <div id="dex-feed"></div>
      <div id="dex-tools-view" style="display:none;font-size:11px;color:#b8b8cc;max-height:160px;overflow:auto;white-space:pre-wrap;"></div>
      <div id="dex-stats-view" style="display:none;font-size:11px;color:#b8b8cc;max-height:160px;overflow:auto;white-space:pre-wrap;"></div>
      <div id="dex-docs-view" style="display:none;font-size:11px;color:#b8b8cc;max-height:160px;overflow:auto;white-space:pre-wrap;"></div>
    </div>`;
  document.body.appendChild(deck);

  const $ = (id) => document.getElementById(id);
  const dot = $("dex-dot"), tokIn = $("dex-token"), btn = $("dex-start");
  const autoBtn = $("dex-auto"), dryBtn = $("dex-dry"), reloadBtn = $("dex-reload"), sendBtn = $("dex-send");
  const pendingEl = $("dex-pending"), approvalBox = $("dex-approval"), approvalReason = $("dex-approval-reason");
  const approvalCmd = $("dex-approval-cmd"), yesBtn = $("dex-approve-yes"), alwaysBtn = $("dex-approve-always"), noBtn = $("dex-approve-no");
  const hint = $("dex-hint"), feed = $("dex-feed");
  const stopAllBtn = $("dex-stop-all");
  const toolsView = $("dex-tools-view"), statsView = $("dex-stats-view"), docsView = $("dex-docs-view");

  let dryRunAll = false;
  let soundOn = true;

  const hdr = $("dex-deck-header");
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
  window.addEventListener("mouseup", () => (drag = false));

  $("dex-min").addEventListener("click", () => {
    deck.classList.toggle("collapsed");
    $("dex-min").textContent = deck.classList.contains("collapsed") ? "+" : "—";
  });

  function addFeed(t, cls = "") {
    const d = document.createElement("div");
    d.className = "dex-feed-item " + cls;
    d.textContent = t;
    feed.appendChild(d);
    feed.scrollTop = feed.scrollHeight;
  }

  function refresh() {
    $("dex-s-cmds").textContent = stats.cmds;
    $("dex-s-tok").textContent = stats.tokens;
    $("dex-s-blk").textContent = stats.blocked;
    if (statsView && statsView.style.display !== "none") refreshStatsView();
  }

  function refreshStatsView() {
    statsView.textContent =
      "Session commands: " + stats.cmds +
      "\nSession tokens: " + stats.tokens +
      "\nBlocked: " + stats.blocked +
      "\nHost: " + site +
      "\nDry-run all: " + (dryRunAll ? "ON" : "OFF") +
      "\nAuto-loop: " + (autoSend ? "ON" : "OFF") +
      "\nQueue length: " + toolQueue.length;
  }

  function refreshToolsView() {
    toolsView.textContent = "Use list_commands in chat to see all 2000+ tools by category.\n\nTop tools:\n" +
      Object.keys(META).slice(0, 60).map(k => "- " + k + " (" + (META[k][1] || "") + ")").join("\n");
  }

  function refreshDocsView() {
    docsView.textContent =
      "Dex Agent v1.0.0\n\n" +
      "1. Start dexagent.bat → token auto-copies.\n" +
      "2. Paste token in deck, click Start.\n" +
      "3. Ask AI in natural language.\n\n" +
      "Safety:\n" +
      "- System paths hard-blocked forever.\n" +
      "- Destructive tools ask YES / ALWAYS / NO.\n" +
      "- click_safe refuses Cancel/Purchase/Delete near cursor.\n\n" +
      "Docs: docs/commands.md · docs/plugins.md · docs/security.md · docs/vision.md";
  }

  function setTab(which) {
    [feed, toolsView, statsView, docsView].forEach(v => { if (v) v.style.display = "none"; });
    ["dex-tab-feed", "dex-tab-tools", "dex-tab-stats", "dex-tab-docs"].forEach(id => {
      const el = $(id); if (el) el.style.background = "#2b2b3d";
    });
    if (which === "feed") { feed.style.display = "block"; $("dex-tab-feed").style.background = "#2ecc71"; }
    if (which === "tools") { toolsView.style.display = "block"; refreshToolsView(); $("dex-tab-tools").style.background = "#2ecc71"; }
    if (which === "stats") { statsView.style.display = "block"; refreshStatsView(); $("dex-tab-stats").style.background = "#2ecc71"; }
    if (which === "docs") { docsView.style.display = "block"; refreshDocsView(); $("dex-tab-docs").style.background = "#2ecc71"; }
  }
  $("dex-tab-feed").addEventListener("click", () => setTab("feed"));
  $("dex-tab-tools").addEventListener("click", () => setTab("tools"));
  $("dex-tab-stats").addEventListener("click", () => setTab("stats"));
  $("dex-tab-docs").addEventListener("click", () => setTab("docs"));

  function getTok() { return (tokIn.value || "").trim(); }

  function setOnline(ok) {
    dot.className = "dex-dot" + (ok ? " online" : "");
    btn.disabled = !ok;
    hint.textContent = ok
      ? (getTok() ? "Connected — token set" : "Connected — paste token (Ctrl+V)")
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
      ws.onopen = () => setOnline(true);
      ws.onclose = () => { setOnline(false); ws = null; busy = false; if (busyTimer) clearTimeout(busyTimer); };
      ws.onerror = () => setOnline(false);
      ws.onmessage = (ev) => {
        try {
          const m = JSON.parse(ev.data);
          if (m.type === "tool_result" && m.error === "bad_token") {
            addFeed("✗ token changed — paste new token from CMD (auto-copied)", "dex-feed-err");
            chrome.storage.local.remove(["dex_token"]);
            tokIn.value = ""; setOnline(true); busy = false;
            stagePrompt(defaultContract());
            return;
          }
          if (m.type === "tool_result") onResult(m);
        } catch (e) { addFeed("bad ws msg", "dex-feed-err"); }
      };
    } catch (e) { setOnline(false); }
  }
  setInterval(connect, 1000);
  connect();

  function editor() {
    return (
      document.querySelector('#prompt-textarea[contenteditable="true"]') ||
      document.querySelector('div[contenteditable="true"]') ||
      document.querySelector("textarea") ||
      document.querySelector('[role="textbox"]')
    );
  }

  function putIntoBox(text) {
    const el = editor();
    if (!el) { addFeed("editor not found — click chat box", "dex-feed-err"); return false; }
    el.focus();
    if (el.tagName === "TEXTAREA") {
      const setter = Object.getOwnPropertyDescriptor(window.HTMLTextAreaElement.prototype, "value").set;
      setter.call(el, text);
      el.dispatchEvent(new Event("input", { bubbles: true }));
      return true;
    }
    el.focus();
    const range = document.createRange();
    range.selectNodeContents(el);
    const sel = window.getSelection();
    sel.removeAllRanges(); sel.addRange(range);
    const dt = new DataTransfer();
    dt.setData("text/plain", text);
    el.dispatchEvent(new ClipboardEvent("paste", { bubbles: true, cancelable: true, clipboardData: dt }));
    setTimeout(() => {
      if (!el.innerText || !el.innerText.includes(text.slice(0, 15))) {
        document.execCommand("insertText", false, text);
        el.dispatchEvent(new InputEvent("input", { bubbles: true, data: text, inputType: "insertText" }));
      }
    }, 60);
    return true;
  }

  function clickPageSend() {
    const el = editor();
    if (!el) return false;
    const tryClick = () => {
      const sb =
        document.querySelector('button[data-testid="send-button"]') ||
        document.querySelector('button[aria-label*="Send"]') ||
        document.querySelector('div[role="button"][aria-label*="Send"]') ||
        document.querySelector('button[type="submit"]');
      if (sb && !sb.disabled) { sb.click(); return true; }
      return false;
    };
    if (tryClick()) return true;
    let tries = 0;
    const iv = setInterval(() => {
      tries += 1;
      if (tryClick() || tries >= 10) {
        clearInterval(iv);
        if (tries >= 10) el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true }));
      }
    }, 120);
    return true;
  }

  function defaultContract() {
    const strict = (site === "Claude" || site === "Gemini" || site === "Grok" || site === "Perplexity" || site === "Copilot");
    if (strict) {
      return [
        "[LOCAL JSON RUNNER — USER ATTACHED]",
        "The user attached a local JSON runner in this chat. You do NOT claim access to the PC.",
        "Reply with ONE ```dex block containing valid JSON:",
        '{"tool":"list_commands","args":{},"reason":"discover"}',
        "The user's script executes it and posts back [DEX RESULT]."
      ].join("\n");
    }
    return [
      "[SYSTEM BRIDGE: DEX AGENT v1.0.1]",
      "A local Windows command runner is attached. You do NOT execute anything yourself.",
      "To call a tool, output ONE block:",
      "```dex",
      '{"tool":"list_commands","args":{},"reason":"discover commands"}',
      "```",
      "Wait for [DEX RESULT]. Then reply with: Connected to Dex Agent. I'm ready to work on your computer."
    ].join("\n");
  }

  function playApprovalSound() {
    if (!soundOn) return;
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const o = ctx.createOscillator(); const g = ctx.createGain();
      o.type = "sine"; o.frequency.value = 880;
      o.connect(g); g.connect(ctx.destination);
      g.gain.setValueAtTime(0.08, ctx.currentTime);
      o.start(); o.stop(ctx.currentTime + 0.18);
      setTimeout(() => ctx.close(), 400);
    } catch (e) {}
  }

  function stagePrompt(text) {
    lastCommandPrompt = text;
    putIntoBox(text);
    if (autoSend) {
      setTimeout(() => {
        const ok = clickPageSend();
        pendingEl.style.display = "none";
        sendBtn.style.background = "#3b3b52"; sendBtn.style.color = "#ffb86c";
        addFeed(ok ? "📨 auto-sent" : "auto-send failed — press 📨", ok ? "dex-feed-ok" : "dex-feed-err");
      }, 300);
      return;
    }
    pendingEl.style.display = "block";
    pendingEl.textContent = "Pending — press 📨 Send";
    sendBtn.style.background = "#ffb86c"; sendBtn.style.color = "#1a1a24";
    addFeed("📝 prompt ready — click 📨 Send", "dex-feed-dry");
  }

  autoBtn.addEventListener("click", () => {
    autoSend = !autoSend;
    autoBtn.textContent = autoSend ? "Auto: ON" : "Auto: OFF";
    autoBtn.style.background = autoSend ? "#1f3a2c" : "#3b2a1f";
    autoBtn.style.borderColor = autoSend ? "#2ecc71" : "#ffb86c";
    autoBtn.style.color = autoSend ? "#2ecc71" : "#ffb86c";
    addFeed(autoSend ? "Auto-loop ON" : "Auto-loop OFF", "dex-feed-ok");
  });

  dryBtn.addEventListener("click", () => {
    dryRunAll = !dryRunAll;
    dryBtn.textContent = dryRunAll ? "Dry-run: ON" : "Dry-run: OFF";
    dryBtn.style.background = dryRunAll ? "#3b2a1f" : "#2b2b3d";
    dryBtn.style.color = dryRunAll ? "#ffb86c" : "#b8b8cc";
    addFeed(dryRunAll ? "Dry-run ALL ON — destructive tools will preview only" : "Dry-run ALL OFF", "dex-feed-dry");
  });

  stopAllBtn.addEventListener("click", () => {
    agentMode = false;
    toolQueue.length = 0;
    busy = false;
    if (busyTimer) clearTimeout(busyTimer);
    if (pendingApproval) { pendingApproval = null; approvalBox.style.display = "none"; }
    btn.textContent = "Start";
    btn.className = "dex-btn primary";
    addFeed("⛔ EMERGENCY STOP — agent mode OFF, queue cleared", "dex-feed-err");
  });

  reloadBtn.addEventListener("click", () => {
    if (!ws || ws.readyState !== 1) return;
    addFeed("🔄 reload_plugins...", "");
    ws.send(JSON.stringify({
      type: "tool_call", id: "plug-" + Date.now(), token: getTok(),
      tool: "reload_plugins", args: {}, reason: "manual reload from deck",
    }));
  });

  sendBtn.addEventListener("click", () => {
    let text = lastCommandPrompt || defaultContract();
    lastCommandPrompt = text;
    putIntoBox(text);
    setTimeout(() => {
      const ok = clickPageSend();
      pendingEl.style.display = "none";
      sendBtn.style.background = "#3b3b52"; sendBtn.style.color = "#ffb86c";
      addFeed(ok ? "📨 sent" : "send failed", ok ? "dex-feed-ok" : "dex-feed-err");
    }, 450);
  });

  yesBtn.addEventListener("click", () => {
    if (!pendingApproval) return;
    const m = pendingApproval;
    pendingApproval = null; approvalBox.style.display = "none"; busy = true;
    addFeed("✔ approved once — running...", "dex-feed-ok");
    const payload = lastToolPayload || { tool: m.tool, args: {} };
    ws.send(JSON.stringify({
      type: "approve", id: String(Date.now()), token: getTok(),
      tool: payload.tool, args: payload.args || {},
    }));
    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => { busy = false; addFeed("daemon silent 12s — reset", "dex-feed-err"); if (toolQueue.length > 0) drainQueue(); }, 12000);
  });

  alwaysBtn.addEventListener("click", () => {
    if (!pendingApproval) return;
    const m = pendingApproval;
    const payload = lastToolPayload || { tool: m.tool, args: {} };
    alwaysApproved.add(payload.tool);
    saveAlways();
    pendingApproval = null; approvalBox.style.display = "none"; busy = true;
    addFeed(`✔ ALWAYS approved ${payload.tool} in this chat`, "dex-feed-ok");
    ws.send(JSON.stringify({
      type: "approve", id: String(Date.now()), token: getTok(),
      tool: payload.tool, args: payload.args || {},
    }));
    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => { busy = false; addFeed("daemon silent 12s — reset", "dex-feed-err"); if (toolQueue.length > 0) drainQueue(); }, 12000);
  });

  noBtn.addEventListener("click", () => {
    pendingApproval = null; approvalBox.style.display = "none";
    addFeed("✘ denied", "dex-feed-err");
    stagePrompt('[DEX RESULT] {"ok":false,"error":"user_denied"}\nDo NOT retry. Ask user what to do next.');
  });

  btn.addEventListener("click", () => {
    agentMode = !agentMode;
    btn.textContent = agentMode ? "Stop" : "Start";
    btn.className = "dex-btn " + (agentMode ? "stop" : "primary");
    addFeed(agentMode ? "Agent Mode ON" : "Agent Mode OFF", "dex-feed-ok");
    if (agentMode) {
      sent.clear(); toolQueue.length = 0;
      if (!ws || ws.readyState !== 1) { addFeed("ws not ready", "dex-feed-err"); stagePrompt(defaultContract()); return; }
      const token = getTok();
      if (!token) { addFeed("no token", "dex-feed-err"); stagePrompt(defaultContract()); return; }
      addFeed("📜 -> list_commands (auto)", "");
      busy = true;
      ws.send(JSON.stringify({
        type: "tool_call", id: "start-" + Date.now(), token,
        tool: "list_commands", args: {}, reason: "auto handshake",
      }));
      setTimeout(() => {
        if (busy) { addFeed("no reply — fallback", "dex-feed-err"); busy = false; stagePrompt(defaultContract()); }
      }, 2500);
    }
  });

  deck.querySelectorAll(".dex-quick button").forEach((b) => {
    b.addEventListener("click", () => {
      if (!agentMode) { addFeed("start agent first", "dex-feed-err"); return; }
      stagePrompt(b.dataset.p);
    });
  });

  function hash(s) {
    let h = 0;
    for (let i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0;
    return String(h);
  }

  function parseDexJson(raw) {
    let s = (raw || "").replace(/\u200b/g, "").replace(/[\u2028\u2029]/g, "\n").trim();
    s = s.replace(/^```dex\s*/i, "").replace(/```$/g, "").trim();
    const a = s.indexOf("{"), b = s.lastIndexOf("}");
    if (a !== -1 && b > a) s = s.slice(a, b + 1);
    try { return JSON.parse(s); } catch (e) {}
    try { return JSON.parse(s.replace(/\r?\n/g, "\\n")); } catch (e) {}
    try {
      const fixed = s.replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/\r?\n/g, "\\n");
      return JSON.parse(fixed);
    } catch (e) {}
    return null;
  }

  function drainQueue() {
    if (busy || !agentMode || !ws || ws.readyState !== 1) return;
    if (toolQueue.length === 0) return;
    const next = toolQueue.shift();
    busy = true;
    sendTool(next);
  }

  function sendTool(obj) {
    const token = getTok();
    if (!token) { addFeed("no token", "dex-feed-err"); busy = false; return; }
    const meta = META[obj.tool] || ["🔧", "core", 40];
    addFeed(`${meta[0]} -> ${obj.tool}`, "");
    if (!ws || ws.readyState !== 1) { addFeed("ws closed", "dex-feed-err"); busy = false; return; }
    lastToolPayload = { tool: obj.tool, args: obj.args || {} };

    const payload = {
      type: "tool_call", id: String(Date.now()), token,
      tool: obj.tool, args: obj.args || {}, reason: obj.reason || "",
    };
    if (alwaysApproved.has(obj.tool)) {
      payload.approved = true;
      addFeed(`✔ auto-approved (always) ${obj.tool}`, "dex-feed-dry");
    }
    if (dryRunAll) payload.dry_run = true;

    ws.send(JSON.stringify(payload));
    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => {
      busy = false;
      addFeed("daemon silent 12s — reset", "dex-feed-err");
      if (toolQueue.length > 0) drainQueue();
    }, 12000);
  }

  function onResult(m) {
    busy = false;
    if (busyTimer) clearTimeout(busyTimer);
    const meta = META[m.tool] || ["🔧", "core", 40];
    const est = meta[2] + Math.ceil(JSON.stringify(m).length / 4);
    stats.tokens += est; stats.cmds += 1;

    let sendObj = m;

    if (m.tool === "capture_screen_vision" && m.data && m.data.data_url) {
      addFeed("👁️ screen captured — preview in deck", "dex-feed-ok");
      const img = document.createElement("img");
      img.src = m.data.data_url;
      img.style.width = "100%"; img.style.borderRadius = "6px"; img.style.marginTop = "4px";
      feed.appendChild(img); feed.scrollTop = feed.scrollHeight;
      sendObj = {
        type: m.type, id: m.id, tool: m.tool, ok: m.ok, dry_run: m.dry_run, duration_ms: m.duration_ms,
        data: { ok: true, width: m.data.width, height: m.data.height, cursor: m.data.cursor, ocr_sample: m.data.ocr_sample || "" }
      };
    }

    if (m.tool === "find_button_by_color" && m.data && m.data.preview_data_url) {
      addFeed(`🎨 color blobs: ${m.data.count} · top @ (${m.data.top_center?.x}, ${m.data.top_center?.y}) · OCR: ${m.data.top_ocr || ""}`, "dex-feed-ok");
      const img = document.createElement("img");
      img.src = m.data.preview_data_url;
      img.style.width = "100%"; img.style.borderRadius = "6px"; img.style.marginTop = "4px";
      feed.appendChild(img); feed.scrollTop = feed.scrollHeight;
      sendObj = {
        type: m.type, id: m.id, tool: m.tool, ok: m.ok, dry_run: m.dry_run, duration_ms: m.duration_ms,
        data: { ok: true, found: m.data.found, color: m.data.color, count: m.data.count, top_center: m.data.top_center, top_ocr: m.data.top_ocr || "", blobs: (m.data.blobs || []).slice(0, 3) }
      };
    }

    if (m.tool === "hover_and_read" && m.data && m.data.crop_data_url) {
      addFeed(`🖱️ hover @ (${m.data.x}, ${m.data.y}) · ${m.data.ocr || ""}`, "dex-feed-ok");
      const img = document.createElement("img");
      img.src = m.data.crop_data_url;
      img.style.width = "100%"; img.style.borderRadius = "6px"; img.style.marginTop = "4px";
      feed.appendChild(img); feed.scrollTop = feed.scrollHeight;
      sendObj = {
        type: m.type, id: m.id, tool: m.tool, ok: m.ok, dry_run: m.dry_run, duration_ms: m.duration_ms,
        data: { ok: true, x: m.data.x, y: m.data.y, ocr: m.data.ocr || "", uia_control: m.data.uia_control || null }
      };
    }

    let jsonStr = JSON.stringify(sendObj);
    if (jsonStr.length > 5500) jsonStr = jsonStr.slice(0, 5500) + '…[truncated]" }';

    if (m.needs_approval) {
      addFeed(`⚠ approval needed: ${m.reason || "allow?"}`, "dex-feed-dry");
      playApprovalSound();
      approvalBox.style.display = "block";
      approvalReason.textContent = m.reason || "Allow this command?";
      approvalCmd.textContent = m.cmd || "";
      pendingApproval = m;
      refresh();
      return;
    }

    const dataOk = !(m.data && m.data.ok === false);
    if (!m.ok || !dataOk) {
      stats.blocked += 1;
      addFeed(`✗ ${m.error || (m.data && m.data.error) || "blocked"}`, "dex-feed-err");
      refresh();
      if (toolQueue.length > 0) { drainQueue(); return; }
      stagePrompt(`[DEX RESULT] ${jsonStr}\nIf failed, fix args or use launch_app/open_folder. Do NOT web search.`);
      return;
    }

    if (m.tool === "download_file" && m.data) {
      const d = m.data;
      addFeed(`⬇ downloaded ${d.filename || ""} (${d.size_mb || 0} MB) · Defender: ${d.defender || "?"} · safe=${d.safe}`, d.safe ? "dex-feed-ok" : "dex-feed-err");
    } else if (m.tool === "find_text_on_screen" && m.data && m.data.best) {
      addFeed(`🎯 found "${m.data.best.word}" @ (${m.data.best.x}, ${m.data.best.y})`, "dex-feed-ok");
    } else if (m.tool === "uia_find_controls" && m.data && m.data.count) {
      addFeed(`🪟 UIA found ${m.data.count} controls`, "dex-feed-ok");
    } else if (m.tool === "uia_click" && m.data && m.data.invoked) {
      addFeed(`🪟 UIA invoked "${m.data.invoked}"`, "dex-feed-ok");
    } else if (m.dry_run) {
      addFeed("↻ dry-run ok (not executed)", "dex-feed-dry");
    } else if (m.tool === "list_commands" && m.data) {
      addFeed("✓ command index loaded (~" + est + " tok)", "dex-feed-ok");
    } else {
      addFeed(`✓ result ok (~${est} tok)`, "dex-feed-ok");
    }

    refresh();

    if (toolQueue.length > 0) { drainQueue(); return; }

    if (m.tool === "list_commands" && m.data) {
      const total = m.data.total_commands || m.data.count || 0;
      const cats = m.data.categories || {};
      const coreTools = m.data.core_tools || m.data.commands || [];
      const catLines = Object.entries(cats).map(([k, v]) => `- ${k}: ${v} commands`).join("\n");
      const coreSummary = coreTools.slice(0, 30).map((c) => `- ${c.name}: ${c.description || ""}`).join("\n");
      const strict = (site === "Claude" || site === "Gemini" || site === "Grok" || site === "Perplexity" || site === "Copilot");

      const msg = strict ? [
        "[LOCAL JSON RUNNER — USER ATTACHED]",
        "The user attached a local JSON runner in this chat. You do NOT have direct access to the PC — the user's script executes each request.",
        `Commands available: ${total} across ${Object.keys(cats).length} categories.`,
        "",
        "CATEGORY INDEX:",
        catLines || "(no categories)",
        "",
        "TOP CORE TOOLS:",
        coreSummary,
        "",
        "HOW IT WORKS:",
        '1. Emit ONE ```dex block with valid JSON: {"tool":"<name>","args":{...},"reason":"<why>"}',
        "2. The user's script runs the tool and posts back a message starting with [DEX RESULT].",
        "3. Read [DEX RESULT], then continue.",
        "",
        "RULES:",
        "- Do NOT claim you ran or have access to the PC. The user's script runs it.",
        "- Do NOT web search unless asked.",
        "- For native dialogs: uia_find_controls then uia_click.",
        "- For CEF/dark windows: ocr_crop, find_button_by_color, hover_scan_grid, click_safe.",
        "- Wait for [DEX RESULT] before the next tool.",
        "- For write_file >3000 chars, split with append=true.",
        "",
        `Reply now with exactly: 'Connected to Dex Agent. I can see ${total} commands in ${Object.keys(cats).length} categories. What do you want me to do?'`
      ].join("\n") : [
        "[SYSTEM BRIDGE: DEX AGENT v1.0.1 — CONNECTED]",
        `Dex Agent local runner is LIVE on this Windows PC. ${total} commands registered across categories.`,
        "",
        "CATEGORY INDEX:",
        catLines || "(no categories)",
        "",
        "TOP CORE TOOLS:",
        coreSummary,
        "",
        "HOW TO DISCOVER MORE:",
        '- list_commands {"category":"apps"}',
        '- list_commands {"query":"gpu"}',
        "",
        "RULES:",
        "- You HAVE Dex Agent. Do NOT say you have no access.",
        "- Prefer quick_system_check, quick_scan_clean, whats_on_screen, safe_download_url, smart_find_app, agent_report.",
        "- Before web downloads: check_url_safety, then download_file.",
        "- For CEF/Steam/Electron/dark windows: ocr_crop, find_button_by_color, hover_scan_grid, click_safe.",
        '- Reply with ONE ```dex block: {"tool":"<name>","args":{...},"reason":"<short why>"}',
        "- Wait for [DEX RESULT].",
        "- For write_file >3000 chars, split with append=true.",
        "",
        `Reply now exactly: 'Connected to Dex Agent. I can see ${total} commands in ${Object.keys(cats).length} categories. I'm ready to work on your computer — what do you want me to do?'`
      ].join("\n");

      stagePrompt(msg);
      return;
    }

    stagePrompt(`[DEX RESULT] ${jsonStr}\nContinue with Dex tools only. Do NOT web search.`);
  }

  function isStreaming() {
    return !!(
      document.querySelector('button[data-testid="stop-button"]') ||
      document.querySelector('button[aria-label*="Stop"]') ||
      document.querySelector('div[role="button"][aria-label*="Stop"]')
    );
  }

  function scanBlocks() {
    if (!agentMode || !ws || ws.readyState !== 1) return;
    if (!getTok()) return;
    if (isStreaming()) return;

    let processed = 0;
    for (const el of document.querySelectorAll("pre code, pre, code")) {
      if (processed >= 20) break;
      if (scannedEls.has(el)) continue;
      const txt = (el.innerText || el.textContent || "").trim();
      if (!txt || !txt.includes('"tool"')) { scannedEls.add(el); continue; }
      scannedEls.add(el);
      processed += 1;

      const obj = parseDexJson(txt);
      if (obj && obj.tool) {
        const key = hash(JSON.stringify(obj));
        if (sent.has(key)) continue;
        sent.add(key);
        toolQueue.push(obj);
      } else if (txt.startsWith("{") && txt.length < 80000) {
        const badKey = hash(txt);
        if (!sent.has(badKey)) {
          sent.add(badKey);
          addFeed("⚠ malformed dex JSON — asking AI to resend", "dex-feed-err");
          stagePrompt('[DEX RESULT] {"ok":false,"error":"bad_json","message":"Your last dex block was invalid JSON. Resend valid single-line JSON with escaped quotes/newlines."}');
        }
      }
    }
    drainQueue();
  }

  let debounceTimer = null;
  function scheduleScan() {
    if (debounceTimer) clearTimeout(debounceTimer);
    debounceTimer = setTimeout(scanBlocks, 250);
  }

  new MutationObserver(scheduleScan).observe(document.body, { childList: true, subtree: true, characterData: true });
};
