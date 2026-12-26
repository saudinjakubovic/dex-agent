const DAEMON_URL = "ws://127.0.0.1:8765";
let ws = null;
function connect() {
  if (ws && ws.readyState === WebSocket.OPEN) return;
  ws = new WebSocket(DAEMON_URL);
  ws.onopen = () => chrome.runtime.sendMessage({ type: "dex_status", online: true });
  ws.onclose = () => chrome.runtime.sendMessage({ type: "dex_status", online: false });
}
chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg.type === "dex_connect") { connect(); sendResponse({ ok: true }); }
  if (msg.type === "dex_send" && ws) { ws.send(JSON.stringify(msg.payload)); sendResponse({ ok: true }); }
  return true;
});
