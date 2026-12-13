# Forge Macro

Screen-reading macro for the Roblox game "The Forge" (Eclipse Temple rock field). It only reads
the screen and presses keys/mouse; it never touches the Roblox client. Personal project, kept on
GitHub (private): `main` = working version, `dev` = being worked on.

## Direction (hybrid)
- AutoHotkey v2 runs the macro: hotkeys, main loop, walking, menus, selling, OCR reads.
- Python is only the vision helper: finding rocks and ores, tracking movement.
- AHK starts the Python helper once and they talk in JSON, one message per line
  (AHK sends a request on stdin, Python answers on stdout). Keep that format documented in docs/protocol.md.
- Port to AHK one feature at a time; the Python macro keeps working until each part is replaced.

## Commands
- Run: `python forge_topdown.py` (modes: `--moon-only`, `--ore-hunt`, `--record-ores`, `--test`, `--test-sell`)
- Run the AHK side: `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\main.ahk`
- Tests (no game needed): `python tests/test_detect.py`, `python tests/test_walk.py` and `python tests/test_helper.py`
- Launcher window: `pythonw launcher.pyw`

## Rules
- Work on `dev`. Never push to `main` unless I say so.
- AutoHotkey code is v2 only (`#Requires AutoHotkey v2.0` at the top of every file). Never use v1 syntax.
- Log notable changes in CHANGELOG.md, newest first.
- Don't read or print notify.json (private ntfy topic / Discord webhook).

## Gotchas
- forge_topdown.py is ~5,400 lines. Search it with grep for the function you need; don't read it whole.
- Screen coordinates were tuned on 2880x1800; pixel values in config.json assume that unless scaled.
- Debug images (topdown_frame.png, topdown_debug.png) are large and gitignored; don't open them unless asked.
- Logs and problem screenshots live in %LOCALAPPDATA%\ForgeMacro, not in this folder.
- launcher.pyw still drives the Python macro over stdin ("toggle" / "quit"). It gets replaced by the AHK side, then later a Rust UI.
