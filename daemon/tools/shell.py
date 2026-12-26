import subprocess
from guard import guard_shell
from registry import tool

@tool("run_shell", "Run a shell command (guarded)", {"cmd": "string", "cwd": "string?", "timeout": "number?"}, destructive=True, category="shell")
def run_shell(cmd, cwd=None, timeout=60):
    guard_shell(cmd)
    r = subprocess.run(cmd, shell=True, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    return {"exit": r.returncode, "stdout": r.stdout[:6000], "stderr": r.stderr[:2000]}
