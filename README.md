# dsh-desktop-mcp

![dsh-desktop-mcp — Windows desktop control over MCP](docs/screenshot.svg)

**English** · [中文](#中文说明)

A small, self-contained **Windows desktop-control MCP server** for
**DeepSeek Harness (DSH)**. It lets an agent *see* and *drive*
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
handful of small Python files (`server.py`, `deskops.py`, `helper.py`) with a
few well-known dependencies, so it is easy to audit and drop into any MCP client
that can spawn a stdio server.

## Requirements

- Windows (uses `pyautogui`, `mss`, `pygetwindow`, `os.startfile`).
- Python 3.9+.
- An **interactive, unlocked** desktop session (screenshots and input injection
  need a real session; it will not work over a locked screen).
- **Elevated helper for input.** Windows UIPI blocks input injection from a
  non-elevated process, so mouse / keyboard / activate ops are relayed to a small
  elevated helper (`helper.py`). Screen capture and window listing work without
  it. See [Driving a real desktop](#driving-a-real-desktop-the-elevated-helper).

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

> **Important — replace `&lt;PROJECT_PATH&gt;`.** `cordis.patch.yml` ships with a
> literal placeholder. Before installing, replace **every** `&lt;PROJECT_PATH&gt;`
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

## Driving a real desktop: the elevated helper

On Windows, **input injection** (`SetCursorPos`, `SendInput`,
`SetForegroundWindow`) is silently ignored when the calling process has a lower
integrity level than the foreground window — this is **UIPI** (User Interface
Privilege Isolation). A normal, non-elevated process can therefore *capture the
screen* and *enumerate windows*, but its mouse and keyboard calls do nothing
(and return no error).

So this project splits into two processes:

| Process | Runs as | Responsibility |
| --- | --- | --- |
| `server.py` | normal user (spawned by DSH / your MCP client) | MCP server on stdio. Handles observation tools locally, **relays input tools** to the helper. |
| `helper.py` | **elevated** (UAC once) | Tiny HTTP service on `127.0.0.1:8765` that performs the actual input. |

Observation tools (`screen_info`, `screenshot`, `cursor_position`,
`list_windows`, `clipboard_get`, `sleep`) always work. Input tools (`mouse_*`,
`type_text`, `press_keys`, `activate_window`, `clipboard_set`, `open_path`) only
work when the helper is running; if it is not, `server.py` falls back to the
local (non-elevated) implementation, which usually cannot inject.

The two processes share a random secret in `helper_nonce.txt` (sent as the
`X-Nonce` header) so nothing else on the machine can drive your mouse. Both files
stay local; no data leaves the machine.

### Start the helper

```powershell
.\start-helper.bat
```

It asks for UAC **once** and then keeps running in the background
(`pythonw.exe`, no console). Check that it reports as elevated:

```powershell
$n = Get-Content .\helper_nonce.txt
curl.exe http://127.0.0.1:8765/health -H "X-Nonce: $n"
# => {"ok":true,"elevated":true,"port":8765}
```

Quick relay test from a normal shell:

```powershell
.\.venv\Scripts\python.exe test_helper.py   # prints MOVED if the cursor moved
```

### Auto-start at logon (Task Scheduler)

So you don't approve UAC after every reboot, register an elevated logon task once
in an **Administrator** PowerShell (replace `<PROJECT_PATH>`):

```powershell
$tn  = "dsh-desktop-mcp"
$act = New-ScheduledTaskAction -Execute "<PROJECT_PATH>\.venv\Scripts\pythonw.exe" `
        -Argument '"<PROJECT_PATH>\helper.py"' -WorkingDirectory "<PROJECT_PATH>"
$trg = New-ScheduledTaskTrigger -AtLogOn
$set = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit ([TimeSpan]::Zero)
$prn = New-ScheduledTaskPrincipal -UserId $env:USERNAME -RunLevel Highest
Register-ScheduledTask -TaskName $tn -Action $act -Trigger $trg -Settings $set -Principal $prn -Force
```

Remove it later with:

```powershell
Unregister-ScheduledTask -TaskName dsh-desktop-mcp -Confirm:$false
```

> Don't commit `helper_nonce.txt` — it is already in `.gitignore`.

## Safety

- This grants **real control of your machine** — mouse, keyboard, clipboard,
  files. Only enable it when you trust the agent/session.
- `pyautogui` **FAILSAFE** is on: slam the mouse into a screen corner to abort.
- Some DSH setups run a "read-only external MCP" allow-list. To use the control
  tools you may need to add their names (e.g. `screen_info`, `screenshot`,
  `mouse_*`, `type_text`, ...) to `permissions.mcpReadOnlyTools`.
- Input injection needs the **elevated helper**. Running an elevated helper is a
  real security trade-off — it can move your mouse and type anywhere. Only run it
  when you trust the agent and this session.

## 中文说明

一个用于 **DeepSeek Harness（DSH）** 及任意 MCP 客户端的 Windows 桌面控制 MCP 服务器：截图、鼠标、键盘、窗口、剪贴板，全部通过 **stdio** 接入。由 `server.py` + `deskops.py` + `helper.py` 组成，纯 Python，易于审计。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py --selftest   # 自测：打印屏幕信息、截一张图、统计窗口数
```

作为 DSH bundle 安装时，记得把 `cordis.patch.yml` 里的 `&lt;PROJECT_PATH&gt;` 全部替换成本机检出的绝对路径。

### 提权助手（让桌面"能看又能动"）

Windows 的 UIPI 机制决定：非管理员进程能截图、能列窗口，但鼠标键盘的注入会被静默丢弃。所以本项目拆成两个进程：

- `server.py`：普通权限，MCP 服务本体；观察类工具（截图、窗口、光标读取）本地完成，输入类工具转发给助手；
- `helper.py`：**管理员权限**的常驻小服务（`127.0.0.1:8765`），真正执行鼠标/键盘/窗口操作。

启动助手（只需授权一次 UAC）：`.\start-helper.bat`。

开机自启：在**管理员** PowerShell 里建一个登录时以最高权限运行的计划任务（把 `<PROJECT_PATH>` 换成本机绝对路径，完整命令见英文版 **Auto-start at logon** 一节）。删除用 `Unregister-ScheduledTask -TaskName dsh-desktop-mcp -Confirm:$false`。

`helper_nonce.txt` 是两者共享的随机口令（`X-Nonce` 头），已加入 `.gitignore`，不要提交；数据只在本机回环地址流转。

## License

MIT — see [LICENSE](LICENSE).
