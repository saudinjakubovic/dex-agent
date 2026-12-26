# Writing a Dex Agent tool

Every tool is a small Python file in daemon/tools/:

    from registry import tool

    @tool("hello", "Say hello", {"name": "string"})
    def hello(name):
        return {"message": f"hello, {name}"}

Restart the daemon.
