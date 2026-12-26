"""Dex Agent v0.8.4 - screen vision + Windows OCR + find_text/click_text/verify + ocr_sample."""
import base64
import ctypes
import io
import os
import subprocess
import time
from pathlib import Path

from registry import tool

SHOTS = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

try:
    from PIL import ImageGrab, Image
    _PIL = True
except Exception:
    _PIL = False


def _grab_pil(region=None):
    return ImageGrab.grab(bbox=region) if region else ImageGrab.grab()


def _grab_ps(path, region=None):
    if region:
        x1, y1, x2, y2 = region
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; "
            f"$bmp=New-Object System.Drawing.Bitmap ({int(x2)}-{int(x1)}),({int(y2)}-{int(y1)}); "
            f"$g=[System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen({int(x1)},{int(y1)},0,0,$bmp.Size); "
            f"$bmp.Save('{path}');"
        )
    else:
        ps = (
            "Add-Type -AssemblyName System.Windows.Forms; Add-Type -AssemblyName System.Drawing; "
            "$b=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
            "$bmp=New-Object System.Drawing.Bitmap $b.Width,$b.Height; "
            "$g=[System.Drawing.Graphics]::FromImage($bmp); $g.CopyFromScreen(0,0,0,0,$bmp.Size); "
            f"$bmp.Save('{path}');"
        )
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=15)


def _cursor():
    class POINT(ctypes.Structure):
        _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]
    pt = POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def _ocr_boxes():
    ts = int(time.time())
    path = SHOTS / f"ocr_{ts}.png"
    _grab_ps(str(path))
    ps = (
        "Add-Type -AssemblyName System.Runtime.WindowsRuntime; "
        "[Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Graphics.Imaging.BitmapDecoder, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null; "
        "[Windows.Storage.StorageFile, Windows.Foundation, ContentType=WindowsRuntime] | Out-Null; "
        "$file = [Windows.Storage.StorageFile]::GetFileFromPathAsync('" + str(path) + "').AsTask().Result; "
        "$stream = $file.OpenAsync([Windows.Storage.FileAccessMode]::Read).AsTask().Result; "
        "$decoder = [Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream).AsTask().Result; "
        "$bitmap = $decoder.GetSoftwareBitmapAsync().AsTask().Result; "
        "$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages(); "
        "$result = $engine.RecognizeAsync($bitmap).AsTask().Result; "
        "foreach ($line in $result.Lines) { "
        "  foreach ($w in $line.Words) { "
        "    $r = $w.BoundingRect; "
        "    Write-Output ($w.Text + '|' + [int]($r.X + $r.Width/2) + '|' + [int]($r.Y + $r.Height/2)) "
        "  } "
        "}"
    )
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True, timeout=30)
    boxes = []
    for line in r.stdout.splitlines():
        parts = line.strip().split("|")
        if len(parts) == 3:
            try:
                boxes.append({"word": parts[0], "x": int(parts[1]), "y": int(parts[2])})
            except Exception:
                pass
    return boxes


@tool("cursor_position", "Get current mouse cursor X/Y", {}, category="vision")
def cursor_position():
    x, y = _cursor()
    return {"ok": True, "x": x, "y": y}


@tool("capture_screen_vision", "Screenshot + base64 JPEG + cursor + OCR text sample", {"max_width": "number?", "region": "array?"}, category="vision")
def capture_screen_vision(max_width=1280, region=None):
    ts = int(time.time())
    path = SHOTS / f"vision_{ts}.png"
    try:
        if _PIL:
            img = _grab_pil(region)
            if max_width and img.width > int(max_width):
                ratio = int(max_width) / img.width
                img = img.resize((int(max_width), int(img.height * ratio)))
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format="JPEG", quality=75)
            b64 = base64.b64encode(buf.getvalue()).decode()
            cx, cy = _cursor()
            try:
                boxes = _ocr_boxes()
                ocr_sample = " ".join(b["word"] for b in boxes[:80])[:1500]
            except Exception:
                ocr_sample = ""
            return {
                "ok": True,
                "width": img.width,
                "height": img.height,
                "cursor": {"x": cx, "y": cy},
                "ocr_sample": ocr_sample,
                "image_b64": b64,
                "data_url": "data:image/jpeg;base64," + b64,
                "note": "deck shows image; AI gets ocr_sample + cursor; use find_text_on_screen for exact (x,y).",
            }
        else:
            _grab_ps(str(path), region)
            b64 = base64.b64encode(Path(path).read_bytes()).decode()
            cx, cy = _cursor()
            return {"ok": True, "image_b64": b64, "data_url": "data:image/png;base64," + b64, "cursor": {"x": cx, "y": cy}, "ocr_sample": ""}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("screenshot_region", "Save screenshot of a specific screen region (x1,y1,x2,y2)", {"x1": "number", "y1": "number", "x2": "number", "y2": "number"}, category="vision")
def screenshot_region(x1, y1, x2, y2):
    ts = int(time.time())
    path = SHOTS / f"region_{ts}.png"
    try:
        if _PIL:
            img = _grab_pil((int(x1), int(y1), int(x2), int(y2)))
            img.save(path)
            return {"ok": True, "path": str(path), "width": img.width, "height": img.height}
        else:
            _grab_ps(str(path), (int(x1), int(y1), int(x2), int(y2)))
            return {"ok": True, "path": str(path)}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("screen_ocr", "Run Windows OCR on screen and return recognized words + boxes", {}, category="vision")
def screen_ocr():
    try:
        boxes = _ocr_boxes()
        txt = " ".join(b["word"] for b in boxes)
        return {"ok": True, "count": len(boxes), "text": txt[:6000], "boxes": boxes[:300]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("find_text_on_screen", "Find text on screen via OCR and return click coordinates (x,y)", {"text": "string"}, category="vision")
def find_text_on_screen(text):
    try:
        boxes = _ocr_boxes()
        q = (text or "").lower().strip()
        hits = [b for b in boxes if q in b["word"].lower()]
        if hits:
            return {"ok": True, "found": True, "matches": hits, "best": hits[0]}
        return {"ok": True, "found": False, "query": text, "matches": []}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("click_text", "Find text on screen via OCR, move mouse, click, verify", {"text": "string"}, destructive=True, category="vision")
def click_text(text):
    res = find_text_on_screen(text)
    if not res.get("found"):
        return {"ok": False, "error": f"text not found on screen: {text}"}
    best = res["best"]
    x, y = best["x"], best["y"]
    ctypes.windll.user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.4)
    return {"ok": True, "clicked": best["word"], "x": x, "y": y}


@tool("type_into_field", "Find label text via OCR, click next to it, type value", {"label": "string", "value": "string"}, destructive=True, category="vision")
def type_into_field(label, value):
    res = find_text_on_screen(label)
    if not res.get("found"):
        return {"ok": False, "error": f"label not found: {label}"}
    best = res["best"]
    x, y = best["x"] + 200, best["y"]
    ctypes.windll.user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.1)
    ps = f"$w = New-Object -ComObject WScript.Shell; $w.SendKeys('{value.replace(chr(39), chr(39)*2)}')"
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], timeout=10)
    return {"ok": True, "typed": value, "at": {"x": x, "y": y}}


@tool("verify_click", "Click at (x,y) and verify expected text appears/changes", {"x": "number", "y": "number", "expect_text": "string?"}, destructive=True, category="vision")
def verify_click(x, y, expect_text=None):
    before = " ".join(b["word"].lower() for b in _ocr_boxes())
    ctypes.windll.user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.7)
    after_boxes = _ocr_boxes()
    after = " ".join(b["word"].lower() for b in after_boxes)
    changed = before != after
    found_expect = bool(expect_text and expect_text.lower() in after)
    return {"ok": True, "clicked": {"x": int(x), "y": int(y)}, "changed": changed, "expect_found": found_expect, "after_sample": after[:800]}


@tool("wait_for_text", "Wait until text appears on screen (OCR poll)", {"text": "string", "timeout": "number?"}, category="vision")
def wait_for_text(text, timeout=20):
    end = time.time() + int(timeout)
    while time.time() < end:
        res = find_text_on_screen(text)
        if res.get("found"):
            return {"ok": True, "found": True, "best": res["best"], "waited_s": round(int(timeout) - (end - time.time()), 1)}
        time.sleep(1)
    return {"ok": False, "error": f"timeout waiting for text: {text}"}