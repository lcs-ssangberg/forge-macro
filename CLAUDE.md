# Forge Macro

Screen-reading macro for the Roblox game "The Forge" (Eclipse Temple rock field). It only reads
the screen and presses keys/mouse; it never touches the Roblox client. Personal project, kept on
GitHub (public): `main` = working version, `dev` = being worked on.

Details load by themselves when you open the files they are about: `.claude/rules/raids.md` (ahk/), `mining.md` (forge_topdown.py, launcher), `bat-files.md`.
Read the matching one yourself if you work on those files through the shell. What is in progress is in memory (HANDOFF), not here.

## Rules
- Work on `dev`. When a change is finished and its tests pass, commit it and push it to `dev` and `main` without asking (the user, 2026-12-31). No live run is needed first, but say what has not been tried in the game. Tests fail: don't push, say so.
- AutoHotkey code is v2 only (`#Requires AutoHotkey v2.0` at the top of every file). Never use v1 syntax.
- Log notable changes in CHANGELOG.md, newest first.
- Don't read or print notify.json (private ntfy topic / Discord webhook).
- `config.json` has the user's own uncommitted edits (never commit or overwrite it).
- Run only one raids.ahk at a time (`#SingleInstance Force` kills the other). Stop only the processes you started; killing the macro leaves keys/mouse held
  (run a release script). Validate AHK from PowerShell with `Start-Process ... /ErrorStdOut /validate ahk\raids.ahk -Wait -PassThru` (check ExitCode 0).
- The launcher's Update is unsafe on this checkout: it overwrites tracked files with GitHub's version of the branch (use git here).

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

## Running the raids macro
- `ahk/raids.ahk` (+ `boss.ahk`, `raidlib.ahk`, `raiddetect.ahk`, `OCR.ahk`): boss -> 4 raids -> Go To Island -> sell, reading the screen with Windows OCR.
  Run: `ahk\watchdog.ahk --live --cycles 0 --max-hours 5` (restarts the macro if it dies); one boss kill:
  `ahk\raids.ahk --live --boss-only --cycles 1 --force-boss --autostart`; `--rejoin` tests leave-and-rejoin alone. Roblox must be in front for any live run.
  Stop: F8, or `tools\quit_raids.ahk`. To stop everything by force, kill the watchdog FIRST, then raids.ahk.
- Logs: `%LOCALAPPDATA%\ForgeMacro\raids.log`, `watchdog.log`, `raid_stats.csv` (`time,cycle,raid,variant,result,secs,wave8,wave9,wave10`).
  Offline detector test: `tests/test_raid_detect.ahk` over `research/raids/` (untracked, 134 MB+, never commit).

## Testers
- **`Forge.exe` updates itself from `main` every time it is opened (since 2026-12-25): a push to `main` reaches everybody at once.** A new release (`Forge.zip`) is only needed when `forge_exe.py` or the packages in it change.
- **Testers:** `main` is what they get and the repo is **public** (`update.py` downloads the branch zip; `notify.json` is gitignored). Push `dev` first, then
  `git push origin dev:main`, under the rule above. **After every push to `main`, announce it in Discord `#updates` with @everyone**
  (the user, 2026-12-16; how: memory `discord-update-log`). `ahk/main.ahk` has a "Raids" mode (Stop posts window message 0x5555 to raids.ahk: never kill raids.ahk,
  the watchdog restarts it and a kill leaves keys held); `Start raids.bat`, `Test what raids sees.bat` (`raids.ahk --check`). They need AutoHotkey v2 and English
  Windows OCR. Their logs: `Send logs - *.bat`, fetched with `python fetch_logs.py N` (needs `%LOCALAPPDATA%\ForgeMacro\discord_bot_token.txt`, never commit or print it).

## Commands
- Run: `python forge_topdown.py` (modes: `--moon-only`, `--ore-hunt`, `--record-ores`, `--test`, `--test-sell`, `--read-stash` = scroll through the inventory for the app, read by `inventory.py`)
- Abyss: `python abyss.py` (`--floors N` to stop after N; F6 / F8), tests `python tests/test_abyss.py`; also on the app's Home page
- Run the AHK launcher: `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\main.ahk` (F6 / F8 are the Python macro's own keys; the launcher binds none)
- Tests (no game needed): `python tests/test_detect.py`, `python tests/test_walk.py`, `python tests/test_helper.py`, `python tests/test_inventory.py` and `python tests/test_launcher_cli.py`
- Launcher window: `pythonw launcher.pyw`
- The app: `python forge_app.py` (server on 127.0.0.1:47815 + an Edge window; `--no-window`, `FORGE_APP_PORT` for tests; gear in `%LOCALAPPDATA%\ForgeMacro\app.json`). Tests: `python tests/test_app.py`, `node tests/test_engine.js` (slow: run parts `1` to `5` as its argument beside each other, at low priority while the macro runs). `app/data.json` and `app/engine.js` are generated by `python tools/update_wiki.py`: change that, not them. `app/builds.json` (the Ranking page's best builds) comes from `node tools/make_builds.js` (about an hour): run it again after a change to the damage formula or the data
- The download: `%LOCALAPPDATA%\ForgeMacro\build_env\Scripts\python.exe tools\build_app.py` -> `dist/Forge.zip` (Forge.exe = the window; the python.exe beside it runs the scripts in `macro\`, AutoHotkey finds it through PATH). Deletes `dist/Forge` first: don't use the app from there
- What to add next: `docs/next_ideas.md`
- After editing `Start raids.bat` or `find_ahk()`: `python tests/test_ahk_path.py` (runs the whole bat with the launch swapped for an echo)
- Raids (stop the Python macro first; it also binds F6/F8): `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\raids.ahk --check | --move | --live [--boss-only|--raids-only] [--cycles N]`
- Guild boss only: `ahk\watchdog.ahk --live --cycles 0 --guild-only`; its loop with a fake game: `AutoHotkey64.exe /ErrorStdOut tests\test_guild_only.ahk | Out-String`
- AHK variable / function name clashes (files only): `python tests/test_ahk_names.py`
- Raid detector test (files only): `AutoHotkey64.exe tests\test_raid_detect.ahk | Out-String` (pipe it, or PowerShell shows nothing)

## Gotchas
- Following the log: `tools/poll.ps1` keeps one position mark shared by every caller (two monitors steal each other's lines and replay old history): use ONE poller, or `tools/watchlog.ps1 -Since "yyyy-MM-dd HH:mm:ss"` which keeps its own position. Filter log reads with `$_ -match '^\d{4}-\d\d-\d\d '` (a multi-line error leaves an unstamped continuation line that sorts after every date).
- Debug images (topdown_frame.png, topdown_debug.png) are large and gitignored; don't open them unless asked.
- Logs and problem screenshots live in %LOCALAPPDATA%\ForgeMacro, not in this folder.
- Never open a window or run a GUI test while the macro is running: losing Roblox's focus pauses it, sends a phone alert
  after 2 minutes and can throw off its idea of where home is (2026-12-13: it ended up stuck by the boss arena). A stray
  window over the game (Chrome...) also confuses the colour detection. Test only while it is stopped.
- Check AHK scripts with `AutoHotkey64.exe /ErrorStdOut /validate file.ahk` from PowerShell (Git Bash turns `/flags`
  into paths and actually runs the script). Validation misses runtime mistakes (e.g. a static method called through `this`).
- Never follow `raids.log` with `tail -F` (Git Bash tail, also what the Monitor tool runs): tested 2026-12-15 on a scratch file, 150 of 150 AHK
  FileAppend calls failed while tail ran, 150 of 150 worked without it. The macro's log lines get dropped, the watchdog sees a dead log and kills a
  healthy macro. Poll with `powershell -File tools\poll.ps1 -Wait 540` (shared-read open, keeps its own position mark) or `Get-Content -Tail`.
- `tools/disp.py` (show / set the display mode: `python tools/disp.py set 1920 1080 120`, restore `set 2880 1800 120`; announce it to the user first), `tools/quit_raids.ahk` (graceful stop of a running raids.ahk, same as F8), `tools/cut_e_patch.py` (cut an E-prompt patch for a new screen width), `tools/watchlog.ps1` (a log watcher with its own position; keep watchers few and quiet: every event wakes the assistant and costs its usage limit).
- `tools/`: `poll.ps1` (the safe log poll above), `rb.py` (Roblox helper: `front` brings it to the front, `shot`, `key`, `click`, `move`, `scroll`; never use
  it while a run is live), `game_settings_baseline.txt` (the game's original Graphics settings, to restore them).
- `fetch_logs.py` is the maker's own tool (downloads testers' log zips; needs a Discord bot token on this PC only).
- Every `git commit` prints "failed to delete '.git/worktrees/main_wt': Permission denied": a stale leftover folder,
  harmless; the commit still succeeds.
