"""Dex Agent v0.6.2 - guarded shell tool."""
import subprocess
from guard import guard_shell
from registry import tool


@tool(
    "run_shell",
    "Run a shell command (guarded)",
    {"cmd": "string", "cwd": "string?", "timeout": "number?"},
    destructive=True,
    category="shell",
)
def run_shell(cmd=None, command=None, cwd=None, timeout=60):
    real_cmd = cmd or command
    if not real_cmd:
        return {"ok": False, "error": "missing cmd"}
    guard_shell(real_cmd)
    r = subprocess.run(real_cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return {
        "ok": r.returncode == 0,
        "exit": r.returncode,
        "stdout": r.stdout[:6000],
        "stderr": r.stderr[:2000],
    }