# Forge Macro

Screen-reading macro for the Roblox game "The Forge" (Eclipse Temple rock field). It only reads
the screen and presses keys/mouse; it never touches the Roblox client. Personal project, kept on
GitHub (private): `main` = working version, `dev` = being worked on.

## Direction (hybrid)
- **Decided 2026-12-13: farming stays in Python.** Walking, mining and the ore hunt run in `forge_topdown.py` exactly
  as before (its tracker, `approach()` and `_mine()` are tuned and work). Porting that loop to AHK was tried
  (`ahk/vision_loop.ahk` + `vision_helper.py`, protocol in docs/protocol.md): it reached about a third of the
  Python macro's speed, because a real-time loop split over two processes loses what the tracker thread does
  within ms. Kept as an experiment, not the way forward for farming.
- AutoHotkey v2 is the launcher and takes over the parts that are not real-time: `ahk/main.ahk` starts
  `forge_topdown.py --launcher` (ore hunt is the default mode) and sends `toggle` / `quit` lines on its stdin, the
  same way launcher.pyw does. Later candidates: menus, selling, OCR reads. Ask before porting a piece.
- Python keeps the vision. Port one feature at a time; the Python macro keeps working until each part is replaced.

## Commands
- Run: `python forge_topdown.py` (modes: `--moon-only`, `--ore-hunt`, `--record-ores`, `--test`, `--test-sell`)
- Run the AHK launcher: `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\main.ahk` (F6 / F8 are the Python macro's own keys; the launcher binds none)
- Tests (no game needed): `python tests/test_detect.py`, `python tests/test_walk.py`, `python tests/test_helper.py` and `python tests/test_launcher_cli.py`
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
- launcher.pyw and ahk/main.ahk both drive the Python macro over stdin ("toggle" / "quit"); the AHK one has most of its features (Discord setup is still only in launcher.pyw) and is meant to replace it, then later a Rust UI. Settings are read and written only through `launcher.pyw --get-config / --set-config`.
