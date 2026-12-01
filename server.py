"""DSH Desktop Control MCP server.

A small, self-contained Model Context Protocol server that lets a DSH agent
see and drive the local Windows desktop: screenshots, mouse, keyboard,
window management and clipboard.

Transport: stdio (default). Run with `python server.py`.
Self-test: `python server.py --selftest` runs a few non-destructive checks.
"""

from __future__ import annotations

import os
import sys
import time
import json
import tempfile

# --- third-party imports (installed in the venv) ---------------------------
import mss
from PIL import Image

try:
    import pyautogui

    pyautogui.FAILSAFE = True  # slam mouse into a screen corner to abort
    pyautogui.PAUSE = 0.02
    _PYAUTOGUI_OK = True
except Exception as _e:  # pragma: no cover
    _PYAUTOGUI_OK = False
    _PYAUTOGUI_ERR = str(_e)

try:
    import pyperclip
except Exception:  # pragma: no cover
    pyperclip = None

try:
    import pygetwindow as gw
except Exception:  # pragma: no cover
    gw = None

from mcp.server.fastmcp import FastMCP

mcp = FastMCP("desktop")

SHOT_DIR = os.path.join(tempfile.gettempdir(), "dsh-desktop-mcp")
os.makedirs(SHOT_DIR, exist_ok=True)


# --- helpers ---------------------------------------------------------------
def _need_pyautogui():
    if not _PYAUTOGUI_OK:
        raise RuntimeError(f"pyautogui unavailable: {_PYAUTOGUI_ERR}")


def _grab(monitor: int = 0, region: list | None = None):
    """Return (PIL.Image, bbox_dict). region = [left, top, width, height]."""
    with mss.mss() as sct:
        if region:
            left, top, width, height = [int(v) for v in region]
            bbox = {"left": left, "top": top, "width": width, "height": height}
        else:
            mons = sct.monitors
            idx = monitor if 0 <= monitor < len(mons) else 0
            bbox = mons[idx]
        raw = sct.grab(bbox)
        img = Image.frombytes("RGB", raw.size, raw.rgb)
        return img, dict(bbox)


# --- tools -----------------------------------------------------------------
@mcp.tool()
def screen_info() -> dict:
    """Return screen size, virtual multi-monitor layout and current cursor position."""
    with mss.mss() as sct:
        monitors = sct.monitors
    info = {"monitors": monitors, "monitor_count": len(monitors) - 1}
    if _PYAUTOGUI_OK:
        info["cursor"] = list(pyautogui.position())
        info["screen_size"] = list(pyautogui.size())
    return info


@mcp.tool()
def screenshot(region: list | None = None, monitor: int = 0, filename: str | None = None) -> dict:
    """Capture the screen and save a PNG.

    Args:
        region: optional [left, top, width, height] to capture a sub-rectangle.
        monitor: monitor index (0 = whole virtual desktop; 1..N = specific monitor).
        filename: optional absolute path; otherwise a timestamped file in temp is used.

    Returns: {"ok": true, "path": "<absolute png path>", "width": w, "height": h, "bbox": {...}}
    """
    img, bbox = _grab(monitor=monitor, region=region)
    if filename:
        path = os.path.abspath(filename)
        os.makedirs(os.path.dirname(path), exist_ok=True)
    else:
        path = os.path.join(SHOT_DIR, f"shot_{int(time.time()*1000)}.png")
    img.save(path)
    return {"ok": True, "path": path, "width": img.width, "height": img.height, "bbox": bbox}


@mcp.tool()
def cursor_position() -> dict:
    """Return the current mouse cursor position and screen size."""
    _need_pyautogui()
    return {"cursor": list(pyautogui.position()), "screen_size": list(pyautogui.size())}


@mcp.tool()
def mouse_move(x: int, y: int, duration: float = 0.2) -> dict:
    """Move the mouse cursor to absolute screen coordinates (x, y)."""
    _need_pyautogui()
    pyautogui.moveTo(x, y, duration=duration)
    return {"ok": True, "cursor": list(pyautogui.position())}


@mcp.tool()
def mouse_click(x: int | None = None, y: int | None = None, button: str = "left", clicks: int = 1, interval: float = 0.1) -> dict:
    """Click the mouse. If x/y given, move there first. button = left|right|middle."""
    _need_pyautogui()
    if x is not None and y is not None:
        pyautogui.moveTo(x, y)
    pyautogui.click(button=button, clicks=clicks, interval=interval)
    return {"ok": True, "cursor": list(pyautogui.position()), "button": button, "clicks": clicks}


@mcp.tool()
def mouse_double_click(x: int | None = None, y: int | None = None, button: str = "left") -> dict:
    """Double-click the mouse at (x, y) or the current position."""
    _need_pyautogui()
    if x is not None and y is not None:
        pyautogui.moveTo(x, y)
    pyautogui.doubleClick(button=button)
    return {"ok": True, "cursor": list(pyautogui.position())}


@mcp.tool()
def mouse_drag(from_x: int, from_y: int, to_x: int, to_y: int, duration: float = 0.4, button: str = "left") -> dict:
    """Press, drag from one point to another, then release."""
    _need_pyautogui()
    pyautogui.moveTo(from_x, from_y)
    pyautogui.dragTo(to_x, to_y, duration=duration, button=button)
    return {"ok": True, "cursor": list(pyautogui.position())}


@mcp.tool()
def mouse_scroll(clicks: int, x: int | None = None, y: int | None = None) -> dict:
    """Scroll the wheel. Positive = up, negative = down. Optional x/y to position first."""
    _need_pyautogui()
    if x is not None and y is not None:
        pyautogui.moveTo(x, y)
    pyautogui.scroll(clicks)
    return {"ok": True, "clicks": clicks}


@mcp.tool()
def type_text(text: str, method: str = "paste") -> dict:
    """Type text at the current focus.

    method="paste" (default) sets the clipboard and presses Ctrl+V — reliable for
    Chinese/Unicode. method="type" uses keystroke synthesis (ASCII only, slower).
    """
    _need_pyautogui()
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


@mcp.tool()
def press_keys(keys: str) -> dict:
    """Press a key or hotkey. Examples: "enter", "esc", "ctrl+c", "alt+tab", "ctrl+shift+s"."""
    _need_pyautogui()
    parts = [k.strip() for k in keys.split("+") if k.strip()]
    if not parts:
        raise ValueError("empty keys")
    if len(parts) == 1:
        pyautogui.press(parts[0])
    else:
        pyautogui.hotkey(*parts)
    return {"ok": True, "keys": parts}


@mcp.tool()
def list_windows() -> dict:
    """List visible top-level windows with title, geometry, active/minimized state."""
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


@mcp.tool()
def activate_window(title: str) -> dict:
    """Bring the first window whose title contains `title` (case-insensitive) to the front."""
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


@mcp.tool()
def clipboard_get() -> dict:
    """Read the current clipboard text."""
    if pyperclip is None:
        raise RuntimeError("pyperclip unavailable")
    return {"text": pyperclip.paste()}


@mcp.tool()
def clipboard_set(text: str) -> dict:
    """Write text to the clipboard."""
    if pyperclip is None:
        raise RuntimeError("pyperclip unavailable")
    pyperclip.copy(text)
    return {"ok": True, "length": len(text)}


@mcp.tool()
def open_path(path: str) -> dict:
    """Open a file, folder or URL with the OS default application (os.startfile)."""
    try:
        os.startfile(path)  # type: ignore[attr-defined]
        return {"ok": True, "path": path}
    except Exception as e:
        return {"ok": False, "error": str(e), "path": path}


@mcp.tool()
def sleep(seconds: float) -> dict:
    """Wait for a number of seconds (max 30)."""
    seconds = max(0.0, min(float(seconds), 30.0))
    time.sleep(seconds)
    return {"ok": True, "slept": seconds}


# --- entrypoint ------------------------------------------------------------
def _selftest() -> int:
    print("== desktop-mcp self-test ==")
    print("pyautogui:", _PYAUTOGUI_OK, "" if _PYAUTOGUI_OK else _PYAUTOGUI_ERR)
    print("pyperclip:", pyperclip is not None, " pygetwindow:", gw is not None)
    print("screen_info:", json.dumps(screen_info(), ensure_ascii=False))
    shot = screenshot(filename=os.path.join(SHOT_DIR, "selftest.png"))
    print("screenshot:", shot)
    print("windows count:", list_windows()["count"])
    print("== ok ==")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(_selftest())
    mcp.run()
