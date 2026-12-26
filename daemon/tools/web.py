"""Dex Agent v0.7.0 - web search, URL safety, Defender-scanned quarantine download."""
import hashlib
import os
import re
import socket
import subprocess
from pathlib import Path
from urllib.parse import urlparse, quote_plus, unquote

import requests
from guard import guard_path, GuardError
from registry import tool

QUARANTINE = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "downloads" / "quarantine"
QUARANTINE.mkdir(parents=True, exist_ok=True)

SUSPICIOUS_TLDS = {
    ".xyz", ".top", ".click", ".buzz", ".gq", ".tk", ".ml", ".cf", ".ga",
    ".work", ".loan", ".download", ".racing", ".rest",
}
DANGEROUS_EXTS = {".exe", ".msi", ".bat", ".cmd", ".ps1", ".vbs", ".scr", ".com", ".pif", ".jar"}
MAX_DOWNLOAD_MB = 300


def _is_ip(host):
    return bool(re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host or ""))


@tool("check_url_safety", "Check if a URL looks safe before downloading/opening", {"url": "string"}, category="web")
def check_url_safety(url):
    u = (url or "").strip()
    if not u:
        return {"ok": False, "safe": False, "error": "empty url"}
    if not u.lower().startswith(("http://", "https://")):
        u = "https://" + u

    parsed = urlparse(u)
    host = (parsed.hostname or "").lower()
    flags = []

    if parsed.scheme != "https":
        flags.append("not_https")
    if not host:
        return {"ok": False, "safe": False, "error": "no host"}
    if _is_ip(host):
        flags.append("ip_literal_url")
    if any(host.endswith(tld) for tld in SUSPICIOUS_TLDS):
        flags.append("suspicious_tld")
    if host.startswith("xn--") or ".xn--" in host:
        flags.append("punycode_domain")
    if len(host) > 60 or host.count("-") > 4:
        flags.append("weird_domain_name")

    ip = None
    try:
        ip = socket.gethostbyname(host)
    except Exception:
        flags.append("dns_failed")

    status = content_type = content_length = None
    try:
        r = requests.head(u, timeout=10, allow_redirects=True, headers={"User-Agent": "DexAgent/0.7"})
        status = r.status_code
        content_type = r.headers.get("content-type")
        content_length = r.headers.get("content-length")
        if status >= 400:
            flags.append(f"http_{status}")
    except Exception as e:
        flags.append(f"head_error:{type(e).__name__}")

    bad_flags = {"not_https", "ip_literal_url", "suspicious_tld", "punycode_domain", "dns_failed"}
    safe = not any(f in bad_flags or f.startswith("http_") for f in flags)

    return {
        "ok": True,
        "safe": safe,
        "url": u,
        "host": host,
        "ip": ip,
        "scheme": parsed.scheme,
        "status": status,
        "content_type": content_type,
        "content_length": content_length,
        "flags": flags,
    }


@tool("web_search", "Search the web via DuckDuckGo HTML and return top results", {"query": "string", "limit": "number?"}, category="web")
def web_search(query, limit=5):
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "empty query"}
    try:
        url = f"https://html.duckduckgo.com/html/?q={quote_plus(q)}"
        r = requests.get(url, timeout=15, headers={"User-Agent": "Mozilla/5.0 (DexAgent)"})
        html = r.text
        results = []
        for m in re.finditer(r'<a[^>]+class="result__a"[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.S):
            href = m.group(1)
            title = re.sub(r"<[^>]+>", "", m.group(2)).strip()
            if href.startswith("//duckduckgo.com/l/?uddg="):
                href = unquote(href.split("uddg=")[1].split("&")[0])
            if href.startswith("http"):
                results.append({"title": title, "url": href})
            if len(results) >= int(limit):
                break
        return {"ok": True, "query": q, "count": len(results), "results": results}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _defender_scan(path: Path):
    candidates = [
        r"C:\Program Files\Windows Defender\MpCmdRun.exe",
        r"C:\Program Files (x86)\Windows Defender\MpCmdRun.exe",
    ]
    exe = next((c for c in candidates if os.path.exists(c)), None)
    if not exe:
        return "defender_not_available"
    try:
        r = subprocess.run(
            [exe, "-Scan", "-ScanType", "3", "-File", str(path), "-DisableRemediation"],
            capture_output=True, text=True, timeout=120
        )
        out = (r.stdout + "\n" + r.stderr).lower()
        if "no threats found" in out or "found no threats" in out:
            return "clean"
        if "threat" in out or "malware" in out or "virus" in out:
            return "threat_detected"
        return f"unknown_exit_{r.returncode}"
    except Exception as e:
        return f"scan_error:{e}"


@tool("download_file", "Safely download a file to quarantine, hash it, run Defender scan", {"url": "string", "filename": "string?", "destination": "string?"}, destructive=True, category="web")
def download_file(url, filename=None, destination=None):
    u = (url or "").strip()
    if not u:
        return {"ok": False, "error": "empty url"}

    safety = check_url_safety(u)
    if not safety.get("ok"):
        return {"ok": False, "error": "url check failed", "safety": safety}
    if not safety.get("safe"):
        return {"ok": False, "error": "url flagged unsafe — refusing download", "safety": safety}

    u = safety["url"]
    parsed = urlparse(u)
    guessed_name = filename or os.path.basename(parsed.path) or "download.bin"
    guessed_name = re.sub(r"[^a-zA-Z0-9._-]", "_", guessed_name)
    dest_path = QUARANTINE / guessed_name

    try:
        with requests.get(u, stream=True, timeout=30, headers={"User-Agent": "DexAgent/0.7"}) as r:
            r.raise_for_status()
            total = 0
            max_bytes = MAX_DOWNLOAD_MB * 1048576
            with open(dest_path, "wb") as f:
                for chunk in r.iter_content(65536):
                    if chunk:
                        total += len(chunk)
                        if total > max_bytes:
                            f.close()
                            dest_path.unlink(missing_ok=True)
                            return {"ok": False, "error": f"file exceeds {MAX_DOWNLOAD_MB}MB limit"}
                        f.write(chunk)
    except Exception as e:
        return {"ok": False, "error": f"download failed: {e}"}

    sha = hashlib.sha256(dest_path.read_bytes()).hexdigest()
    size_mb = round(dest_path.stat().st_size / 1048576, 2)
    ext = dest_path.suffix.lower()
    dangerous_ext = ext in DANGEROUS_EXTS

    verdict = _defender_scan(dest_path)
    safe = (verdict in ("clean", "defender_not_available")) and not dangerous_ext

    result = {
        "ok": True,
        "safe": safe,
        "path": str(dest_path),
        "filename": dest_path.name,
        "size_mb": size_mb,
        "sha256": sha,
        "ext": ext,
        "dangerous_ext": dangerous_ext,
        "defender": verdict,
        "safety_check": safety,
    }

    if destination:
        try:
            guard_path(destination, "write")
            final = Path(destination)
            if final.is_dir():
                final = final / dest_path.name
            final.parent.mkdir(parents=True, exist_ok=True)
            final.write_bytes(dest_path.read_bytes())
            result["moved_to"] = str(final)
        except GuardError as e:
            result["move_blocked"] = f"{e.code}: {e.message}"

    return result
