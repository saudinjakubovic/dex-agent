(function() {
  const sidebar = document.createElement("div");
  sidebar.id = "dex-sidebar";
  sidebar.innerHTML = `
    <div><span class="dot offline" id="dex-dot"></span><b>DEX AGENT</b></div>
    <div id="dex-status">Offline</div>
    <button id="dex-start" disabled>Start</button>
    <div id="dex-hint">Run dexagent.bat to start daemon</div>
  `;
  document.body.appendChild(sidebar);
  chrome.runtime.sendMessage({ type: "dex_connect" });
  chrome.runtime.onMessage.addListener((msg) => {
    if (msg.type === "dex_status") {
      document.getElementById("dex-dot").className = "dot " + (msg.online ? "online" : "offline");
      document.getElementById("dex-status").textContent = msg.online ? "Online" : "Offline";
      document.getElementById("dex-start").disabled = !msg.online;
      document.getElementById("dex-hint").textContent = msg.online ? "Agent ready" : "Run dexagent.bat to start daemon";
    }
  });
})();
