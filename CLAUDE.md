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

## Status (2026-12-14: delete this section once done)
- 16 commits on `dev` are not pushed; `config.json` has the user's own uncommitted edits (never commit or overwrite it).
  Pushing `dev` is the user's call.
- The macro is stopped. The character was left wedged against a cliff next to the boss arena: it must be moved back
  onto the open rock field before the next run (F6 sets "home" where the character stands).
- The AHK launcher has only run for minutes (longest 8). For an overnight run use `launcher.pyw` or `Start ore hunt.bat`
  (a 9-hour Python run on 2026-12-13 had 8 problems, recovered from 2 stuck spells and sold once) until a long AHK-launcher
  run has been watched.
- Untested through the AHK launcher: Update, Send logs, Set up phone, Test selling, the desktop shortcut. Update is
  unsafe on this checkout: it overwrites tracked files with GitHub's version of the branch (use git here).
- Next candidate piece: an AHK watchdog that alerts when the macro dies, shows Disconnected, or makes no progress for a
  long time. Nothing else is planned; ask before porting anything. Consult the advisor before each new piece.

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
- Never open a window or run a GUI test while the macro is running: losing Roblox's focus pauses it, sends a phone alert
  after 2 minutes and can throw off its idea of where home is (2026-12-13: it ended up stuck by the boss arena). A stray
  window over the game (Chrome...) also confuses the colour detection. Test only while it is stopped.
- `ahk/main.ahk` has `#SingleInstance Force`: starting a second copy kills the live one (and so the macro). Test on a
  copy named differently, with `FORGE_CONFIG` pointing at a scratch config, and have drivers find the window by process
  id / handle, never by the title "Forge macro".
- Check AHK scripts with `AutoHotkey64.exe /ErrorStdOut /validate file.ahk` from PowerShell (Git Bash turns `/flags`
  into paths and actually runs the script). Validation misses runtime mistakes (e.g. a static method called through `this`).
- `vision_helper.py`, `ahk/vision_loop.ahk`, `ahk/helper.ahk`, `docs/protocol.md` and `tests/test_helper.py` are the
  AHK-walks experiment (kept, not used). `tests/test_helper.py` rebuilds rock_spots.json and looks at the game if Roblox
  is in front. Logs of the experiment: vision_helper.log, ahk_macro.log, ahk_events.log in %LOCALAPPDATA%\ForgeMacro.
- `fetch_logs.py` is the maker's own tool (downloads testers' log zips; needs a Discord bot token on this PC only).
- Every `git commit` prints "failed to delete '.git/worktrees/main_wt': Permission denied": a stale leftover folder,
  harmless; the commit still succeeds.
