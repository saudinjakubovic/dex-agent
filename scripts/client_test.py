import asyncio, json, sys, websockets

async def main():
    token = sys.argv[1] if len(sys.argv) > 1 else "change-me-on-first-run"
    async with websockets.connect("ws://127.0.0.1:8765") as ws:
        await ws.send(json.dumps({"type": "ping"}))
        print("server:", await ws.recv())
        await ws.send(json.dumps({"type": "tool_call", "id": "1", "token": token, "tool": "ping", "args": {}}))
        print("ping:", await ws.recv())
        await ws.send(json.dumps({"type": "tool_call", "id": "2", "token": token, "tool": "run_shell", "args": {"cmd": "del C:\\Windows\\System32\\foo.dll"}}))
        print("blocked:", await ws.recv())

if __name__ == "__main__":
    asyncio.run(main())
