// Dex Agent v1.1.4 — background polls daemon /handshake and stores port+token
const HANDSHAKE_PORTS = [8766, 8765, 8767, 8768];

async function pollHandshake() {
  for (const port of HANDSHAKE_PORTS) {
    try {
      const r = await fetch(`http://127.0.0.1:${port}/handshake`, { method: "GET" });
      if (!r.ok) continue;
      const d = await r.json();
      if (d && d.token) {
        await chrome.storage.local.set({ dex_port: d.port || port, dex_token: d.token });
        return true;
      }
    } catch (e) {}
  }
  await chrome.storage.local.remove(["dex_port", "dex_token"]);
  return false;
}

pollHandshake();
setInterval(pollHandshake, 2000);

chrome.runtime.onInstalled.addListener(() => {
  console.log("Dex Agent v1.1.4 installed");
});

chrome.runtime.onMessage.addListener((msg, _sender, sendResponse) => {
  if (msg && msg.type === "dex_handshake_now") {
    pollHandshake().then((ok) => sendResponse({ ok }));
    return true;
  }
  return false;
});
