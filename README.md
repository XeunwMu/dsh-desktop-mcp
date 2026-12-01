# dsh-desktop-mcp

![dsh-desktop-mcp — Windows desktop control over MCP](docs/screenshot.svg)

A small, self-contained **Windows desktop-control MCP server** for
[DeepSeek Harness (DSH)](https://github.com). It lets an agent *see* and *drive*
the local desktop over the Model Context Protocol (MCP) via **stdio**.

Once connected, the tools show up as `mcp__desktop__*`:

| Tool | What it does |
| --- | --- |
| `screen_info` | Screen size, monitor layout, cursor position |
| `screenshot` | Capture the screen (full / one monitor / a region) to a PNG |
| `cursor_position` | Current cursor position + screen size |
| `mouse_move` | Move the cursor to `(x, y)` |
| `mouse_click` / `mouse_double_click` | Click at `(x, y)` or the current position |
| `mouse_drag` | Press, drag from A to B, release |
| `mouse_scroll` | Scroll the wheel (positive = up) |
| `type_text` | Type / paste text at the current focus (Unicode-safe via clipboard) |
| `press_keys` | Press a key or hotkey, e.g. `enter`, `ctrl+c`, `alt+tab` |
| `list_windows` | List visible top-level windows |
| `activate_window` | Bring a window (by title substring) to the front |
| `clipboard_get` / `clipboard_set` | Read / write the clipboard |
| `open_path` | Open a file, folder or URL with the OS default app |
| `sleep` | Wait N seconds |

## Why

Most desktop-automation bridges assume a full Node/browser stack. This one is a
single ~280-line Python file with a handful of well-known dependencies, so it is
easy to audit and drop into any MCP client that can spawn a stdio server.

## Requirements

- Windows (uses `pyautogui`, `mss`, `pygetwindow`, `os.startfile`).
- Python 3.9+.
- An **interactive, unlocked** desktop session (screenshots and input injection
  need a real session; it will not work over a locked screen).

## Install (standalone)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

> `requirements.txt` pins `mcp<2` because `mcp` 2.x renamed `FastMCP` to
> `MCPServer`; this project targets the 1.x line.

Run the server (stdio):

```powershell
.\.venv\Scripts\python.exe server.py
```

Self-test (a few non-destructive checks — prints screen info, takes one
screenshot to the temp dir, counts windows):

```powershell
.\.venv\Scripts\python.exe server.py --selftest
```

## Use with DeepSeek Harness (as a bundle)

This repo can also be installed as a DSH bundle. `package.json` declares a
`dsh.bundle.patch` and `cordis.patch.yml` registers the MCP client row.

> **Important — replace `<PROJECT_PATH>`.** `cordis.patch.yml` ships with a
> literal placeholder. Before installing, replace **every** `<PROJECT_PATH>`
> with the absolute path of this checkout on your machine (Windows form uses
> backslashes). The path must point at the folder that contains `server.py`,
> and `.venv\Scripts\python.exe` must exist there (see the install step above).
>
> Example — if you cloned into `C:\Users\you\Desktop\dsh-desktop-mcp`, the row
> becomes:
>
> ```yaml
> command: 'C:\Users\you\Desktop\dsh-desktop-mcp\.venv\Scripts\python.exe'
> args:
>   - 'C:\Users\you\Desktop\dsh-desktop-mcp\server.py'
> cwd: 'C:\Users\you\Desktop\dsh-desktop-mcp'
> ```
>
> Then install the folder itself (not a package on npm) through DSH's plugin
> manager — point it at the checkout directory.

The resulting patch row looks like this (placeholders shown unexpanded):

```yaml
- insert:
    - id: dsh-desktop-mcp
      name: '@deepseek-ai/dsh-mcp-client'
      config:
        serverName: desktop
        transport: stdio
        command: '<PROJECT_PATH>\.venv\Scripts\python.exe'
        args:
          - '<PROJECT_PATH>\server.py'
        cwd: '<PROJECT_PATH>'
        failOnStartupError: true
        toolCallTimeoutMs: 120000
```

## Use with any other MCP client

Add a stdio server entry, e.g. for a typical JSON config:

```json
{
  "mcpServers": {
    "desktop": {
      "command": "C:\\path\\to\\.venv\\Scripts\\python.exe",
      "args": ["C:\\path\\to\\server.py"]
    }
  }
}
```

## Safety

- This grants **real control of your machine** — mouse, keyboard, clipboard,
  files. Only enable it when you trust the agent/session.
- `pyautogui` **FAILSAFE** is on: slam the mouse into a screen corner to abort.
- Some DSH setups run a "read-only external MCP" allow-list. To use the control
  tools you may need to add their names (e.g. `screen_info`, `screenshot`,
  `mouse_*`, `type_text`, ...) to `permissions.mcpReadOnlyTools`.

## License

MIT — see [LICENSE](LICENSE).
