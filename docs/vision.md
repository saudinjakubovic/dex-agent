# Vision & UI automation

Dex Agent gives the AI eyes (for vision-capable models) and hands (mouse/keyboard/UI Automation) on Windows.

## Screenshot + vision

- `capture_screen_vision {"max_width":1280,"brighten":false}` → returns `image_b64`/`data_url`, `cursor {x,y}`, `ocr_sample`. The deck renders the thumbnail inline; base64 is stripped before sending to chat to avoid context limits.
- `screenshot_region {x1,y1,x2,y2}` → save a crop.
- `ocr_crop {x1,y1,x2,y2,scale:3}` → crop + autocontrast + invert dark + scale 3× + Windows OCR → words with screen coords.
- `screen_ocr {}` → full-screen OCR.
- `find_text_on_screen {"text":"Install","region":[...]}` → coords `(x,y)`.

## Windows UI Automation (native apps)

- `uia_find_controls {"window_title":"...","name":"...","control_type":"Button"}` → real buttons/controls with coordinates.
- `uia_click {"window_title":"...","name":"Install"}` → invokes `InvokePattern`, exact button, never hits Cancel.

## CEF / Electron / dark UIs (Steam, installers, games)

`uia_find_controls` returns 0 and OCR may fail on dark/translucent windows. Fallback chain:

1. `ocr_crop` on the dialog rect (autocontrast + invert + 3× scale).
2. `find_button_by_color {"color":"steam_blue"|"green"|"red"|"white"|"#hex","region":[...]}` → connected-component color blobs, returns `blobs`, `top_center`, preview crop + OCR of top blob.
3. `hover_scan_grid {x1,y1,x2,y2,target_text:"Install",step:80}` → sweep grid, OCR each cell, return matches.
4. `hover_and_read {x,y}` → cursor crop + OCR + UIA control under cursor.
5. `click_safe {x,y, expect_text:"Install"}` → refuses if local OCR near cursor contains `cancel/purchase/delete/...`.
6. `verify_click {x,y, expect_text}` → clicks then re-OCRs to verify screen changed / expected text appeared.
7. `wait_for_text {"text":"Finished","timeout":30}` → poll OCR until text appears.

## Input

- `mouse_move {x,y}`, `mouse_click {}`, `type_text {"text":"..."}`, `send_keys {"keys":"{ENTER}"}`
- `focus_window {"name":"..."}` — bring window to front
- `list_windows {}` — visible top-level windows
- `focus_and_type {"window_title":"...","text":"..."}` — focus + type in one call
- `speak {"text":"..."}` — Windows SAPI TTS
