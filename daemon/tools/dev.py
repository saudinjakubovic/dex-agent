import subprocess
from guard import guard_path
from registry import tool

@tool("open_in_vscode", "Open a path in VS Code", {"path": "string"}, category="dev")
def open_in_vscode(path):
    guard_path(path, "read")
    subprocess.Popen(["code", path], shell=True)
    return {"opened": path, "editor": "vscode"}

@tool("git_status", "Git status for a repo folder", {"path": "string"}, category="dev")
def git_status(path):
    guard_path(path, "read")
    r = subprocess.run("git status --short --branch", cwd=path, shell=True, capture_output=True, text=True, timeout=30)
    return {"exit": r.returncode, "stdout": r.stdout[:4000], "stderr": r.stderr[:1000]}

@tool("git_commit", "Git add + commit in a repo", {"path": "string", "message": "string"}, category="dev")
def git_commit(path, message):
    guard_path(path, "read")
    r1 = subprocess.run("git add .", cwd=path, shell=True, capture_output=True, text=True, timeout=60)
    r2 = subprocess.run(f'git commit -m "{message}"', cwd=path, shell=True, capture_output=True, text=True, timeout=60)
    return {"add_exit": r1.returncode, "commit_exit": r2.returncode, "stdout": r2.stdout[:3000], "stderr": r2.stderr[:1000]}

@tool("git_push", "Git push current branch", {"path": "string"}, category="dev")
def git_push(path):
    guard_path(path, "read")
    r = subprocess.run("git push", cwd=path, shell=True, capture_output=True, text=True, timeout=120)
    return {"exit": r.returncode, "stdout": r.stdout[:3000], "stderr": r.stderr[:1500]}

@tool("deploy_vercel", "Deploy a folder to Vercel prod", {"path": "string"}, category="dev")
def deploy_vercel(path):
    guard_path(path, "read")
    r = subprocess.run("vercel --prod --yes", cwd=path, shell=True, capture_output=True, text=True, timeout=300)
    return {"exit": r.returncode, "stdout": r.stdout[-3000:], "stderr": r.stderr[-1500:]}
