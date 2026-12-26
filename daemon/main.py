import asyncio, json, sys, time
from pathlib import Path
import websockets
sys.path.insert(0, str(Path(__file__).resolve().parent))
import config, guard, registry
from db import DB
C = config.CONFIG; DBI = DB()
G,R,Y,B,X = "\033[92m","\033[91m","\033[93m","\033[96m","\033[0m"
def log(m, c=""): print(f"{c}[DEX]{X} {m}", flush=True)
async def handle(ws):
    log(f"client connected: {ws.remote_address}", G)
    try:
        async for raw in ws:
            try: msg = json.loads(raw)
            except Exception: await ws.send(json.dumps({"type":"error","error":"bad_json"})); continue
            if msg.get("token") != C.token:
                await ws.send(json.dumps({"type":"tool_result","id":msg.get("id"),"tool":msg.get("tool"),"ok":False,"error":"bad_token"})); continue
            if msg.get("type") == "ping": await ws.send(json.dumps({"type":"pong"}))
            elif msg.get("type") == "tool_call": await run_tool(ws, msg)
    except websockets.ConnectionClosed: pass
    finally: log("client disconnected", Y)
async def run_tool(ws, msg):
    tid = msg.get("id") or "0"; name = msg.get("tool"); args = msg.get("args") or {}; dry = msg.get("dry_run", False)
    log(f"<- {name} {json.dumps(args)[:160]}", B)
    t = registry.get(name)
    if not t:
        err = f"unknown tool: {name}"; log(f"-> BLOCKED: {err}", R)
        d = DBI.log(name, args, False, dry, error=err)
        await ws.send(json.dumps({"type":"tool_result","id":tid,"tool":name,"ok":False,"error":"unknown_tool","message":err,"log_id":d})); return
    if t["destructive"] and not dry and not msg.get("approved"): dry = True
    t0 = time.time()
    try:
        res = await asyncio.get_event_loop().run_in_executor(None, lambda: t["fn"](**args)); ok, err = True, None
    except guard.GuardError as e: ok, err, res = False, f"{e.code}: {e.message}", {"error":e.code}
    except Exception as e: ok, err, res = False, f"{type(e).__name__}: {e}", {"error":str(e)}
    dur = int((time.time()-t0)*1000)
    log(f"-> {'result' if ok else 'BLOCKED'} ({dur}ms): {err or json.dumps(res)[:200]}", G if ok else R)
    d = DBI.log(name, args, ok, dry, error=err, result=res, duration_ms=dur)
    await ws.send(json.dumps({"type":"tool_result","id":tid,"tool":name,"ok":ok,"dry_run":dry,"duration_ms":dur,"data":res,"error":err,"log_id":d}))
async def main():
    n = registry.load_all()
    log(f"tools loaded ({len(n)}): {', '.join(n)}")
    log(f"token: {C.token}", Y); log(f"listening on ws://{C.host}:{C.port}"); log("ready.")
    async with websockets.serve(handle, C.host, C.port): await asyncio.Future()
if __name__ == "__main__":
    try: asyncio.run(main())
    except KeyboardInterrupt: log("shutdown", Y)
