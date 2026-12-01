"""Local smoke test for the elevated helper (run from a normal, non-elevated shell).

If the helper is up and elevated, this moves the real cursor to (600, 400) and
back, proving the relay path works from a non-elevated process.
"""
import json
import os
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
NONCE = open(os.path.join(HERE, "helper_nonce.txt"), encoding="utf-8").read().strip()
BASE = "http://127.0.0.1:8765"


def call(path, data=None):
    body = json.dumps(data).encode("utf-8") if data is not None else None
    req = urllib.request.Request(
        BASE + path,
        data=body,
        headers={"Content-Type": "application/json", "X-Nonce": NONCE},
    )
    with urllib.request.urlopen(req, timeout=5) as r:
        return json.loads(r.read())


if __name__ == "__main__":
    print("health:", call("/health"))
    before = call("/rpc", {"op": "cursor_position", "args": {}})
    print("before:", before)
    moved = call("/rpc", {"op": "mouse_move", "args": {"x": 600, "y": 400, "duration": 0.2}})
    print("move ->", moved)
    after = call("/rpc", {"op": "cursor_position", "args": {}})
    print("after:", after)
    print("MOVED" if after["cursor"] != before["cursor"] else "NO-CHANGE")
