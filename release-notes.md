## dsh-desktop-mcp v1.0.0

首个公开版本 — 一个小巧、自包含的 **Windows 桌面控制 MCP 服务器**（stdio，纯 Python），供 DeepSeek Harness 及任意 MCP 客户端使用。

First public release — a small, self-contained **Windows desktop-control MCP server** (stdio, pure Python) for DeepSeek Harness and any MCP client.

### 工具 / Tools (16)

| Tool | 作用 |
| --- | --- |
| `screenshot` | 截图（整屏 / 单显示器 / 指定区域）保存为 PNG |
| `screen_info` | 分辨率、显示器布局、光标位置 |
| `cursor_position` | 当前光标位置 + 屏幕尺寸 |
| `mouse_move` / `mouse_click` / `mouse_double_click` / `mouse_drag` / `mouse_scroll` | 鼠标移动、点击、双击、拖拽、滚轮 |
| `type_text` | 在当前焦点输入文字（默认剪贴板粘贴，中文/Unicode 可靠） |
| `press_keys` | 按键 / 快捷键，如 `enter`、`ctrl+c`、`alt+tab` |
| `list_windows` | 列出可见的顶层窗口及几何信息 |
| `activate_window` | 按标题子串把窗口切到前台 |
| `clipboard_get` / `clipboard_set` | 读 / 写剪贴板 |
| `open_path` | 用系统默认程序打开文件 / 文件夹 / URL |
| `sleep` | 等待指定秒数 |

### 亮点 / Highlights

- 小巧的纯 Python 实现（`server.py` + `deskops.py` + `helper.py`），依赖只有 `mcp<2`、`mss`、`Pillow`、`pyautogui`、`pyperclip`、`pygetwindow`，易审计、易接入
- 钉住 `mcp<2`：`mcp` 2.x 把 `FastMCP` 改名为 `MCPServer`，本项目走 1.x 线
- `type_text` 默认走剪贴板粘贴，中文 / Unicode 输入可靠
- `pyautogui.FAILSAFE` 开启：把鼠标甩到屏幕角落即可中止自动化
- 既能独立运行，也能作为 DSH bundle 安装（记得替换 `cordis.patch.yml` 里的 `&lt;PROJECT_PATH&gt;`）

### 提权助手 / Elevated helper

Windows 的 **UIPI** 下，非管理员进程能截图、列窗口，但鼠标/键盘注入会被静默丢弃。所以本项目由两部分组成：`server.py`（普通权限，MCP 本体；观察类工具本地执行，输入类工具转发）＋ `helper.py`（**管理员**常驻小服务，`127.0.0.1:8765`，真正执行输入）。两者用 `helper_nonce.txt` 里的随机口令（`X-Nonce` 请求头）互认，数据只在本机回环地址流转。

```powershell
.\start-helper.bat                          # 授权一次 UAC，随后常驻后台（pythonw，无窗口）
.\.venv\Scripts\python.exe test_helper.py   # 冒烟测试：光标被移动就打印 MOVED
```

开机自启：在**管理员** PowerShell 里建一个「登录时以最高权限运行」的计划任务（`New-ScheduledTaskAction/-Trigger/-Settings/-Principal` + `Register-ScheduledTask`，完整命令见 README 的 **Auto-start at logon** 一节）；卸载用 `Unregister-ScheduledTask -TaskName dsh-desktop-mcp -Confirm:$false`。

> 输入类工具（`mouse_*`、`type_text`、`press_keys`、`activate_window`、`clipboard_set`、`open_path`）需要这个提权助手；只做截图、列窗口、读光标则不需要。`helper_nonce.txt` 已在 `.gitignore`，不要提交。

### 快速开始 / Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py --selftest   # 自测：打印屏幕信息、截一张图、统计窗口数
```

### 说明 / Notes

- 需要**已解锁的交互式桌面会话**；锁屏状态下截图和输入注入都不可用。
- **输入类工具需要提权助手**（`helper.py`，管理员权限）才能真正"动"；只截图 / 列窗口不需要。
- 这会给智能体对本机的真实控制权（鼠标、键盘、剪贴板、文件），仅在你信任该会话时启用。
- 部分 DSH / 客户端有「外部 MCP 只读白名单」，要在其中放行控制类工具名才能用。

**Full Changelog**: https://github.com/XeunwMu/dsh-desktop-mcp/commits/v1.0.0
