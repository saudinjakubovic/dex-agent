"""Dex Agent v1.1.0 - local dashboard + origin-locked /handshake HTTP server."""
import json
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import registry
import plugins
from config import CONFIG

ALLOWED_ORIGIN_PREFIXES = ("chrome-extension://", "edge-extension://", "brave-extension://", "moz-extension://")
VERSION = "1.1.0"
START_TS = time.time()


def _json(handler, code, obj):
    data = json.dumps(obj, default=str).encode("utf-8")
    handler.send_response(code)
    handler.send_header("Content-Type", "application/json")
    handler.send_header("Access-Control-Allow-Origin", "*")
    handler.send_header("Content-Length", str(len(data)))
    handler.end_headers()
    handler.wfile.write(data)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def _origin(self):
        return self.headers.get("Origin") or ""

    def _origin_ok(self):
        o = self._origin()
        if o and any(o.startswith(p) for p in ALLOWED_ORIGIN_PREFIXES):
            return True
        # Chrome MV3 service worker / content fetch may omit Origin and Referer
        ref = self.headers.get("Referer") or ""
        sfs = (self.headers.get("Sec-Fetch-Site") or "").lower()
        if not o and not ref and sfs in ("none", "same-origin", ""):
            return True
        return False

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        path = urlparse(self.path).path
        if path == "/handshake":
            print(f"[DEX] /handshake Origin={self.headers.get('Origin')!r} Referer={self.headers.get('Referer')!r} SFS={self.headers.get('Sec-Fetch-Site')!r}", flush=True)
            if not self._origin_ok():
                return _json(self, 403, {"error": "origin_not_allowed", "hint": "only browser extensions can call /handshake"})
            return _json(self, 200, {"ok": True, "port": CONFIG.port, "token": CONFIG.token, "version": VERSION})
        if path == "/health":
            return _json(self, 200, {"ok": True, "version": VERSION, "uptime_s": round(time.time() - START_TS, 1), "tools": len(registry.list_names())})
        if path == "/dashboard":
            return self._dashboard()
        if path == "/api/actions":
            try:
                from db import DB
                db = DB()
                return _json(self, 200, {"ok": True, "actions": db.export_last(100)})
            except Exception as e:
                return _json(self, 500, {"error": str(e)})
        if path == "/api/tools":
            out = []
            for n in registry.list_names():
                t = registry.get(n) or {}
                out.append({"name": n, "description": t.get("description", ""), "category": t.get("category", ""), "destructive": bool(t.get("destructive", False))})
            return _json(self, 200, {"ok": True, "count": len(out), "tools": out[:500]})
        if path == "/api/plugins":
            return _json(self, 200, {"ok": True, "plugins": plugins.list_loaded()})
        return _json(self, 404, {"error": "not_found"})

    def _dashboard(self):
        html = """<!doctype html><html><head><meta charset="utf-8"><title>Dex Agent Dashboard</title>
<style>
body{background:#0e0e12;color:#e8e8ee;font-family:monospace;padding:20px}
h1{color:#2ecc71}
.grid{display:grid;grid-template-columns:repeat(4,1fr);gap:10px;margin:16px 0}
.card{background:#15151d;border:1px solid #2a2a35;border-radius:10px;padding:12px}
.card b{font-size:22px;color:#2ecc71}
button{background:#2b2b3d;border:1px solid #3a3a50;color:#eee;padding:8px 12px;border-radius:8px;cursor:pointer}
button:hover{background:#3a3a50}
pre{background:#12121a;border:1px solid #222230;border-radius:8px;padding:10px;max-height:400px;overflow:auto;font-size:11px}
input{background:#1a1a24;border:1px solid #2e2e3d;color:#eee;padding:8px;border-radius:6px;width:300px}
</style></head><body>
<h1>⚒ Dex Agent Dashboard v""" + VERSION + """</h1>
<div class="grid">
  <div class="card"><b id="tools">...</b><br/>tools</div>
  <div class="card"><b id="actions">...</b><br/>actions logged</div>
  <div class="card"><b id="uptime">...</b><br/>uptime</div>
  <div class="card"><b id="status">...</b><br/>status</div>
</div>
<div>
  <input id="search" placeholder="search tools..." oninput="filterTools()" />
  <button onclick="refresh()">Refresh</button>
</div>
<h3>Last actions</h3>
<pre id="log"></pre>
<h3>Tools</h3>
<pre id="toolList"></pre>
<script>
let allTools=[];
async function refresh(){
  try{
    const h=await (await fetch('/health')).json();
    document.getElementById('tools').textContent=h.tools;
    document.getElementById('uptime').textContent=Math.round(h.uptime_s)+'s';
    document.getElementById('status').textContent='online';
    const a=await (await fetch('/api/actions')).json();
    document.getElementById('actions').textContent=a.actions.length;
    document.getElementById('log').textContent=a.actions.map(x=>`${x.id} ${x.tool} ok=${x.ok} dry=${x.dry_run} ${x.duration_ms}ms ${x.error||''}`).join('\n')||'no actions yet';
    const t=await (await fetch('/api/tools')).json();
    allTools=t.tools; filterTools();
  }catch(e){
    document.getElementById('status').textContent='offline';
  }
}
function filterTools(){
  const q=(document.getElementById('search').value||'').toLowerCase();
  const list=allTools.filter(t=>t.name.toLowerCase().includes(q)||(t.description||'').toLowerCase().includes(q));
  document.getElementById('toolList').textContent=list.map(t=>`${t.name} (${t.category}) ${t.destructive?'[DESTRUCTIVE]':''} - ${t.description}`).join('\n');
}
refresh();setInterval(refresh,3000);
</script></body></html>"""
        data = html.encode("utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def start_dashboard(host="127.0.0.1", port=None):
    port = port or (CONFIG.port + 1)
    try:
        srv = ThreadingHTTPServer((host, port), Handler)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        print(f"\033[96m[DEX]\033[0m dashboard + handshake on http://{host}:{port}/dashboard", flush=True)
        return srv
    except Exception as e:
        print(f"\033[91m[DEX]\033[0m dashboard failed on port {port}: {e}", flush=True)
        return None
