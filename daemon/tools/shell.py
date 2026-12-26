"""Dex Agent v0.7.2 - guarded shell tool (stdin safe, non-interactive powershell)."""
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

    low = real_cmd.strip().lower()
    if low.startswith(("powershell", "pwsh")) and "-noninteractive" not in low:
        real_cmd = real_cmd.replace("powershell", "powershell -NoProfile -NonInteractive", 1)

    try:
        r = subprocess.run(
            real_cmd,
            shell=True,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout,
            stdin=subprocess.DEVNULL,
        )
        return {
            "ok": r.returncode == 0,
            "exit": r.returncode,
            "stdout": r.stdout[:6000],
            "stderr": r.stderr[:2000],
        }
    except subprocess.TimeoutExpired:
        return {"ok": False, "error": f"timeout after {timeout}s"}
    except Exception as e:
        return {"ok": False, "error": str(e)}
