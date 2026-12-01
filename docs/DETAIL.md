![The agent sees the screen and drives the mouse and keyboard](preview.svg)

# Desktop control

A small, self-contained local MCP server that gives the agent eyes and hands on this Windows machine. It speaks the Model Context Protocol over stdio and is wired into DSH through the built-in MCP client, so its tools show up as `mcp__desktop__*`.

## What it can do

- **See the screen** — `screenshot` captures the whole virtual desktop, one monitor, or a sub-rectangle to a PNG and returns its path and pixel size; `screen_info` reports monitor layout and cursor position.
- **Mouse** — `mouse_move`, `mouse_click`, `mouse_double_click`, `mouse_drag`, `mouse_scroll`, `cursor_position`.
- **Keyboard** — `type_text` (defaults to clipboard-paste, so Chinese/Unicode work), `press_keys` for single keys and hotkeys such as `ctrl+c`.
- **Windows** — `list_windows` lists visible top-level windows with geometry and state; `activate_window` brings a window whose title contains a given string to the front.
- **Clipboard & misc** — `clipboard_get`, `clipboard_set`, `open_path` (opens a file/folder/URL with the OS default app), and `sleep`.

## How to use it

Just ask in plain language: "截个图看看屏幕", "点一下那个按钮", "把这段字打进去". The agent will call the matching tool. Coordinates are absolute screen pixels measured from the top-left; take a screenshot first when unsure where something is.

## Limitations

- Requires an **interactive, unlocked desktop session** — screenshots return the user's real screen.
- For safety, `pyautogui` FAILSAFE is on: slamming the mouse into a screen corner aborts an automated action.
- `type_text` with `method="type"` sends raw keystrokes and only handles ASCII well; keep the default paste method for anything else.
- This gives real control of the local machine. Only enable it when you trust the agent session.

## Requirements

Python 3.9+ with `mcp` (v1), `mss`, `Pillow`, `pyautogui`, `pyperclip`, `pygetwindow`. The bundle points at the project-local virtualenv (`\.venv\Scripts\python.exe`) that already has these installed. (Tested on Windows 11 with Python 3.12.)
