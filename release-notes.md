## dsh-desktop-mcp v1.0.0

首个公开版本 — 一个小巧、自包含的 **Windows 桌面控制 MCP 服务器**（stdio，单文件 Python），供 DeepSeek Harness 及任意 MCP 客户端使用。

First public release — a small, self-contained **Windows desktop-control MCP server** (stdio, single Python file) for DeepSeek Harness and any MCP client.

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

- 单文件 `server.py`（~280 行），依赖只有 `mcp<2`、`mss`、`Pillow`、`pyautogui`、`pyperclip`、`pygetwindow`，易审计、易接入
- 钉住 `mcp<2`：`mcp` 2.x 把 `FastMCP` 改名为 `MCPServer`，本项目走 1.x 线
- `type_text` 默认走剪贴板粘贴，中文 / Unicode 输入可靠
- `pyautogui.FAILSAFE` 开启：把鼠标甩到屏幕角落即可中止自动化
- 既能独立运行，也能作为 DSH bundle 安装（记得替换 `cordis.patch.yml` 里的 `&lt;PROJECT_PATH&gt;`）

### 快速开始 / Quick start

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe server.py --selftest   # 自测：打印屏幕信息、截一张图、统计窗口数
```

### 说明 / Notes

- 需要**已解锁的交互式桌面会话**；锁屏状态下截图和输入注入都不可用。
- 这会给智能体对本机的真实控制权（鼠标、键盘、剪贴板、文件），仅在你信任该会话时启用。
- 部分 DSH / 客户端有「外部 MCP 只读白名单」，要在其中放行控制类工具名才能用。

**Full Changelog**: https://github.com/XeunwMu/dsh-desktop-mcp/commits/v1.0.0
