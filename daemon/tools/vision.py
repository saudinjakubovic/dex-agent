"""Dex Agent v0.8.7 - vision + dark-safe OCR + UIA + CEF/Steam color blob detection + hover grid."""
import base64
import ctypes
import io
import os
import subprocess
import time
from collections import deque
from pathlib import Path

from registry import tool

SHOTS = Path(os.environ.get("USERPROFILE", ".")) / ".dex" / "screenshots"
SHOTS.mkdir(parents=True, exist_ok=True)

try:
    from PIL import ImageGrab, Image, ImageEnhance, ImageOps, ImageStat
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


def _prep_for_ocr(img, scale=2):
    if not _PIL or img is None:
        return None
    try:
        gray = ImageOps.grayscale(img)
        mean = ImageStat.Stat(gray).mean[0]
        if mean < 80:
            img = ImageOps.invert(gray.convert("RGB"))
        else:
            img = img.convert("RGB")
        img = ImageOps.autocontrast(img)
        img = ImageEnhance.Contrast(img).enhance(1.8)
        img = ImageEnhance.Sharpness(img).enhance(2.0)
        if scale > 1:
            w, h = img.size
            img = img.resize((w * scale, h * scale))
        return img
    except Exception:
        return img


def _ocr_on_image(img=None, region=None, scale=2):
    ts = int(time.time())
    path = SHOTS / f"ocr_{ts}.png"
    if img is None and _PIL:
        img = _grab_pil(region)
    if _PIL and img is not None:
        img = _prep_for_ocr(img, scale=scale)
        img.save(path)
    else:
        _grab_ps(str(path), region)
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


def _screen_boxes(region=None):
    return _ocr_on_image(region=region, scale=2 if _PIL else 1)


@tool("cursor_position", "Get current mouse cursor X/Y", {}, category="vision")
def cursor_position():
    x, y = _cursor()
    return {"ok": True, "x": x, "y": y}


@tool("capture_screen_vision", "Screenshot + base64 JPEG + cursor + OCR sample (dark-safe)", {"max_width": "number?", "region": "array?", "brighten": "bool?"}, category="vision")
def capture_screen_vision(max_width=1280, region=None, brighten=False):
    ts = int(time.time())
    path = SHOTS / f"vision_{ts}.png"
    try:
        if _PIL:
            img = _grab_pil(region)
            if brighten:
                img = _prep_for_ocr(img, scale=1)
            if max_width and img.width > int(max_width):
                ratio = int(max_width) / img.width
                img = img.resize((int(max_width), int(img.height * ratio)))
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format="JPEG", quality=75)
            b64 = base64.b64encode(buf.getvalue()).decode()
            cx, cy = _cursor()
            try:
                boxes = _screen_boxes(region)
                ocr_sample = " ".join(b["word"] for b in boxes[:80])[:1500]
            except Exception:
                ocr_sample = ""
            return {"ok": True, "width": img.width, "height": img.height, "cursor": {"x": cx, "y": cy}, "ocr_sample": ocr_sample, "image_b64": b64, "data_url": "data:image/jpeg;base64," + b64}
        else:
            _grab_ps(str(path), region)
            b64 = base64.b64encode(Path(path).read_bytes()).decode()
            cx, cy = _cursor()
            return {"ok": True, "image_b64": b64, "data_url": "data:image/png;base64," + b64, "cursor": {"x": cx, "y": cy}, "ocr_sample": ""}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("screenshot_region", "Save screenshot of a specific region (x1,y1,x2,y2)", {"x1": "number", "y1": "number", "x2": "number", "y2": "number"}, category="vision")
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


@tool("screen_ocr", "Run Windows OCR on full screen (brightness-normalized)", {}, category="vision")
def screen_ocr():
    try:
        boxes = _screen_boxes()
        txt = " ".join(b["word"] for b in boxes)
        return {"ok": True, "count": len(boxes), "text": txt[:6000], "boxes": boxes[:300]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("ocr_crop", "Crop region, enhance (contrast/invert/3x), OCR and return words with screen coords", {"x1": "number", "y1": "number", "x2": "number", "y2": "number", "scale": "number?"}, category="vision")
def ocr_crop(x1, y1, x2, y2, scale=3):
    try:
        if not _PIL:
            return {"ok": False, "error": "PIL not installed"}
        img = _grab_pil((int(x1), int(y1), int(x2), int(y2)))
        boxes = _ocr_on_image(img=img, scale=int(scale))
        sx, sy = int(x1), int(y1)
        sc = int(scale) if int(scale) > 0 else 1
        for b in boxes:
            b["x"] = sx + int(b["x"] / sc)
            b["y"] = sy + int(b["y"] / sc)
        txt = " ".join(b["word"] for b in boxes)
        return {"ok": True, "count": len(boxes), "text": txt[:4000], "boxes": boxes[:200]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("find_text_on_screen", "Find text via OCR and return (x,y) coords", {"text": "string", "region": "array?"}, category="vision")
def find_text_on_screen(text, region=None):
    try:
        boxes = _screen_boxes(region)
        q = (text or "").lower().strip()
        hits = [b for b in boxes if q in b["word"].lower()]
        if hits:
            return {"ok": True, "found": True, "matches": hits, "best": hits[0]}
        return {"ok": True, "found": False, "query": text, "matches": []}
    except Exception as e:
        return {"ok": False, "error": str(e)}


def _is_color(rgb, color):
    r, g, b = rgb
    if color == "steam_blue":
        return b > 140 and b > r + 30 and g > 80
    if color == "green":
        return g > 120 and g > r + 30 and g > b - 10
    if color == "red":
        return r > 150 and r > g + 50 and r > b + 50
    if color == "white":
        return r > 230 and g > 230 and b > 230
    if color.startswith("#") and len(color) == 7:
        try:
            tr, tg, tb = int(color[1:3], 16), int(color[3:5], 16), int(color[5:7], 16)
            return abs(r - tr) < 50 and abs(g - tg) < 50 and abs(b - tb) < 50
        except Exception:
            return False
    return False


@tool("find_button_by_color", "Find solid colored button blobs in region (connected components), return centers + preview", {"region": "array?", "color": "string?"}, category="vision")
def find_button_by_color(region=None, color="steam_blue"):
    try:
        if not _PIL:
            return {"ok": False, "error": "PIL not installed"}
        img = _grab_pil(tuple(region) if region else None).convert("RGB")
        w, h = img.size
        px = img.load()

        mask = [[False] * w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                if _is_color(px[x, y], color):
                    mask[y][x] = True

        visited = [[False] * w for _ in range(h)]
        blobs = []
        for y in range(0, h, 2):
            for x in range(0, w, 2):
                if mask[y][x] and not visited[y][x]:
                    q = deque([(x, y)])
                    visited[y][x] = True
                    minx = maxx = x
                    miny = maxy = y
                    count = 0
                    while q:
                        cx, cy = q.popleft()
                        count += 1
                        if cx < minx: minx = cx
                        if cx > maxx: maxx = cx
                        if cy < miny: miny = cy
                        if cy > maxy: maxy = cy
                        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                            nx, ny = cx + dx, cy + dy
                            if 0 <= nx < w and 0 <= ny < h and not visited[ny][nx] and mask[ny][nx]:
                                visited[ny][nx] = True
                                q.append((nx, ny))
                    bw = maxx - minx + 1
                    bh = maxy - miny + 1
                    if bw >= 40 and bh >= 16:
                        area = bw * bh
                        fill = count / area if area else 0
                        if fill >= 0.35:
                            blobs.append({"bbox": [minx, miny, maxx, maxy], "w": bw, "h": bh, "area": area, "fill": round(fill, 2), "center": {"x": (minx + maxx) // 2, "y": (miny + maxy) // 2}})

        blobs.sort(key=lambda b: b["area"], reverse=True)
        ox, oy = (int(region[0]), int(region[1])) if region else (0, 0)
        for b in blobs:
            b["bbox"] = [ox + b["bbox"][0], oy + b["bbox"][1], ox + b["bbox"][2], oy + b["bbox"][3]]
            b["center"] = {"x": ox + b["center"]["x"], "y": oy + b["center"]["y"]}
            b["aspect"] = round(b["w"] / max(1, b["h"]), 2)

        preview_data_url = None
        top_ocr = ""
        if blobs:
            top = blobs[0]
            bx1, by1, bx2, by2 = top["bbox"]
            pad = 20
            crop = _grab_pil((max(0, bx1 - pad), max(0, by1 - pad), bx2 + pad, by2 + pad))
            boxes = _ocr_on_image(img=crop, scale=3)
            top_ocr = " ".join(b["word"] for b in boxes)
            buf = io.BytesIO()
            crop.convert("RGB").save(buf, format="JPEG", quality=80)
            preview_data_url = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()

        return {
            "ok": True,
            "found": bool(blobs),
            "color": color,
            "count": len(blobs),
            "blobs": blobs[:10],
            "top_center": blobs[0]["center"] if blobs else None,
            "top_ocr": top_ocr,
            "preview_data_url": preview_data_url,
        }
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("hover_scan_grid", "Sweep a region cell by cell, OCR each crop, return cells matching target_text", {"x1": "number", "y1": "number", "x2": "number", "y2": "number", "target_text": "string", "step": "number?"}, category="vision")
def hover_scan_grid(x1, y1, x2, y2, target_text, step=80):
    if not _PIL:
        return {"ok": False, "error": "PIL not installed"}
    x1, y1, x2, y2 = int(x1), int(y1), int(x2), int(y2)
    step = max(30, int(step))
    hits = []
    q = (target_text or "").lower()
    for yy in range(y1, y2, step):
        for xx in range(x1, x2, step):
            crop = _grab_pil((xx, yy, min(x2, xx + step + 60), min(y2, yy + step)))
            boxes = _ocr_on_image(img=crop, scale=3)
            txt = " ".join(b["word"].lower() for b in boxes)
            if q in txt:
                hits.append({"x": xx + step // 2, "y": yy + step // 2, "ocr": txt[:150]})
                if len(hits) >= 3:
                    return {"ok": True, "found": True, "matches": hits}
    return {"ok": True, "found": bool(hits), "matches": hits}


@tool("hover_and_read", "Move mouse to (x,y), wait, crop around cursor + OCR + UIA control", {"x": "number", "y": "number"}, category="vision")
def hover_and_read(x, y):
    ctypes.windll.user32.SetCursorPos(int(x), int(y))
    time.sleep(0.25)
    cx, cy = _cursor()
    result = {"ok": True, "x": cx, "y": cy, "ocr": "", "crop_b64": None}
    try:
        if _PIL:
            img = _grab_pil((max(0, cx - 140), max(0, cy - 50), cx + 140, cy + 50))
            boxes = _ocr_on_image(img=img, scale=2)
            result["ocr"] = " ".join(b["word"] for b in boxes)[:400]
            buf = io.BytesIO()
            img.convert("RGB").save(buf, format="JPEG", quality=80)
            result["crop_b64"] = base64.b64encode(buf.getvalue()).decode()
            result["crop_data_url"] = "data:image/jpeg;base64," + result["crop_b64"]
    except Exception as e:
        result["crop_error"] = str(e)
    try:
        ps = (
            "Add-Type -AssemblyName UIAutomationClient; Add-Type -AssemblyName UIAutomationTypes; "
            f"$el = [System.Windows.Automation.AutomationElement]::FromPoint([System.Windows.Point]::new({cx},{cy})); "
            "if ($el) { Write-Output ($el.Current.ControlType.ProgrammaticName + '|' + $el.Current.Name) }"
        )
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True, timeout=10)
        line = r.stdout.strip()
        if "|" in line:
            ctype, cname = line.split("|", 1)
            result["uia_control"] = {"type": ctype, "name": cname}
    except Exception:
        pass
    return result


@tool("uia_find_controls", "Find UI Automation controls by window title / name / type", {"window_title": "string?", "name": "string?", "control_type": "string?"}, category="vision")
def uia_find_controls(window_title=None, name=None, control_type=None):
    ps = (
        "Add-Type -AssemblyName UIAutomationClient; Add-Type -AssemblyName UIAutomationTypes; "
        "$root = [System.Windows.Automation.AutomationElement]::RootElement; "
        "$cond = [System.Windows.Automation.Condition]::TrueCondition; "
        "$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond); "
        "foreach ($w in $wins) { "
        "  $t = $w.Current.Name; "
        f"  if ('{window_title or ''}' -ne '' -and $t -notlike '*{window_title or ''}*') {{ continue }}; "
        "  $els = $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond); "
        "  foreach ($e in $els) { "
        "    $n = $e.Current.Name; $ct = $e.Current.ControlType.ProgrammaticName; "
        f"    if ('{name or ''}' -ne '' -and $n -notlike '*{name or ''}*') {{ continue }}; "
        f"    if ('{control_type or ''}' -ne '' -and $ct -notlike '*{control_type or ''}*') {{ continue }}; "
        "    if (-not $n) { continue }; "
        "    $r = $e.Current.BoundingRectangle; "
        "    Write-Output ($t + '|' + $n + '|' + $ct + '|' + [int]($r.X + $r.Width/2) + '|' + [int]($r.Y + $r.Height/2)) "
        "  } "
        "}"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True, timeout=20)
        hits = []
        for line in r.stdout.splitlines():
            parts = line.strip().split("|")
            if len(parts) == 5:
                hits.append({"window": parts[0], "name": parts[1], "type": parts[2], "x": int(parts[3]), "y": int(parts[4])})
        return {"ok": True, "count": len(hits), "controls": hits[:60]}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("uia_click", "Invoke a real UIA button/control by window title + name", {"window_title": "string?", "name": "string"}, destructive=True, category="vision")
def uia_click(window_title=None, name=None):
    if not name:
        return {"ok": False, "error": "need control name"}
    ps = (
        "Add-Type -AssemblyName UIAutomationClient; Add-Type -AssemblyName UIAutomationTypes; "
        "$root = [System.Windows.Automation.AutomationElement]::RootElement; "
        "$cond = [System.Windows.Automation.Condition]::TrueCondition; "
        "$wins = $root.FindAll([System.Windows.Automation.TreeScope]::Children, $cond); "
        "foreach ($w in $wins) { "
        "  $t = $w.Current.Name; "
        f"  if ('{window_title or ''}' -ne '' -and $t -notlike '*{window_title or ''}*') {{ continue }}; "
        "  $els = $w.FindAll([System.Windows.Automation.TreeScope]::Descendants, $cond); "
        "  foreach ($e in $els) { "
        "    $n = $e.Current.Name; "
        f"    if ($n -like '*{name}*') {{ "
        "      $p = $e.GetCurrentPattern([System.Windows.Automation.InvokePattern]::Pattern); "
        "      if ($p) { $p.Invoke(); Write-Output ('invoked|' + $n) } else { Write-Output ('found_no_invoke|' + $n) } "
        "      exit 0 "
        "    } "
        "  } "
        "}"
        "Write-Output 'not_found'"
    )
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], capture_output=True, text=True, timeout=20)
        out = r.stdout.strip()
        if out.startswith("invoked|"):
            return {"ok": True, "invoked": out.split("|", 1)[1]}
        return {"ok": False, "error": out or "not found"}
    except Exception as e:
        return {"ok": False, "error": str(e)}


@tool("click_text", "Find text via OCR, move mouse, click", {"text": "string"}, destructive=True, category="vision")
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


@tool("click_safe", "Click at (x,y) ONLY if local OCR/color check is safe (expect_text or label_hint)", {"x": "number", "y": "number", "expect_text": "string?", "label_hint": "string?", "force": "bool?"}, destructive=True, category="vision")
def click_safe(x, y, expect_text=None, label_hint=None, force=False):
    x, y = int(x), int(y)
    ctypes.windll.user32.SetCursorPos(x, y)
    time.sleep(0.2)
    danger = ["cancel", "purchase", "buy", "delete", "uninstall", "remove", "close"]
    if not force:
        try:
            if _PIL:
                img = _grab_pil((max(0, x - 100), max(0, y - 40), x + 100, y + 40))
                boxes = _ocr_on_image(img=img, scale=2)
                local = " ".join(b["word"].lower() for b in boxes)
                for d in danger:
                    if d in local and (not expect_text or expect_text.lower() not in local):
                        return {"ok": False, "blocked": True, "reason": f"danger word '{d}' near cursor", "local_ocr": local[:200]}
                if expect_text and expect_text.lower() not in local and not label_hint:
                    return {"ok": False, "blocked": True, "reason": f"expected '{expect_text}' not near cursor", "local_ocr": local[:200]}
        except Exception:
            pass
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.3)
    return {"ok": True, "clicked": {"x": x, "y": y}, "expected": expect_text or label_hint}


@tool("type_into_field", "Find label via OCR, click next to it, type value", {"label": "string", "value": "string"}, destructive=True, category="vision")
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


@tool("verify_click", "Click at (x,y), verify OCR changes / expect_text appears", {"x": "number", "y": "number", "expect_text": "string?"}, destructive=True, category="vision")
def verify_click(x, y, expect_text=None):
    before = " ".join(b["word"].lower() for b in _screen_boxes())
    ctypes.windll.user32.SetCursorPos(int(x), int(y))
    time.sleep(0.05)
    ctypes.windll.user32.mouse_event(2, 0, 0, 0, 0)
    ctypes.windll.user32.mouse_event(4, 0, 0, 0, 0)
    time.sleep(0.7)
    after_boxes = _screen_boxes()
    after = " ".join(b["word"].lower() for b in after_boxes)
    return {"ok": True, "clicked": {"x": int(x), "y": int(y)}, "changed": before != after, "expect_found": bool(expect_text and expect_text.lower() in after), "after_sample": after[:800]}


@tool("wait_for_text", "Wait until text appears on screen (OCR poll)", {"text": "string", "timeout": "number?"}, category="vision")
def wait_for_text(text, timeout=20):
    end = time.time() + int(timeout)
    while time.time() < end:
        res = find_text_on_screen(text)
        if res.get("found"):
            return {"ok": True, "found": True, "best": res["best"], "waited_s": round(int(timeout) - (end - time.time()), 1)}
        time.sleep(1)
    return {"ok": False, "error": f"timeout waiting for text: {text}"}