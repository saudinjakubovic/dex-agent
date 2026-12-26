from registry import tool

@tool("ping", "Health check", {})
def ping():
    return {"pong": True}
