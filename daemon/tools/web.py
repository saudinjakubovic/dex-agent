"""Dex Agent v0.7.4 - improved web_search (DDG Lite + Brave + Startpage + Bing) with snippet extraction and junk filter."""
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

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
}


def _clean(s):
    return re.sub(r"<[^>]+>", "", s or "").replace("&amp;", "&").replace("&#x27;", "'").replace("&quot;", '"').strip()


def _unwrap_ddg(href):
    if href.startswith("//duckduckgo.com/l/?uddg="):
        try:
            return unquote(href.split("uddg=")[1].split("&")[0])
        except Exception:
            return href
    return href


def _junk(url):
    u = url.lower()
    bad_hosts = ("youtube.com/", "youtu.be/", "facebook.com/", "twitter.com/", "instagram.com/",
                 "bing.com/", "duckduckgo.com/", "google.com/search", "pinterest.com/")
    if any(b in u for b in bad_hosts):
        # keep youtube search pages? no, drop homepages but keep direct videos
        if u.endswith(("youtube.com/", "youtube.com", "bing.com/", "duckduckgo.com/")):
            return True
    p = urlparse(u)
    if not p.path or p.path == "/":
        return True
    return False


def _search_ddg_lite(query, limit):
    r = requests.post("https://lite.duckduckgo.com/lite/", data={"q": query}, headers=HEADERS, timeout=15)
    html = r.text
    out = []
    # result links + following snippet cells
    rows = re.findall(r'<tr[^>]*>(.*?)</tr>', html, re.S | re.I)
    for row in rows:
        m = re.search(r'<a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', row, re.S | re.I)
        if not m:
            continue
        href = _unwrap_ddg(m.group(1))
        title = _clean(m.group(2))
        snip_m = re.search(r'class="result-snippet"[^>]*>(.*?)</td>', row, re.S | re.I)
        snippet = _clean(snip_m.group(1)) if snip_m else ""
        if href.startswith("http") and title and not _junk(href):
            out.append({"title": title, "url": href, "snippet": snippet[:200], "engine": "ddg-lite"})
            if len(out) >= limit:
                break
    return out


def _search_brave(query, limit):
    r = requests.get(f"https://search.brave.com/search?q={quote_plus(query)}", headers=HEADERS, timeout=15)
    html = r.text
    out = []
    for m in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', html, re.S | re.I):
        href = m.group(1)
        title = _clean(m.group(2))
        if title and not _junk(href):
            out.append({"title": title, "url": href, "snippet": "", "engine": "brave"})
            if len(out) >= limit:
                break
    return out


def _search_startpage(query, limit):
    r = requests.get(f"https://www.startpage.com/sp/search?query={quote_plus(query)}", headers=HEADERS, timeout=15)
    html = r.text
    out = []
    for m in re.finditer(r'<a[^>]+href="(https?://[^"]+)"[^>]*>(.*?)</a>', html, re.S | re.I):
        href = m.group(1)
        title = _clean(m.group(2))
        if title and not _junk(href):
            out.append({"title": title, "url": href, "snippet": "", "engine": "startpage"})
            if len(out) >= limit:
                break
    return out


def _search_bing(query, limit):
    r = requests.get(f"https://www.bing.com/search?q={quote_plus(query)}", headers=HEADERS, timeout=15)
    html = r.text
    out = []
    for m in re.finditer(r'<h2[^>]*><a[^>]+href="([^"]+)"[^>]*>(.*?)</a>', html, re.S | re.I):
        href = m.group(1)
        title = _clean(m.group(2))
        if href.startswith("http") and title and not _junk(href):
            out.append({"title": title, "url": href, "snippet": "", "engine": "bing"})
            if len(out) >= limit:
                break
    return out


@tool("web_search", "Search the web (DDG Lite + Brave + Startpage + Bing) with snippet extraction and junk filter", {"query": "string", "limit": "number?"}, category="web")
def web_search(query, limit=6):
    q = (query or "").strip()
    if not q:
        return {"ok": False, "error": "empty query"}
    limit = int(limit or 6)
    errors = []
    for name, fn in (("ddg-lite", _search_ddg_lite), ("brave", _search_brave), ("startpage", _search_startpage), ("bing", _search_bing)):
        try:
            res = fn(q, limit)
            if res:
                return {"ok": True, "engine": name, "query": q, "count": len(res), "results": res}
        except Exception as e:
            errors.append(f"{name}:{type(e).__name__}:{e}")
    return {"ok": False, "error": "all search engines returned 0 results", "details": errors}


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
    if parsed.scheme != "https": flags.append("not_https")
    if not host: return {"ok": False, "safe": False, "error": "no host"}
    if re.match(r"^\d{1,3}(\.\d{1,3}){3}$", host or ""): flags.append("ip_literal_url")
    if any(host.endswith(t) for t in SUSPICIOUS_TLDS): flags.append("suspicious_tld")
    if host.startswith("xn--") or ".xn--" in host: flags.append("punycode_domain")
    ip = None
    try: ip = socket.gethostbyname(host)
    except Exception: flags.append("dns_failed")
    status = content_type = content_length = None
    try:
        r = requests.head(u, timeout=10, allow_redirects=True, headers=HEADERS)
        status = r.status_code
        content_type = r.headers.get("content-type")
        content_length = r.headers.get("content-length")
        if status >= 400: flags.append(f"http_{status}")
    except Exception as e:
        flags.append(f"head_error:{type(e).__name__}")
    bad = {"not_https","ip_literal_url","suspicious_tld","punycode_domain","dns_failed"}
    safe = not any(f in bad or f.startswith("http_") for f in flags)
    return {"ok": True, "safe": safe, "url": u, "host": host, "ip": ip, "scheme": parsed.scheme, "status": status, "content_type": content_type, "content_length": content_length, "flags": flags}


def _defender_scan(path: Path):
    candidates = [r"C:\Program Files\Windows Defender\MpCmdRun.exe", r"C:\Program Files (x86)\Windows Defender\MpCmdRun.exe"]
    exe = next((c for c in candidates if os.path.exists(c)), None)
    if not exe: return "defender_not_available"
    try:
        r = subprocess.run([exe, "-Scan", "-ScanType", "3", "-File", str(path), "-DisableRemediation"], capture_output=True, text=True, timeout=120)
        out = (r.stdout + "\n" + r.stderr).lower()
        if "no threats found" in out or "found no threats" in out: return "clean"
        if "threat" in out or "malware" in out or "virus" in out: return "threat_detected"
        return f"unknown_exit_{r.returncode}"
    except Exception as e:
        return f"scan_error:{e}"


@tool("download_file", "Safely download a file to quarantine, hash it, run Defender scan", {"url": "string", "filename": "string?", "destination": "string?"}, destructive=True, category="web")
def download_file(url, filename=None, destination=None):
    u = (url or "").strip()
    if not u: return {"ok": False, "error": "empty url"}
    safety = check_url_safety(u)
    if not safety.get("ok"): return {"ok": False, "error": "url check failed", "safety": safety}
    if not safety.get("safe"): return {"ok": False, "error": "url flagged unsafe — refusing", "safety": safety}
    u = safety["url"]
    parsed = urlparse(u)
    guessed = filename or os.path.basename(parsed.path) or "download.bin"
    guessed = re.sub(r"[^a-zA-Z0-9._-]", "_", guessed)
    dest_path = QUARANTINE / guessed
    try:
        with requests.get(u, stream=True, timeout=30, headers=HEADERS) as r:
            r.raise_for_status()
            total = 0
            with open(dest_path, "wb") as f:
                for chunk in r.iter_content(65536):
                    if chunk:
                        total += len(chunk)
                        if total > MAX_DOWNLOAD_MB * 1048576:
                            f.close(); dest_path.unlink(missing_ok=True)
                            return {"ok": False, "error": f"file exceeds {MAX_DOWNLOAD_MB}MB"}
                        f.write(chunk)
    except Exception as e:
        return {"ok": False, "error": f"download failed: {e}"}
    sha = hashlib.sha256(dest_path.read_bytes()).hexdigest()
    size_mb = round(dest_path.stat().st_size / 1048576, 2)
    ext = dest_path.suffix.lower()
    dangerous = ext in DANGEROUS_EXTS
    verdict = _defender_scan(dest_path)
    safe = verdict in ("clean", "defender_not_available") and not dangerous
    res = {"ok": True, "safe": safe, "path": str(dest_path), "filename": dest_path.name, "size_mb": size_mb, "sha256": sha, "ext": ext, "dangerous_ext": dangerous, "defender": verdict, "safety_check": safety}
    if destination:
        try:
            guard_path(destination, "write")
            final = Path(destination)
            if final.is_dir(): final = final / dest_path.name
            final.parent.mkdir(parents=True, exist_ok=True)
            final.write_bytes(dest_path.read_bytes())
            res["moved_to"] = str(final)
        except GuardError as e:
            res["move_blocked"] = f"{e.code}: {e.message}"
    return res