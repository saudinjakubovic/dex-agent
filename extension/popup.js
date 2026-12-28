// Dex Agent v1.1.0 popup — auto discover, no token
const PORTS = [8765, 8766, 8767];
function setStatus(online, text, port) {
  document.getElementById("dot").className = "dot" + (online ? " online" : "");
  document.getElementById("status").textContent = text;
  document.getElementById("port").textContent = port ? ("port " + port) : "";
}
async function discover() {
  for (const port of PORTS) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/handshake`);
      if (!r.ok) continue;
      const d = await r.json();
      if (d && d.token) { setStatus(true, "daemon online ✓", d.port || port); return { port: d.port || port, token: d.token }; }
    } catch (e) {}
  }
  setStatus(false, "daemon offline — run dexagent.bat", null);
  return null;
}
document.getElementById("openDash").addEventListener("click", async () => {
  const info = await discover();
  const port = info ? (info.port + 1) : 8766;
  chrome.tabs.create({ url: `http://127.0.0.1:${port}/dashboard` });
});
document.getElementById("reloadPlugins").addEventListener("click", async () => {
  const info = await discover();
  if (!info) return;
  const ws = new WebSocket(`ws://127.0.0.1:${info.port}`);
  ws.onopen = () => {
    ws.send(JSON.stringify({ type: "tool_call", id: "popup-" + Date.now(), token: info.token, tool: "reload_plugins", args: {} }));
    setStatus(true, "reload_plugins sent ✓", info.port);
    setTimeout(() => ws.close(), 1000);
  };
});
document.getElementById("openHosts").addEventListener("click", () => {
  ["https://chat.deepseek.com/","https://chatgpt.com/","https://claude.ai/","https://gemini.google.com/","https://grok.com/","https://www.perplexity.ai/","https://copilot.microsoft.com/"].forEach(u => chrome.tabs.create({ url: u }));
});
discover();
setInterval(discover, 3000);
