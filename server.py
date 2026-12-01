"""DSH Desktop Control MCP server.

A small, self-contained Model Context Protocol server that lets a DSH agent
see and drive the local Windows desktop: screenshots, mouse, keyboard, window
management and clipboard.

Input tools (mouse/keyboard/activate) are relayed to an ELEVATED resident
helper (helper.py) on 127.0.0.1 when it is running, because Windows UIPI only
lets an elevated process inject input. Observation tools (screenshot, window
list, cursor read) run locally. If the helper is not running, input tools fall
back to the local (usually non-elevated) implementation.

Transport: stdio (default). Run with `python server.py`.
Self-test: `python server.py --selftest` runs a few non-destructive checks.
"""

from __future__ import annotations

import json
import os
import sys

import deskops as ops
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("desktop")

HELPER_URL = os.environ.get("DESKTOP_HELPER_URL", "http://127.0.0.1:8765").rstrip("/")
_HERE = os.path.dirname(os.path.abspath(__file__))
NONCE_FILE = os.path.join(_HERE, "helper_nonce.txt")

# Tools that need input injection -> route to the elevated helper if present.
INPUT_OPS = {
    "mouse_move", "mouse_click", "mouse_double_click", "mouse_drag",
    "mouse_scroll", "type_text", "press_keys", "activate_window",
    "clipboard_set", "open_path",
}


def _nonce() -> str:
    try:
        with open(NONCE_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


def _helper_alive() -> bool:
    try:
        import urllib.request
        req = urllib.request.Request(HELPER_URL + "/health", headers={"X-Nonce": _nonce()})
        with urllib.request.urlopen(req, timeout=0.6) as r:
            return json.loads(r.read()).get("ok") is True
    except Exception:
        return False


def _relay(op: str, **params):
    import urllib.request
    body = json.dumps({"op": op, "args": params}).encode("utf-8")
    req = urllib.request.Request(
        HELPER_URL + "/rpc",
        data=body,
        headers={"Content-Type": "application/json", "X-Nonce": _nonce()},
    )
    with urllib.request.urlopen(req, timeout=25) as r:
        return json.loads(r.read())


def _call(op: str, **params):
    if op in INPUT_OPS and _helper_alive():
        return _relay(op, **params)
    return getattr(ops, op)(**params)


# --- tools -----------------------------------------------------------------
@mcp.tool()
def screen_info() -> dict:
    """Return screen size, virtual multi-monitor layout and current cursor position."""
    return ops.screen_info()


@mcp.tool()
def screenshot(region: list | None = None, monitor: int = 0, filename: str | None = None) -> dict:
    """Capture the screen and save a PNG.

    Args:
        region: optional [left, top, width, height] to capture a sub-rectangle.
        monitor: monitor index (0 = whole virtual desktop; 1..N = specific monitor).
        filename: optional absolute path; otherwise a timestamped file in temp is used.

    Returns: {"ok": true, "path": "<absolute png path>", "width": w, "height": h, "bbox": {...}}
    """
    return ops.screenshot(region=region, monitor=monitor, filename=filename)


@mcp.tool()
def cursor_position() -> dict:
    """Return the current mouse cursor position and screen size."""
    return ops.cursor_position()


@mcp.tool()
def mouse_move(x: int, y: int, duration: float = 0.2) -> dict:
    """Move the mouse cursor to absolute screen coordinates (x, y)."""
    return _call("mouse_move", x=x, y=y, duration=duration)


@mcp.tool()
def mouse_click(x: int | None = None, y: int | None = None, button: str = "left", clicks: int = 1, interval: float = 0.1) -> dict:
    """Click the mouse. If x/y given, move there first. button = left|right|middle."""
    return _call("mouse_click", x=x, y=y, button=button, clicks=clicks, interval=interval)


@mcp.tool()
def mouse_double_click(x: int | None = None, y: int | None = None, button: str = "left") -> dict:
    """Double-click the mouse at (x, y) or the current position."""
    return _call("mouse_double_click", x=x, y=y, button=button)


@mcp.tool()
def mouse_drag(from_x: int, from_y: int, to_x: int, to_y: int, duration: float = 0.4, button: str = "left") -> dict:
    """Press, drag from one point to another, then release."""
    return _call("mouse_drag", from_x=from_x, from_y=from_y, to_x=to_x, to_y=to_y, duration=duration, button=button)


@mcp.tool()
def mouse_scroll(clicks: int, x: int | None = None, y: int | None = None) -> dict:
    """Scroll the wheel. Positive = up, negative = down. Optional x/y to position first."""
    return _call("mouse_scroll", clicks=clicks, x=x, y=y)


@mcp.tool()
def type_text(text: str, method: str = "paste") -> dict:
    """Type text at the current focus.

    method="paste" (default) sets the clipboard and presses Ctrl+V — reliable for
    Chinese/Unicode. method="type" uses keystroke synthesis (ASCII only, slower).
    """
    return _call("type_text", text=text, method=method)


@mcp.tool()
def press_keys(keys: str) -> dict:
    """Press a key or hotkey. Examples: "enter", "esc", "ctrl+c", "alt+tab", "ctrl+shift+s"."""
    return _call("press_keys", keys=keys)


@mcp.tool()
def list_windows() -> dict:
    """List visible top-level windows with title, geometry, active/minimized state."""
    return ops.list_windows()


@mcp.tool()
def activate_window(title: str) -> dict:
    """Bring the first window whose title contains `title` (case-insensitive) to the front."""
    return _call("activate_window", title=title)


@mcp.tool()
def clipboard_get() -> dict:
    """Read the current clipboard text."""
    return ops.clipboard_get()


@mcp.tool()
def clipboard_set(text: str) -> dict:
    """Write text to the clipboard."""
    return _call("clipboard_set", text=text)


@mcp.tool()
def open_path(path: str) -> dict:
    """Open a file, folder or URL with the OS default application (os.startfile)."""
    return _call("open_path", path=path)


@mcp.tool()
def sleep(seconds: float) -> dict:
    """Wait for a number of seconds (max 30)."""
    return ops.sleep(seconds)


# --- entrypoint ------------------------------------------------------------
def _selftest() -> int:
    print("== desktop-mcp self-test ==")
    print("pyautogui:", ops.PYAUTOGUI_OK, "" if ops.PYAUTOGUI_OK else ops.PYAUTOGUI_ERR)
    print("helper alive:", _helper_alive())
    print("screen_info:", json.dumps(ops.screen_info(), ensure_ascii=False))
    shot = ops.screenshot(filename=os.path.join(ops.SHOT_DIR, "selftest.png"))
    print("screenshot:", shot)
    print("windows count:", ops.list_windows()["count"])
    print("== ok ==")
    return 0


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        raise SystemExit(_selftest())
    mcp.run()
