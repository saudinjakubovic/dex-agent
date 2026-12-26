from pathlib import Path

R = Path.cwd()
cpath = R / "extension" / "content" / "common.js"
js = cpath.read_text(encoding="utf-8")

# 1. version bump
js = js.replace("DEX AGENT v0.8.9", "DEX AGENT v0.9.0")
js = js.replace("DEX AGENT v0.8.8", "DEX AGENT v0.9.0")
js = js.replace("DEX AGENT v0.8.7", "DEX AGENT v0.9.0")
js = js.replace("[SYSTEM BRIDGE: DEX AGENT v0.8.9]", "[SYSTEM BRIDGE: DEX AGENT v0.9.0]")
js = js.replace("[SYSTEM BRIDGE: DEX AGENT v0.8.8]", "[SYSTEM BRIDGE: DEX AGENT v0.9.0]")
js = js.replace("[SYSTEM BRIDGE: DEX AGENT v0.8.7]", "[SYSTEM BRIDGE: DEX AGENT v0.9.0]")

# 2. add STOP button next to min button in header
old_header_btns = '<div class="dex-header-btns"><button id="dex-min">—</button></div>'
new_header_btns = '<div class="dex-header-btns"><button id="dex-stop-all" title="Emergency STOP" style="color:#e74c3c;font-weight:700;">⛔</button><button id="dex-min">—</button></div>'
if old_header_btns in js and "dex-stop-all" not in js:
    js = js.replace(old_header_btns, new_header_btns)
    print("added STOP button to header")

# 3. add tabs row + dry-run/sound toggles above feed
tabs_html = '''
      <div class="dex-row" style="margin-top:4px;">
        <button id="dex-tab-feed" class="dex-btn" style="flex:1;background:#2ecc71;color:#06140c;">Feed</button>
        <button id="dex-tab-tools" class="dex-btn" style="flex:1;">Tools</button>
        <button id="dex-tab-stats" class="dex-btn" style="flex:1;">Stats</button>
      </div>
      <div class="dex-row" style="font-size:10px;color:#8b8b9e;gap:10px;">
        <label style="display:flex;align-items:center;gap:4px;"><input id="dex-dryrun" type="checkbox" /> Dry-run all</label>
        <label style="display:flex;align-items:center;gap:4px;"><input id="dex-sound" type="checkbox" checked /> Sound</label>
      </div>
'''
if "dex-tab-feed" not in js:
    marker = '<div id="dex-feed"></div>'
    if marker in js:
        js = js.replace(marker, tabs_html + '\n      ' + marker)
        print("added tabs + dry-run/sound toggles")

# 4. STOP button + tab + dry-run/sound logic before closing of initBridge
logic = '''
  // v0.9.0 STOP / tabs / dry-run / sound
  let dryRunAll = false;
  let soundOn = true;

  const stopAllBtn = $("dex-stop-all");
  if (stopAllBtn) {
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
  }

  const dryEl = $("dex-dryrun");
  if (dryEl) dryEl.addEventListener("change", () => {
    dryRunAll = dryEl.checked;
    addFeed(dryRunAll ? "Dry-run ALL ON (destructive tools will only preview)" : "Dry-run ALL OFF", "dex-feed-dry");
  });

  const soundEl = $("dex-sound");
  if (soundEl) soundEl.addEventListener("change", () => {
    soundOn = soundEl.checked;
  });

  function playApprovalSound() {
    if (!soundOn) return;
    try {
      const ctx = new (window.AudioContext || window.webkitAudioContext)();
      const o = ctx.createOscillator();
      const g = ctx.createGain();
      o.type = "sine"; o.frequency.value = 880;
      o.connect(g); g.connect(ctx.destination);
      g.gain.setValueAtTime(0.08, ctx.currentTime);
      o.start(); o.stop(ctx.currentTime + 0.18);
      setTimeout(() => ctx.close(), 400);
    } catch (e) {}
  }

  // tab switching
  const feedEl = $("dex-feed");
  const toolsView = document.createElement("div");
  toolsView.id = "dex-tools-view";
  toolsView.style.cssText = "display:none;font-size:11px;color:#b8b8cc;max-height:160px;overflow:auto;";
  const statsView = document.createElement("div");
  statsView.id = "dex-stats-view";
  statsView.style.cssText = "display:none;font-size:11px;color:#b8b8cc;max-height:160px;overflow:auto;";
  if (feedEl && feedEl.parentNode) {
    feedEl.parentNode.appendChild(toolsView);
    feedEl.parentNode.appendChild(statsView);
  }

  function refreshViews() {
    if (toolsView) {
      toolsView.textContent = "Loaded commands (top 60):\\n" + Object.keys(META).slice(0, 60).map(k => "- " + k + " (" + (META[k][1] || "") + ")").join("\\n");
    }
    if (statsView) {
      statsView.textContent =
        "Session commands: " + stats.cmds +
        "\\nSession tokens: " + stats.tokens +
        "\\nBlocked: " + stats.blocked +
        "\\nHost: " + site +
        "\\nDry-run all: " + (dryRunAll ? "ON" : "OFF");
    }
  }

  function setTab(which) {
    if (feedEl) feedEl.style.display = which === "feed" ? "block" : "none";
    if (toolsView) toolsView.style.display = which === "tools" ? "block" : "none";
    if (statsView) statsView.style.display = which === "stats" ? "block" : "none";
    const f = $("dex-tab-feed"), t = $("dex-tab-tools"), s = $("dex-tab-stats");
    if (f) f.style.background = which === "feed" ? "#2ecc71" : "#2b2b3d";
    if (t) t.style.background = which === "tools" ? "#2ecc71" : "#2b2b3d";
    if (s) s.style.background = which === "stats" ? "#2ecc71" : "#2b2b3d";
    if (which === "tools" || which === "stats") refreshViews();
  }

  if ($("dex-tab-feed")) $("dex-tab-feed").addEventListener("click", () => setTab("feed"));
  if ($("dex-tab-tools")) $("dex-tab-tools").addEventListener("click", () => setTab("tools"));
  if ($("dex-tab-stats")) $("dex-tab-stats").addEventListener("click", () => setTab("stats"));

  // play sound when approval pops
  const _origOnResult = onResult;
  onResult = function(m) {
    if (m && m.needs_approval) playApprovalSound();
    return _origOnResult(m);
  };

  // force dry-run if toggle is ON
  const _origSendTool = sendTool;
  sendTool = function(obj) {
    if (dryRunAll) obj = Object.assign({}, obj, { dry_run: true });
    return _origSendTool(obj);
  };
'''

# insert logic right before the final "};" of initBridge
idx = js.rfind("};")
if idx != -1 and "v0.9.0 STOP / tabs" not in js:
    js = js[:idx] + logic + "\n" + js[idx:]
    print("added STOP / tabs / dry-run / sound logic")

cpath.write_text(js, encoding="utf-8")
print("patched common.js -> v0.9.0")