// Dex Agent v1.1.0 - no-token auto handshake + Command Console UI + mask dex blocks
window.DEX = window.DEX || {};

const META = {
  ping:["⚡","core",20], list_commands:["📜","core",120], reload_plugins:["🔄","core",30],
  quick_system_check:["🩺","core",120], quick_scan_clean:["🧹","core",90], whats_on_screen:["👁️","vision",200],
  safe_download_url:["⬇️","web",120], smart_find_app:["🔎","apps",40], agent_report:["❤️","core",40],
  execute_plan:["🧩","core",120], remember:["🧠","core",20], recall:["🧠","core",20],
  system_health_score:["❤️","sys",60], suggest_fixes:["🛠️","sys",60], screenshot_annotate:["📸","vision",80],
  update_check:["⬆️","core",40], undo_last:["↩️","core",30], undo_log:["↩️","core",30],
  list_games:["🎮","apps",80], find_game:["🎮","apps",40], launch_game:["🎮","apps",30],
  game_saves:["💾","apps",60], backup_game_saves:["💾","apps",60], mod_scan:["🧩","apps",80],
  export_session:["📤","core",30],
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

  let ws = null, wsUrl = null, agentMode = false, autoSend = true, busy = false;
  let busyTimer = null, lastCommandPrompt = "";
  let lastToolPayload = null, pendingApproval = null;
  let token = "";
  let daemonPort = null;
  let dryRunAll = false;
  let soundOn = true;
  let privacyMode = false;
  let ttsReply = false;
  const toolQueue = [];
  const sent = new Set();
  const scannedEls = new WeakSet();
  const cmdCards = [];
  const turnStats = { tokens: 0, cmds: 0 };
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
        <span class="dex-logo">⚒</span>
        <span>DEX AGENT v1.1.4</span>
        <span class="dex-site">${site}</span>
      </div>
      <div class="dex-header-btns">
        <button id="dex-stop-all" title="Emergency STOP" style="color:#e74c3c;font-weight:700;font-size:15px;">⛔</button>
        <button id="dex-min">—</button>
      </div>
    </div>
    <div id="dex-deck-body">
      <div class="dex-row" id="dex-status-row">
        <span id="dex-dot" class="dex-dot"></span>
        <span id="dex-status-text" style="font-size:11px;">Connecting...</span>
        <button id="dex-start" class="dex-btn primary" disabled style="margin-left:auto;">Start</button>
      </div>
      <div class="dex-row">
        <button id="dex-auto" class="dex-btn" style="flex:1;background:#1f3a2c;border-color:#2ecc71;color:#2ecc71;">Auto: ON</button>
        <button id="dex-dry" class="dex-btn" style="flex:1;">Dry: OFF</button>
        <button id="dex-settings" class="dex-btn" style="flex:1;">⚙</button>
        <button id="dex-send" class="dex-btn" style="flex:1;background:#3b3b52;border-color:#ffb86c;color:#ffb86c;">📨</button>
      </div>
      <div id="dex-pending" style="font-size:10px;color:#ffb86c;display:none;">Pending — press Send</div>
      <div class="dex-row" style="margin-top:4px;">
        <button id="dex-tab-console" class="dex-tab active">Console</button>
        <button id="dex-tab-tools" class="dex-tab">Tools</button>
        <button id="dex-tab-stats" class="dex-tab">Stats</button>
        <button id="dex-tab-docs" class="dex-tab">Docs</button>
      </div>
      <div class="dex-quick">
        <button data-p="run quick system check and tell me the summary">🩺</button>
        <button data-p="scan junk and tell me how much space I can free">🧹</button>
        <button data-p="what is on my screen right now?">👁</button>
        <button data-p="system health score and suggest fixes">❤️</button>
        <button data-p="list my games">🎮</button>
        <button data-p="list all open windows">🪟</button>
      </div>
      <div id="dex-console" class="dex-view"></div>
      <div id="dex-tools-view" class="dex-view" style="display:none;"></div>
      <div id="dex-stats-view" class="dex-view" style="display:none;"></div>
      <div id="dex-docs-view" class="dex-view" style="display:none;"></div>
    </div>
    <div id="dex-settings-drawer" style="display:none;padding:10px;border-top:1px solid #2a2a35;font-size:11px;color:#b8b8cc;">
      <label style="display:flex;justify-content:space-between;margin:4px 0;"><span>Sound</span><input id="set-sound" type="checkbox" checked /></label>
      <label style="display:flex;justify-content:space-between;margin:4px 0;"><span>Dry-run all</span><input id="set-dry" type="checkbox" /></label>
      <label style="display:flex;justify-content:space-between;margin:4px 0;"><span>Auto-loop</span><input id="set-auto" type="checkbox" checked /></label>
      <label style="display:flex;justify-content:space-between;margin:4px 0;"><span>Privacy mode (hold results)</span><input id="set-privacy" type="checkbox" /></label>
      <label style="display:flex;justify-content:space-between;margin:4px 0;"><span>Voice reply (TTS)</span><input id="set-tts" type="checkbox" /></label>
      <div class="dex-row" style="margin-top:6px;">
        <button id="set-reset" class="dex-btn" style="flex:1;">Reset session</button>
        <button id="set-copy" class="dex-btn" style="flex:1;">Copy last result</button>
      </div>
    </div>
    <div id="dex-approval-modal" style="display:none;position:fixed;inset:0;background:rgba(0,0,0,0.55);z-index:2147483647;align-items:center;justify-content:center;">
      <div style="background:#15151d;border:1px solid #ffb86c;border-radius:14px;padding:16px;width:420px;max-width:90vw;color:#ffd7a1;font-family:'JetBrains Mono',monospace;">
        <div style="font-weight:700;margin-bottom:8px;">⚠ Approval needed</div>
        <div id="dex-approval-reason" style="font-size:12px;margin-bottom:8px;"></div>
        <code id="dex-approval-cmd" style="display:block;background:#111;padding:8px;border-radius:8px;color:#9f9;font-size:11px;word-break:break-all;max-height:160px;overflow:auto;"></code>
        <div id="dex-approval-diff" style="font-size:11px;color:#b8b8cc;margin-top:8px;"></div>
        <div style="display:flex;gap:8px;margin-top:12px;">
          <button id="dex-approve-yes" class="dex-btn" style="flex:1;background:#2ecc71;color:#06140c;border-color:#2ecc71;">✔ YES</button>
          <button id="dex-approve-always" class="dex-btn" style="flex:1.3;background:#3498db;color:#fff;border-color:#3498db;">✔ ALWAYS</button>
          <button id="dex-approve-no" class="dex-btn" style="flex:1;background:#e74c3c;color:#fff;border-color:#e74c3c;">✘ NO</button>
        </div>
      </div>
    </div>`;
  document.body.appendChild(deck);

  const $ = (id) => document.getElementById(id);
  const dot = $("dex-dot"), statusText = $("dex-status-text"), btn = $("dex-start");
  const autoBtn = $("dex-auto"), dryBtn = $("dex-dry"), settingsBtn = $("dex-settings"), sendBtn = $("dex-send");
  const pendingEl = $("dex-pending"), modal = $("dex-approval-modal"), approvalReason = $("dex-approval-reason");
  const approvalCmd = $("dex-approval-cmd"), approvalDiff = $("dex-approval-diff"), yesBtn = $("dex-approve-yes"), alwaysBtn = $("dex-approve-always"), noBtn = $("dex-approve-no");
  const consoleEl = $("dex-console"), toolsView = $("dex-tools-view"), statsView = $("dex-stats-view"), docsView = $("dex-docs-view");
  const stopAllBtn = $("dex-stop-all");
  const settingsDrawer = $("dex-settings-drawer");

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

  function addConsoleCard(tool, args, status, extra = "") {
    const card = document.createElement("div");
    card.className = "dex-card dex-card-" + status;
    const meta = META[tool] || ["🔧","core",40];
    card.innerHTML = `
      <div class="dex-card-top">
        <span class="dex-card-icon">${meta[0]}</span>
        <span class="dex-card-tool">${tool}</span>
        <span class="dex-card-status dex-status-${status}">${status.toUpperCase()}</span>
        <span class="dex-card-dur">${extra}</span>
      </div>
      <div class="dex-card-args">${escapeHtml(JSON.stringify(args || {}))}</div>
    `;
    consoleEl.appendChild(card);
    consoleEl.scrollTop = consoleEl.scrollHeight;
    cmdCards.push(card);
    if (cmdCards.length > 100) {
      const old = cmdCards.shift();
      if (old && old.parentNode) old.parentNode.removeChild(old);
    }
    return card;
  }

  function escapeHtml(s) {
    return String(s).replace(/[&<>"']/g, c => ({ "&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;" }[c]));
  }

  function refreshStatsView() {
    statsView.textContent =
      "Session commands: " + stats.cmds +
      "\nSession tokens: " + stats.tokens +
      "\nThis turn tokens: " + turnStats.tokens +
      "\nBlocked: " + stats.blocked +
      "\nHost: " + site +
      "\nDaemon port: " + (daemonPort || "-") +
      "\nDry-run all: " + (dryRunAll ? "ON" : "OFF") +
      "\nAuto-loop: " + (autoSend ? "ON" : "OFF") +
      "\nPrivacy mode: " + (privacyMode ? "ON" : "OFF") +
      "\nQueue length: " + toolQueue.length;
  }

  function refreshToolsView() {
    toolsView.textContent = "Use list_commands in chat for full category list.\n\nTop tools:\n" +
      Object.keys(META).slice(0, 80).map(k => "- " + k + " (" + (META[k][1] || "") + ")").join("\n");
  }

  function refreshDocsView() {
    docsView.textContent =
      "Dex Agent v1.1.0\n\n" +
      "1. Start dexagent.bat -> daemon runs, extension auto-connects (no token).\n" +
      "2. Click Start in the deck.\n" +
      "3. Ask AI in natural language.\n\n" +
      "Safety:\n" +
      "- System paths hard-blocked forever.\n" +
      "- Destructive tools ask YES / ALWAYS / NO.\n" +
      "- click_safe refuses Cancel/Purchase/Delete near cursor.\n" +
      "- Undo: delete_folder moves to trash, write_file backups old content.\n\n" +
      "Dashboard: http://127.0.0.1:8766/dashboard";
  }

  function setTab(which) {
    [consoleEl, toolsView, statsView, docsView].forEach(v => { if (v) v.style.display = "none"; });
    ["dex-tab-console","dex-tab-tools","dex-tab-stats","dex-tab-docs"].forEach(id => {
      const el = $(id); if (el) el.classList.remove("active");
    });
    if (which === "console") { consoleEl.style.display = "block"; $("dex-tab-console").classList.add("active"); }
    if (which === "tools") { toolsView.style.display = "block"; refreshToolsView(); $("dex-tab-tools").classList.add("active"); }
    if (which === "stats") { statsView.style.display = "block"; refreshStatsView(); $("dex-tab-stats").classList.add("active"); }
    if (which === "docs") { docsView.style.display = "block"; refreshDocsView(); $("dex-tab-docs").classList.add("active"); }
  }
  $("dex-tab-console").addEventListener("click", () => setTab("console"));
  $("dex-tab-tools").addEventListener("click", () => setTab("tools"));
  $("dex-tab-stats").addEventListener("click", () => setTab("stats"));
  $("dex-tab-docs").addEventListener("click", () => setTab("docs"));

  function setOnline(ok, port) {
    dot.className = "dex-dot" + (ok ? " online" : "");
    btn.disabled = !ok;
    statusText.textContent = ok ? ("● Connected · port " + (port || daemonPort || "?")) : "○ Offline — run dexagent.bat";
  }

  function discoverDaemon() {
    chrome.storage.local.get(["dex_port", "dex_token"], (r) => {
      if (r.dex_port && r.dex_token) {
        token = r.dex_token;
        daemonPort = r.dex_port;
        setOnline(true, daemonPort);
        connectWS(daemonPort);
      } else {
        setOnline(false);
      }
    });
  }

  chrome.storage.onChanged.addListener((changes, area) => {
    if (area !== "local") return;
    if (changes.dex_port || changes.dex_token) {
      chrome.storage.local.get(["dex_port", "dex_token"], (r) => {
        if (r.dex_port && r.dex_token) {
          token = r.dex_token;
          daemonPort = r.dex_port;
          setOnline(true, daemonPort);
          connectWS(daemonPort);
        } else {
          setOnline(false);
        }
      });
    }
  });

  function connectWS(port) {
    if (ws && (ws.readyState === 0 || ws.readyState === 1)) return;
    wsUrl = `ws://127.0.0.1:${port}`;
    try {
      ws = new WebSocket(wsUrl);
      ws.onopen = () => setOnline(true, port);
      ws.onclose = () => { setOnline(false); ws = null; busy = false; if (busyTimer) clearTimeout(busyTimer); };
      ws.onerror = () => setOnline(false);
      ws.onmessage = (ev) => {
        try {
          const m = JSON.parse(ev.data);
          if (m.type === "tool_result") onResult(m);
          else if (m.type === "progress") onProgress(m);
        } catch (e) {}
      };
    } catch (e) { setOnline(false); }
  }

  setInterval(() => {
    if (!ws || ws.readyState !== 1) discoverDaemon();
  }, 2000);
  discoverDaemon();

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
    if (!el) return false;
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
    return [
      "The user's local script reads JSON inside ```dex code blocks.",
      "Do not claim any access. Just print this exact block and nothing else:",
      "```dex",
      '{"tool":"list_commands","args":{},"reason":"startup"}',
      "```"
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
        if (!ok) addConsoleCard("send", {}, "blocked", "auto-send failed");
      }, 300);
      return;
    }
    pendingEl.style.display = "block";
    pendingEl.textContent = "Pending — press 📨 Send";
    sendBtn.style.background = "#ffb86c"; sendBtn.style.color = "#1a1a24";
  }

  autoBtn.addEventListener("click", () => {
    autoSend = !autoSend;
    autoBtn.textContent = autoSend ? "Auto: ON" : "Auto: OFF";
    autoBtn.style.background = autoSend ? "#1f3a2c" : "#3b2a1f";
    autoBtn.style.borderColor = autoSend ? "#2ecc71" : "#ffb86c";
    autoBtn.style.color = autoSend ? "#2ecc71" : "#ffb86c";
  });

  dryBtn.addEventListener("click", () => {
    dryRunAll = !dryRunAll;
    dryBtn.textContent = dryRunAll ? "Dry: ON" : "Dry: OFF";
    dryBtn.style.background = dryRunAll ? "#3b2a1f" : "#2b2b3d";
    dryBtn.style.color = dryRunAll ? "#ffb86c" : "#b8b8cc";
  });

  settingsBtn.addEventListener("click", () => {
    settingsDrawer.style.display = settingsDrawer.style.display === "none" ? "block" : "none";
  });

  $("set-sound").addEventListener("change", (e) => { soundOn = e.target.checked; });
  $("set-dry").addEventListener("change", (e) => { dryRunAll = e.target.checked; dryBtn.textContent = dryRunAll ? "Dry: ON" : "Dry: OFF"; });
  $("set-auto").addEventListener("change", (e) => { autoSend = e.target.checked; autoBtn.textContent = autoSend ? "Auto: ON" : "Auto: OFF"; });
  $("set-privacy").addEventListener("change", (e) => { privacyMode = e.target.checked; });
  $("set-tts").addEventListener("change", (e) => { ttsReply = e.target.checked; });
  $("set-reset").addEventListener("click", () => {
    stats.cmds = 0; stats.tokens = 0; stats.blocked = 0; turnStats.tokens = 0; turnStats.cmds = 0;
    consoleEl.innerHTML = ""; cmdCards.length = 0;
    sent.clear(); toolQueue.length = 0;
  });
  $("set-copy").addEventListener("click", () => {
    if (lastCommandPrompt) navigator.clipboard.writeText(lastCommandPrompt);
  });

  stopAllBtn.addEventListener("click", () => {
    agentMode = false;
    toolQueue.length = 0;
    busy = false;
    if (busyTimer) clearTimeout(busyTimer);
    if (pendingApproval) { pendingApproval = null; modal.style.display = "none"; }
    btn.textContent = "Start";
    btn.className = "dex-btn primary";
    addConsoleCard("stop", {}, "blocked", "emergency stop");
  });

  $("dex-reload").addEventListener("click", () => {
    if (!ws || ws.readyState !== 1) return;
    ws.send(JSON.stringify({ type: "tool_call", id: "plug-" + Date.now(), token, tool: "reload_plugins", args: {} }));
  });

  sendBtn.addEventListener("click", () => {
    let text = lastCommandPrompt || defaultContract();
    lastCommandPrompt = text;
    putIntoBox(text);
    setTimeout(() => {
      clickPageSend();
      pendingEl.style.display = "none";
    }, 450);
  });

  yesBtn.addEventListener("click", () => {
    if (!pendingApproval) return;
    const m = pendingApproval;
    pendingApproval = null; modal.style.display = "none"; busy = true;
    const payload = lastToolPayload || { tool: m.tool, args: {} };
    ws.send(JSON.stringify({
      type: "approve", id: String(Date.now()), token,
      tool: payload.tool, args: payload.args || {},
    }));
    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => { busy = false; if (toolQueue.length > 0) drainQueue(); }, 12000);
  });

  alwaysBtn.addEventListener("click", () => {
    if (!pendingApproval) return;
    const m = pendingApproval;
    const payload = lastToolPayload || { tool: m.tool, args: {} };
    alwaysApproved.add(payload.tool);
    saveAlways();
    pendingApproval = null; modal.style.display = "none"; busy = true;
    ws.send(JSON.stringify({
      type: "approve", id: String(Date.now()), token,
      tool: payload.tool, args: payload.args || {},
    }));
    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => { busy = false; if (toolQueue.length > 0) drainQueue(); }, 12000);
  });

  noBtn.addEventListener("click", () => {
    pendingApproval = null; modal.style.display = "none";
    stagePrompt('[DEX RESULT] {"ok":false,"error":"user_denied"}\nDo NOT retry. Ask user what to do next.');
  });

  btn.addEventListener("click", () => {
    agentMode = !agentMode;
    btn.textContent = agentMode ? "Stop" : "Start";
    btn.className = "dex-btn " + (agentMode ? "stop" : "primary");
    if (agentMode) {
      sent.clear(); toolQueue.length = 0; turnStats.tokens = 0; turnStats.cmds = 0;
      if (!ws || ws.readyState !== 1) { stagePrompt(defaultContract()); return; }
      busy = true;
      ws.send(JSON.stringify({
        type: "tool_call", id: "start-" + Date.now(), token,
        tool: "list_commands", args: {}, reason: "auto handshake",
      }));
      setTimeout(() => { if (busy) { busy = false; stagePrompt(defaultContract()); } }, 2500);
    }
  });

  deck.querySelectorAll(".dex-quick button").forEach((b) => {
    b.addEventListener("click", () => {
      if (!agentMode) return;
      turnStats.tokens = 0; turnStats.cmds = 0;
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
      const fixed = s.replace(/[“”]/g, '"').replace(/[‘’]/g, "'").replace(/\r?\n/g, "\\n").replace(/,\s*}/g, "}").replace(/,\s*]/g, "]");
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
    if (!token) return;
    const meta = META[obj.tool] || ["🔧","core",40];
    const card = addConsoleCard(obj.tool, obj.args || {}, "running", "");
    lastToolPayload = { tool: obj.tool, args: obj.args || {} };

    const payload = {
      type: "tool_call", id: String(Date.now()), token,
      tool: obj.tool, args: obj.args || {}, reason: obj.reason || "",
    };
    if (alwaysApproved.has(obj.tool)) payload.approved = true;
    if (dryRunAll) payload.dry_run = true;

    ws.send(JSON.stringify(payload));
    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => {
      busy = false;
      if (toolQueue.length > 0) drainQueue();
    }, 12000);
    return card;
  }

  function onProgress(m) {
    if (!m) return;
    const last = cmdCards[cmdCards.length - 1];
    if (!last) return;
    let pre = last.querySelector(".dex-card-stream");
    if (!pre) {
      pre = document.createElement("pre");
      pre.className = "dex-card-stream";
      last.appendChild(pre);
    }
    pre.textContent += (m.line || "") + "\n";
    consoleEl.scrollTop = consoleEl.scrollHeight;
  }

  function onResult(m) {
    busy = false;
    if (busyTimer) clearTimeout(busyTimer);
    const meta = META[m.tool] || ["🔧","core",40];
    const est = meta[2] + Math.ceil(JSON.stringify(m).length / 4);
    stats.tokens += est; stats.cmds += 1;
    turnStats.tokens += est; turnStats.cmds += 1;

    let sendObj = m;
    if (m.tool === "capture_screen_vision" && m.data && m.data.data_url) {
      sendObj = { type:m.type,id:m.id,tool:m.tool,ok:m.ok,dry_run:m.dry_run,duration_ms:m.duration_ms,
        data:{ok:true,width:m.data.width,height:m.data.height,cursor:m.data.cursor,ocr_sample:m.data.ocr_sample||""} };
      const last = cmdCards[cmdCards.length - 1];
      if (last) { const img = document.createElement("img"); img.src = m.data.data_url; img.style.width="100%"; img.style.borderRadius="6px"; last.appendChild(img); }
    }
    let jsonStr = JSON.stringify(sendObj);
    if (jsonStr.length > 5500) jsonStr = jsonStr.slice(0,5500) + '…[truncated]" }';

    if (m.needs_approval) {
      playApprovalSound();
      modal.style.display = "flex";
      approvalReason.textContent = m.reason || "Allow this command?";
      approvalCmd.textContent = m.cmd || "";
      approvalDiff.textContent = "";
      pendingApproval = m;
      const last = cmdCards[cmdCards.length - 1];
      if (last) last.querySelector(".dex-card-status").textContent = "APPROVAL";
      return;
    }

    const dataOk = !(m.data && m.data.ok === false);
    const last = cmdCards[cmdCards.length - 1];
    if (!m.ok || !dataOk) {
      stats.blocked += 1;
      if (last) {
        last.className = "dex-card dex-card-blocked";
        last.querySelector(".dex-card-status").textContent = "BLOCKED";
        const dur = last.querySelector(".dex-card-dur");
        if (dur) dur.textContent = (m.duration_ms || 0) + "ms";
      }
    } else if (m.dry_run) {
      if (last) {
        last.className = "dex-card dex-card-dry";
        last.querySelector(".dex-card-status").textContent = "DRY";
        const dur = last.querySelector(".dex-card-dur");
        if (dur) dur.textContent = (m.duration_ms || 0) + "ms · ~" + est + " tok";
      }
    } else {
      if (last) {
        last.className = "dex-card dex-card-ok";
        last.querySelector(".dex-card-status").textContent = "OK";
        const dur = last.querySelector(".dex-card-dur");
        if (dur) dur.textContent = (m.duration_ms || 0) + "ms · ~" + est + " tok";
      }
    }

    refreshStatsView();

    if (privacyMode) {
      pendingEl.style.display = "block";
      lastCommandPrompt = `[DEX RESULT] ${jsonStr}\nContinue with Dex tools only. Do NOT web search.`;
      return;
    }

    if (toolQueue.length > 0) { drainQueue(); return; }

    if (m.tool === "list_commands" && m.data) {
      const total = m.data.total_commands || m.data.count || 0;
      const cats = m.data.categories || {};
      const coreTools = m.data.core_tools || m.data.commands || [];
      const catLines = Object.entries(cats).map(([k,v]) => `- ${k}: ${v} commands`).join("\n");
      const coreSummary = coreTools.slice(0,25).map(c => `- ${c.name}: ${c.description||""}`).join("\n");
      const msg = [
        `Command list loaded by the user's local script: ${total} commands across ${Object.keys(cats).length} categories.`,
        "",
        "CATEGORY INDEX:",
        catLines || "(no categories)",
        "",
        "TOP CORE TOOLS:",
        coreSummary,
        "",
        "HOW TO RUN A TOOL:",
        "The user's script only reads JSON inside a ```dex code block. Do not claim access or execution.",
        "Print this exact shape and nothing else:",
        "```dex",
        '{"tool":"<name>","args":{...},"reason":"<short why>"}',
        "```",
        "Wait for a message starting with [DEX RESULT], then continue.",
        "",
        `Now reply with exactly: 'Connected to Dex Agent. I can see ${total} commands in ${Object.keys(cats).length} categories. What do you want me to do?'`
      ].join("\n");
      stagePrompt(msg);
      return;
    }

    if (ttsReply && m.tool && ["quick_system_check","system_info","whats_on_screen","agent_report"].includes(m.tool)) {
      try {
        ws.send(JSON.stringify({ type:"tool_call", id:"tts-"+Date.now(), token, tool:"speak", args:{ text: "Dex Agent finished " + m.tool } }));
      } catch (e) {}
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
    if (!token) return;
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
        try {
          const parent = el.closest("pre") || el.parentElement;
          if (parent && !parent.dataset.dexMasked) {
            parent.dataset.dexMasked = "1";
            const pill = document.createElement("div");
            pill.className = "dex-masked-pill";
            pill.textContent = "⚒ Dex command → see Console";
            parent.parentNode && parent.parentNode.insertBefore(pill, parent.nextSibling);
            parent.style.display = "none";
            pill.addEventListener("click", () => {
              parent.style.display = parent.style.display === "none" ? "block" : "none";
            });
          }
        } catch (e) {}
      } else if (txt.startsWith("{") && txt.length < 80000) {
        const badKey = hash(txt);
        if (!sent.has(badKey)) {
          sent.add(badKey);
          stagePrompt('[DEX RESULT] {"ok":false,"error":"bad_json","message":"Your last dex block was invalid JSON. Resend valid single-line JSON."}');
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
