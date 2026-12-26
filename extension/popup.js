// Dex Agent v0.9.0 popup
const DAEMON_URL = "ws://127.0.0.1:8765";

function setStatus(online, text) {
  document.getElementById("dot").className = "dot" + (online ? " online" : "");
  document.getElementById("status").textContent = text;
}

chrome.storage.local.get(["dex_token"], (r) => {
  if (r.dex_token) document.getElementById("token").value = r.dex_token;
});

document.getElementById("save").addEventListener("click", () => {
  const v = document.getElementById("token").value.trim();
  chrome.storage.local.set({ dex_token: v }, () => {
    setStatus(true, "Token saved ✓");
  });
});

document.getElementById("copy").addEventListener("click", () => {
  const v = document.getElementById("token").value.trim();
  if (!v) return;
  navigator.clipboard.writeText(v).then(() => setStatus(true, "Token copied ✓"));
});

document.getElementById("reload").addEventListener("click", () => {
  const v = document.getElementById("token").value.trim();
  const ws = new WebSocket(DAEMON_URL);
  ws.onopen = () => {
    ws.send(JSON.stringify({ type: "tool_call", id: "popup-" + Date.now(), token: v, tool: "reload_plugins", args: {} }));
    setStatus(true, "reload_plugins sent");
    setTimeout(() => ws.close(), 1000);
  };
  ws.onerror = () => setStatus(false, "daemon not running");
});

document.getElementById("openHosts").addEventListener("click", () => {
  ["https://chat.deepseek.com/", "https://chatgpt.com/", "https://claude.ai/", "https://gemini.google.com/"].forEach(u => {
    chrome.tabs.create({ url: u });
  });
});

function checkDaemon() {
  try {
    const ws = new WebSocket(DAEMON_URL);
    ws.onopen = () => {
      const v = document.getElementById("token").value.trim();
      ws.send(JSON.stringify({ type: "ping" }));
      setStatus(true, "daemon online ✓");
      ws.close();
    };
    ws.onerror = () => setStatus(false, "daemon offline — run dexagent.bat");
    ws.onclose = () => {};
  } catch (e) {
    setStatus(false, "daemon offline");
  }
}
checkDaemon();
setInterval(checkDaemon, 3000);
