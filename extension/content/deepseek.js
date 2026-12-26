// Dex Agent - DeepSeek bridge v0.2 (ProseMirror-safe + auto-loop)
(function () {
  if (document.getElementById("dex-sidebar")) return;

  const DAEMON_URL = "ws://127.0.0.1:8765";

  const sidebar = document.createElement("div");
  sidebar.id = "dex-sidebar";
  sidebar.innerHTML = `
    <div style="display:flex;align-items:center;gap:6px;">
      <span class="dot offline" id="dex-dot"></span>
      <b>DEX AGENT</b>
    </div>
    <div id="dex-status">Offline</div>
    <button id="dex-start" disabled>Start</button>
    <input id="dex-token" placeholder="paste token from CMD" style="width:100%;margin-top:6px;background:#222;color:#eee;border:1px solid #444;padding:4px;font-size:11px;" />
    <div id="dex-hint">Run dexagent.bat to start daemon</div>
    <div id="dex-log" style="margin-top:8px;font-size:11px;color:#9f9;max-height:160px;overflow:auto;"></div>
  `;
  document.body.appendChild(sidebar);

  let ws = null;
  let agentMode = false;
  const logEl = document.getElementById("dex-log");
  const tokenInput = document.getElementById("dex-token");

  function addLog(s) {
    const d = document.createElement("div");
    d.textContent = s;
    logEl.appendChild(d);
    logEl.scrollTop = logEl.scrollHeight;
  }

  chrome.storage.local.get(["dex_token"], (r) => {
    if (r.dex_token) tokenInput.value = r.dex_token;
  });
  tokenInput.addEventListener("input", () => {
    chrome.storage.local.set({ dex_token: tokenInput.value.trim() });
  });

  function getToken() { return (tokenInput.value || "").trim(); }

  function setOnline(online) {
    document.getElementById("dex-dot").className = "dot " + (online ? "online" : "offline");
    document.getElementById("dex-status").textContent = online ? "Online" : "Offline";
    document.getElementById("dex-start").disabled = !online;
    document.getElementById("dex-hint").textContent = online
      ? (getToken() ? "Connected. Token set." : "Connected. Paste token from CMD.")
      : "Run dexagent.bat to start daemon";
  }

  function connectDaemon() {
    if (ws && (ws.readyState === WebSocket.OPEN || ws.readyState === WebSocket.CONNECTING)) return;
    try {
      ws = new WebSocket(DAEMON_URL);
      ws.onopen = () => { setOnline(true); addLog("daemon connected"); };
      ws.onclose = () => { setOnline(false); ws = null; };
      ws.onerror = () => setOnline(false);
      ws.onmessage = (ev) => {
        try {
          const msg = JSON.parse(ev.data);
          if (msg.type === "tool_result") {
            addLog(`result ${msg.ok ? "ok" : "blocked"}: ${msg.error || "done"}`);
            sendIntoChat(`[DEX RESULT] ${JSON.stringify(msg)}`);
          }
        } catch (e) {}
      };
    } catch (e) { setOnline(false); }
  }

  setInterval(connectDaemon, 1500);
  connectDaemon();

  // DeepSeek uses ProseMirror / contenteditable, not always a textarea
  function getEditor() {
    return (
      document.querySelector("textarea") ||
      document.querySelector('div[contenteditable="true"]') ||
      document.querySelector('[role="textbox"]')
    );
  }

  function sendIntoChat(text) {
    const el = getEditor();
    if (!el) { addLog("editor not found"); return; }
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
      const sendBtn = document.querySelector(
        'div[role="button"][aria-label*="Send"], button[aria-label*="Send"], button[type="submit"]'
      );
      if (sendBtn) sendBtn.click();
      else {
        el.dispatchEvent(new KeyboardEvent("keydown", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
        el.dispatchEvent(new KeyboardEvent("keypress", { key: "Enter", code: "Enter", keyCode: 13, which: 13, bubbles: true }));
      }
    }, 300);
  }

  function buildContract() {
    return [
      "[SYSTEM BRIDGE: DEX AGENT]",
      "A local command runner is listening on this PC.",
      "You do NOT execute anything. You ONLY output ONE JSON block to request an action.",
      "Exact format required (do not add extra text after the block):",
      "```dex",
      '{"tool":"ping","args":{}}',
      "```",
      "Rules:",
      "- Output exactly one ```dex block per reply.",
      "- Wait for [DEX RESULT] before next action.",
      "- Never claim you ran a tool; the runner does.",
      "Available tools: ping, read_file, write_file, list_dir, stat_path, scan_junk, delete_folder, run_shell, launch_app, open_url, open_folder.",
      "FIRST ACTION NOW: output ONLY the ```dex ping block."
    ].join("\n");
  }

  document.getElementById("dex-start").addEventListener("click", () => {
    agentMode = !agentMode;
    document.getElementById("dex-start").textContent = agentMode ? "Stop" : "Start";
    addLog(agentMode ? "Agent Mode ON" : "Agent Mode OFF");
    if (agentMode) {
      sendIntoChat(buildContract());
    }
  });

  // Watch EVERY element for JSON with "tool"
  const seen = new WeakSet();
  const observer = new MutationObserver(() => {
    if (!agentMode || !ws || ws.readyState !== WebSocket.OPEN) return;
    const token = getToken();
    if (!token) return;

    document.querySelectorAll("pre, code, div, span").forEach((el) => {
      if (seen.has(el)) return;
      const txt = (el.textContent || "").trim();
      if (!txt || !txt.includes('"tool"') || txt.length > 500) return;
      const cleaned = txt.replace(/^```dex\s*/i, "").replace(/```$/g, "").trim();
      try {
        const obj = JSON.parse(cleaned);
        if (obj && obj.tool) {
          seen.add(el);
          addLog(`-> ${obj.tool}`);
          ws.send(JSON.stringify({
            type: "tool_call",
            id: String(Date.now()),
            token,
            tool: obj.tool,
            args: obj.args || {},
          }));
        }
      } catch (e) {}
    });
  });
  observer.observe(document.body, { childList: true, subtree: true, characterData: true });
})(); 