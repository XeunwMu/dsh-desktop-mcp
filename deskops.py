"""Pure desktop operations shared by server.py (MCP, per-user) and helper.py
(elevated resident helper).

All functions are plain Python (no MCP). Input-injection functions only work
when the caller is launched elevated (UIPI); the helper runs elevated for
exactly that reason.
"""

from __future__ import annotations

import os
import time
import tempfile

import mss
from PIL import Image

try:
    import pyautogui

    pyautogui.FAILSAFE = True
    pyautogui.PAUSE = 0.02
    PYAUTOGUI_OK = True
    PYAUTOGUI_ERR = ""
except Exception as _e:  # pragma: no cover
    PYAUTOGUI_OK = False
    PYAUTOGUI_ERR = str(_e)

try:
    import pyperclip
except Exception:  # pragma: no cover
    pyperclip = None

try:
    import pygetwindow as gw
except Exception:  # pragma: no cover
    gw = None

SHOT_DIR = os.path.join(tempfile.gettempdir(), "dsh-desktop-mcp")
os.makedirs(SHOT_DIR, exist_ok=True)


def _need():
    if not PYAUTOGUI_OK:
        raise RuntimeError(f"pyautogui unavailable: {PYAUTOGUI_ERR}")


def _grab(monitor=0, region=None):
    with mss.mss() as sct:
        if region:
            left, top, width, height = [int(v) for v in region]
            bbox = {"left": left, "top": top, "width": width, "height": height}
        else:
            mons = sct.monitors
            bbox = mons[monitor if 0 <= monitor < len(mons) else 0]
        raw = sct.grab(bbox)
        img = Image.frombytes("RGB", raw.size, raw.rgb)
        return img, dict(bbox)


def screen_info():
    with mss.mss() as sct:
        monitors = sct.monitors
    info = {"monitors": monitors, "monitor_count": len(monitors) - 1}
    if PYAUTOGUI_OK:
        info["cursor"] = list(pyautogui.position())
        info["screen_size"] = list(pyautogui.size())
    return info


def screenshot(region=None, monitor=0, filename=None):
    img, bbox = _grab(monitor=monitor, region=region)
    if filename:
        path = os.path.abspath(filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
    else:
        path = os.path.join(SHOT_DIR, f"shot_{int(time.time()*1000)}.png")
    img.save(path)
    return {"ok": True, "path": path, "width": img.width, "height": img.height, "bbox": bbox}


def cursor_position():
    _need()
    return {"cursor": list(pyautogui.position()), "screen_size": list(pyautogui.size())}


def mouse_move(x, y, duration=0.2):
    _need()
    pyautogui.moveTo(x, y, duration=duration)
    return {"ok": True, "cursor": list(pyautogui.position())}


def mouse_click(x=None, y=None, button="left", clicks=1, interval=0.1):
    _need()
    if x is not None and y is not None:
        pyautogui.moveTo(x, y)
    pyautogui.click(button=button, clicks=clicks, interval=interval)
    return {"ok": True, "cursor": list(pyautogui.position()), "button": button, "clicks": clicks}


def mouse_double_click(x=None, y=None, button="left"):
    _need()
    if x is not None and y is not None:
        pyautogui.moveTo(x, y)
    pyautogui.doubleClick(button=button)
    return {"ok": True, "cursor": list(pyautogui.position())}


def mouse_drag(from_x, from_y, to_x, to_y, duration=0.4, button="left"):
    _need()
    pyautogui.moveTo(from_x, from_y)
    pyautogui.dragTo(to_x, to_y, duration=duration, button=button)
    return {"ok": True, "cursor": list(pyautogui.position())}


def mouse_scroll(clicks, x=None, y=None):
    _need()
    if x is not None and y is not None:
        pyautogui.moveTo(x, y)
    pyautogui.scroll(clicks)
    return {"ok": True, "clicks": clicks}


def type_text(text, method="paste"):
    _need()
    if method == "type":
        pyautogui.write(text, interval=0.02)
        return {"ok": True, "method": "type", "length": len(text)}
    if pyperclip is None:
        raise RuntimeError("pyperclip unavailable; cannot paste")
    pyperclip.copy(text)
    time.sleep(0.05)
    pyautogui.hotkey("ctrl", "v")
    time.sleep(0.05)
    return {"ok": True, "method": "paste", "length": len(text)}


def press_keys(keys):
    _need()
    parts = [k.strip() for k in keys.split("+") if k.strip()]
    if not parts:
        raise ValueError("empty keys")
    if len(parts) == 1:
        pyautogui.press(parts[0])
    else:
        pyautogui.hotkey(*parts)
    return {"ok": True, "keys": parts}


def list_windows():
    if gw is None:
        raise RuntimeError("pygetwindow unavailable")
    out = []
    for w in gw.getAllWindows():
        if not w.title:
            continue
        try:
            out.append({
                "title": w.title,
                "left": w.left, "top": w.top,
                "width": w.width, "height": w.height,
                "isActive": bool(w.isActive),
                "isMinimized": bool(w.isMinimized),
            })
        except Exception:
            continue
    return {"count": len(out), "windows": out}


def activate_window(title):
    if gw is None:
        raise RuntimeError("pygetwindow unavailable")
    matches = [w for w in gw.getAllWindows() if w.title and title.lower() in w.title.lower()]
    if not matches:
        return {"ok": False, "error": f"no window matching {title!r}"}
    w = matches[0]
    try:
        if w.isMinimized:
            w.restore()
        w.activate()
        return {"ok": True, "title": w.title}
    except Exception as e:  # pragma: no cover
        return {"ok": False, "error": str(e), "title": w.title}


def clipboard_get():
    if pyperclip is None:
        raise RuntimeError("pyperclip unavailable")
    return {"text": pyperclip.paste()}


def clipboard_set(text):
    if pyperclip is None:
        raise RuntimeError("pyperclip unavailable")
    pyperclip.copy(text)
    return {"ok": True, "length": len(text)}


def open_path(path):
    try:
        os.startfile(path)  # type: ignore[attr-defined]
        return {"ok": True, "path": path}
    except Exception as e:
        return {"ok": False, "error": str(e), "path": path}


def sleep(seconds):
    seconds = max(0.0, min(float(seconds), 30.0))
    time.sleep(seconds)
    return {"ok": True, "slept": seconds}
