// Dex Agent v0.4.0 - floating Command Deck + auto-send loop + YES/NO approval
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
  find_app:["🔎","apps",40], launch_app:["🚀","apps",30], launch_steam_game:["🎮","apps",30],
  open_url:["🌐","apps",20], open_folder:["📂","apps",20], list_apps:["📦","apps",100],
  uninstall_app:["🗑️","apps",40], media_control:["🎵","media",20],
  open_in_vscode:["🧩","dev",20], git_status:["🌿","dev",60], git_commit:["✅","dev",50],
  git_push:["⬆️","dev",50], deploy_vercel:["▲","dev",80],
};

window.DEX.initBridge = function () {
  const host = location.hostname;
  const site =
    host.includes("chatgpt") || host.includes("openai") ? "ChatGPT" :
    host.includes("deepseek") ? "DeepSeek" :
    host.includes("claude") ? "Claude" :
    host.includes("gemini") ? "Gemini" : host;

  const old = document.getElementById("dex-deck");
  if (old) old.remove();

  let ws = null;
  let agentMode = false;
  let autoSend = true;
  let busy = false;
  let callsThisTurn = 0;
  let busyTimer = null;
  let lastCommandPrompt = "";
  let lastToolPayload = null;
  let pendingApproval = null;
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

      <div class="dex-row">
        <button id="dex-auto" class="dex-btn" style="flex:1;background:#1f3a2c;border-color:#2ecc71;color:#2ecc71;">Auto-loop: ON</button>
        <button id="dex-send" class="dex-btn" style="flex:1;background:#3b3b52;border-color:#ffb86c;color:#ffb86c;">📨 Send to Chat</button>
        <button id="dex-copy" class="dex-btn" title="Copy prompt">📋</button>
      </div>
      <div id="dex-pending" style="font-size:10px;color:#ffb86c;display:none;">Pending message ready — press Send to Chat</div>

      <div id="dex-approval" style="display:none;border:1px solid #ffb86c;background:#241a0e;padding:8px;border-radius:8px;font-size:11px;color:#ffd7a1;">
        <div id="dex-approval-reason" style="margin-bottom:6px;"></div>
        <code id="dex-approval-cmd" style="display:block;background:#111;padding:4px;border-radius:4px;color:#9f9;word-break:break-all;margin-bottom:6px;"></code>
        <div style="display:flex;gap:6px;">
          <button id="dex-approve-yes" class="dex-btn" style="flex:1;background:#2ecc71;color:#06140c;border-color:#2ecc71;">✔ YES</button>
          <button id="dex-approve-no" class="dex-btn" style="flex:1;background:#e74c3c;color:#fff;border-color:#e74c3c;">✘ NO</button>
        </div>
      </div>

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
  const autoBtn = document.getElementById("dex-auto");
  const sendBtn = document.getElementById("dex-send");
  const copyBtn = document.getElementById("dex-copy");
  const pendingEl = document.getElementById("dex-pending");
  const approvalBox = document.getElementById("dex-approval");
  const approvalReason = document.getElementById("dex-approval-reason");
  const approvalCmd = document.getElementById("dex-approval-cmd");
  const yesBtn = document.getElementById("dex-approve-yes");
  const noBtn = document.getElementById("dex-approve-no");
  const hint = document.getElementById("dex-hint");
  const feed = document.getElementById("dex-feed");

  const hdr = document.getElementById("dex-deck-header");
  let drag = false, ox = 0, oy = 0;
  hdr.addEventListener("mousedown", (e) => {
    if (e.target.tagName === "BUTTON") return;
    drag = true;
    const r = deck.getBoundingClientRect();
    ox = e.clientX - r.left;
    oy = e.clientY - r.top;
    deck.style.right = "auto";
    deck.style.bottom = "auto";
    deck.style.left = r.left + "px";
    deck.style.top = r.top + "px";
  });
  window.addEventListener("mousemove", (e) => {
    if (!drag) return;
    deck.style.left = (e.clientX - ox) + "px";
    deck.style.top = (e.clientY - oy) + "px";
  });
  window.addEventListener("mouseup", () => (drag = false));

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
    if (r.dex_token) {
      tokIn.value = r.dex_token;
      if (ws && ws.readyState === 1) setOnline(true);
    }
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
      ws.onclose = () => {
        setOnline(false);
        ws = null;
        busy = false;
        if (busyTimer) clearTimeout(busyTimer);
      };
      ws.onerror = () => setOnline(false);
      ws.onmessage = (ev) => {
        try {
          const m = JSON.parse(ev.data);
          if (m.type === "tool_result" && m.error === "bad_token") {
            addFeed("✗ token changed — paste new token from CMD", "dex-feed-err");
            chrome.storage.local.remove(["dex_token"]);
            tokIn.value = "";
            setOnline(true);
            busy = false;
            stagePrompt(defaultContract());
            return;
          }
          if (m.type === "tool_result") onResult(m);
        } catch (e) {
          addFeed("bad ws msg", "dex-feed-err");
        }
      };
    } catch (e) {
      setOnline(false);
    }
  }
  setInterval(connect, 1500);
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
    if (!el) {
      addFeed("editor not found — click chat box", "dex-feed-err");
      return false;
    }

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
    sel.removeAllRanges();
    sel.addRange(range);

    const dt = new DataTransfer();
    dt.setData("text/plain", text);
    const pasteEvt = new ClipboardEvent("paste", {
      bubbles: true,
      cancelable: true,
      clipboardData: dt,
    });
    el.dispatchEvent(pasteEvt);

    setTimeout(() => {
      if (!el.innerText || !el.innerText.includes(text.slice(0, 15))) {
        document.execCommand("insertText", false, text);
        el.dispatchEvent(new InputEvent("input", { bubbles: true, data: text, inputType: "insertText" }));
      }
    }, 80);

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
      if (sb && !sb.disabled) {
        sb.click();
        return true;
      }
      return false;
    };

    if (tryClick()) return true;

    let tries = 0;
    const iv = setInterval(() => {
      tries += 1;
      if (tryClick() || tries >= 10) {
        clearInterval(iv);
        if (tries >= 10) {
          el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true, cancelable: true }));
        }
      }
    }, 150);

    return true;
  }

  function defaultContract() {
    return [
      "[SYSTEM BRIDGE: DEX AGENT v0.4]",
      "A local Windows command runner is attached. You do NOT execute anything yourself.",
      "To call a tool, output ONE block:",
      "```dex",
      '{"tool":"list_commands","args":{},"reason":"discover commands"}',
      "```",
      "Wait for [DEX RESULT]. Then reply with: Connected to Dex Agent. I'm ready to work on your computer."
    ].join("\n");
  }

  function stagePrompt(text) {
    lastCommandPrompt = text;
    putIntoBox(text);

    if (autoSend) {
      setTimeout(() => {
        const ok = clickPageSend();
        pendingEl.style.display = "none";
        sendBtn.style.background = "#3b3b52";
        sendBtn.style.color = "#ffb86c";
        addFeed(ok ? "📨 auto-sent to chat" : "auto-send failed — press 📨", ok ? "dex-feed-ok" : "dex-feed-err");
      }, 450);
      return;
    }

    pendingEl.style.display = "block";
    pendingEl.textContent = "Pending message ready — press 📨 Send to Chat";
    sendBtn.style.background = "#ffb86c";
    sendBtn.style.color = "#1a1a24";
    addFeed("📝 prompt placed in chat box — click 📨 Send to Chat", "dex-feed-dry");
  }

  autoBtn.addEventListener("click", () => {
    autoSend = !autoSend;
    autoBtn.textContent = autoSend ? "Auto-loop: ON" : "Auto-loop: OFF";
    autoBtn.style.background = autoSend ? "#1f3a2c" : "#3b2a1f";
    autoBtn.style.borderColor = autoSend ? "#2ecc71" : "#ffb86c";
    autoBtn.style.color = autoSend ? "#2ecc71" : "#ffb86c";
    addFeed(autoSend ? "Auto-loop ON" : "Auto-loop OFF (manual Send)", "dex-feed-ok");
  });

  sendBtn.addEventListener("click", () => {
    let text = lastCommandPrompt || defaultContract();
    lastCommandPrompt = text;
    putIntoBox(text);
    setTimeout(() => {
      const ok = clickPageSend();
      pendingEl.style.display = "none";
      sendBtn.style.background = "#3b3b52";
      sendBtn.style.color = "#ffb86c";
      addFeed(ok ? "📨 sent to chat" : "send failed", ok ? "dex-feed-ok" : "dex-feed-err");
    }, 650);
  });

  copyBtn.addEventListener("click", () => {
    const text = lastCommandPrompt || defaultContract();
    navigator.clipboard.writeText(text).then(() => addFeed("copied prompt", "dex-feed-ok"));
  });

  yesBtn.addEventListener("click", () => {
    if (!pendingApproval) return;
    const m = pendingApproval;
    pendingApproval = null;
    approvalBox.style.display = "none";
    busy = true;
    addFeed("✔ approved by user — running...", "dex-feed-ok");

    const payload = lastToolPayload || { tool: m.tool, args: {} };
    ws.send(JSON.stringify({
      type: "approve",
      id: String(Date.now()),
      token: getTok(),
      tool: payload.tool,
      args: payload.args || {},
    }));

    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => {
      busy = false;
      addFeed("timeout waiting result", "dex-feed-err");
    }, 30000);
  });

  noBtn.addEventListener("click", () => {
    pendingApproval = null;
    approvalBox.style.display = "none";
    addFeed("✘ denied by user", "dex-feed-err");
    stagePrompt(`[DEX RESULT] {"ok":false,"error":"user_denied","message":"User clicked NO on approval"}\nDo NOT retry this command. Ask the user what to do next.`);
  });

  btn.addEventListener("click", () => {
    agentMode = !agentMode;
    btn.textContent = agentMode ? "Stop" : "Start";
    btn.className = "dex-btn " + (agentMode ? "stop" : "primary");
    addFeed(agentMode ? "Agent Mode ON" : "Agent Mode OFF", "dex-feed-ok");

    if (agentMode) {
      callsThisTurn = 0;
      sent.clear();

      if (!ws || ws.readyState !== 1) {
        addFeed("ws not ready", "dex-feed-err");
        stagePrompt(defaultContract());
        return;
      }
      const token = getTok();
      if (!token) {
        addFeed("no token set", "dex-feed-err");
        stagePrompt(defaultContract());
        return;
      }

      addFeed("📜 -> list_commands (auto)", "");
      busy = true;
      ws.send(JSON.stringify({
        type: "tool_call",
        id: "start-" + Date.now(),
        token,
        tool: "list_commands",
        args: {},
        reason: "auto handshake on Start",
      }));

      setTimeout(() => {
        if (busy) {
          addFeed("no reply from daemon — fallback prompt staged", "dex-feed-err");
          busy = false;
          stagePrompt(defaultContract());
        }
      }, 3000);
    }
  });

  deck.querySelectorAll(".dex-quick button").forEach((b) => {
    b.addEventListener("click", () => {
      if (!agentMode) {
        addFeed("start agent first", "dex-feed-err");
        return;
      }
      callsThisTurn = 0;
      stagePrompt(b.dataset.p);
    });
  });

  function hash(s) {
    let h = 0;
    for (let i = 0; i < s.length; i++) h = ((h << 5) - h + s.charCodeAt(i)) | 0;
    return String(h);
  }

  function sendTool(obj) {
    const token = getTok();
    if (!token) { addFeed("no token set", "dex-feed-err"); busy = false; return; }
    const meta = META[obj.tool] || ["🔧", "core", 40];
    addFeed(`${meta[0]} -> ${obj.tool}`, "");

    if (!ws || ws.readyState !== 1) {
      addFeed("ws closed, retrying...", "dex-feed-err");
      busy = false;
      return;
    }

    lastToolPayload = { tool: obj.tool, args: obj.args || {} };

    ws.send(JSON.stringify({
      type: "tool_call",
      id: String(Date.now()),
      token,
      tool: obj.tool,
      args: obj.args || {},
      reason: obj.reason || "",
    }));

    if (busyTimer) clearTimeout(busyTimer);
    busyTimer = setTimeout(() => {
      busy = false;
      addFeed("timeout waiting result", "dex-feed-err");
    }, 30000);
  }

  function onResult(m) {
    busy = false;
    if (busyTimer) clearTimeout(busyTimer);

    const meta = META[m.tool] || ["🔧", "core", 40];
    const est = meta[2] + Math.ceil(JSON.stringify(m).length / 4);
    stats.tokens += est;
    stats.cmds += 1;

    if (m.needs_approval) {
      addFeed(`⚠ approval needed: ${m.reason || "allow?"}`, "dex-feed-dry");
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
      stagePrompt(`[DEX RESULT] ${JSON.stringify(m)}\nIf the command failed or was blocked, fix args or use launch_app / open_folder instead of run_shell. Do NOT web search.`);
      return;
    }

    if (m.tool === "list_commands" && m.data && m.data.count) {
      addFeed(`✓ ${m.data.count} commands loaded (~${est} tok)`, "dex-feed-ok");
      const cmds = m.data.commands || [];
      const summary = cmds.map((c) => `- ${c.name}: ${c.description || ""}`).join("\n");

      const msg = [
        "[SYSTEM BRIDGE: DEX AGENT v0.4 — CONNECTED]",
        `Dex Agent local runner is LIVE on this Windows PC. ${cmds.length} commands available:`,
        summary,
        "",
        "RULES:",
        "- You HAVE Dex Agent. Do NOT say you have no access.",
        "- Do NOT web search unless the user explicitly asks.",
        "- To run a command, reply with ONE ```dex block:",
        "```dex",
        '{"tool":"<name>","args":{...},"reason":"<short why>"}',
        "```",
        "- Wait for [DEX RESULT] before next tool.",
        "- Max 15 tool calls per request.",
        "",
        `Reply now with exactly: 'Connected to Dex Agent. I can see ${cmds.length} commands. I'm ready to work on your computer — what do you want me to do?'`
      ].join("\n");

      refresh();
      stagePrompt(msg);
      return;
    }

    addFeed(`✓ result ok (~${est} tok)`, "dex-feed-ok");
    refresh();
    stagePrompt(`[DEX RESULT] ${JSON.stringify(m)}\nContinue with Dex tools only. Do NOT web search.`);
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