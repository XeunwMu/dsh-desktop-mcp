"""Elevated resident helper for dsh-desktop-mcp.

Why this exists: on this machine, input injection (SetCursorPos / SendInput /
SetForegroundWindow) only works from an ELEVATED process (UIPI). The MCP server
that DSH spawns runs non-elevated, so it can only observe. This helper runs
elevated (UAC once) and exposes the input operations over 127.0.0.1 HTTP; the
MCP server relays to it.

Security: binds 127.0.0.1 only, requires the shared nonce in helper_nonce.txt
(sent as the `X-Nonce` header). Nothing leaves the machine.

Run:  start-helper.bat   (self-elevates via UAC)
Stop: kill the pythonw process in Task Manager.
"""

from __future__ import annotations

import ctypes
import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

import deskops as ops

HOST = "127.0.0.1"
PORT = int(os.environ.get("DESKTOP_HELPER_PORT", "8765"))
_HERE = os.path.dirname(os.path.abspath(__file__))
NONCE_FILE = os.path.join(_HERE, "helper_nonce.txt")
LOG_FILE = os.path.join(_HERE, "helper.log")


def _read_nonce() -> str:
    try:
        with open(NONCE_FILE, "r", encoding="utf-8") as f:
            return f.read().strip()
    except Exception:
        return ""


NONCE = _read_nonce()


class _POINT(ctypes.Structure):
    _fields_ = [("x", ctypes.c_long), ("y", ctypes.c_long)]


def can_inject() -> bool:
    """Best-effort check that this process may inject input (i.e. is elevated)."""
    try:
        u = ctypes.windll.user32
        p = _POINT()
        u.GetCursorPos(ctypes.byref(p))
        return bool(u.SetCursorPos(p.x, p.y))
    except Exception:
        return False


def _log(msg: str) -> None:
    try:
        with open(LOG_FILE, "a", encoding="utf-8") as f:
            f.write(msg + "\n")
    except Exception:
        pass


class Handler(BaseHTTPRequestHandler):
    server_version = "dsh-desktop-helper/1.0"

    def log_message(self, *args):  # silence default stderr logging
        pass

    def _send(self, code: int, obj) -> None:
        data = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _ok(self) -> bool:
        if not NONCE:
            return True
        return self.headers.get("X-Nonce") == NONCE

    def do_GET(self):
        if self.path.rstrip("/") == "/health":
            if not self._ok():
                return self._send(403, {"ok": False, "error": "bad nonce"})
            return self._send(200, {"ok": True, "elevated": can_inject(), "port": PORT})
        return self._send(404, {"ok": False, "error": "not found"})

    def do_POST(self):
        if self.path.rstrip("/") != "/rpc":
            return self._send(404, {"ok": False, "error": "not found"})
        if not self._ok():
            return self._send(403, {"ok": False, "error": "bad nonce"})
        try:
            n = int(self.headers.get("Content-Length", "0"))
            req = json.loads(self.rfile.read(n) or b"{}")
        except Exception as e:
            return self._send(400, {"ok": False, "error": f"bad request: {e}"})
        op = req.get("op")
        args = req.get("args") or {}
        fn = getattr(ops, op, None)
        if not callable(fn) or op.startswith("_"):
            return self._send(400, {"ok": False, "error": f"unknown op {op!r}"})
        try:
            return self._send(200, fn(**args))
        except Exception as e:  # keep the helper alive on any op error
            _log(f"op {op} failed: {e}")
            return self._send(500, {"ok": False, "error": str(e)})


def main() -> int:
    if not NONCE:
        _log("WARNING: helper_nonce.txt missing/empty — running without check (localhost only).")
    elevated = can_inject()
    _log(f"start port={PORT} elevated={elevated}")
    print(f"dsh-desktop-helper on http://{HOST}:{PORT}  elevated={elevated}", flush=True)
    if not elevated:
        print("WARNING: cannot inject input — launch me elevated (UAC).", flush=True)
    httpd = ThreadingHTTPServer((HOST, PORT), Handler)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
