# Forge Macro

Screen-reading macro for the Roblox game "The Forge" (Eclipse Temple rock field). It only reads
the screen and presses keys/mouse; it never touches the Roblox client. Personal project, kept on
GitHub (public): `main` = working version, `dev` = being worked on.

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

## State (2026-12-16 20:10)
- **A run is up (check the processes before assuming):** started by the user's request at 15:41 (`watchdog.ahk --live --cycles 0 --max-hours 5`, watchdog pid 18788, raids.ahk 47936).
  The user paused it (F6) at 17:35 in a boss fight; told that the watchdog restarts it ~20:35 and it then plays unattended (~5 more hours, on today's code). Quit: F8 or `tools\quit_raids.ahk`.
- `dev` = `main` = `6869edb` on GitHub, each change announced to testers: `d4a3a9e` finds AutoHotkey installed per user; `00b1aae` fixes Start raids.bat (d4a3a9e broke it);
  `cf059ad` clicks YES by its place under the teleport question + English OCR; `6869edb` saves `door_missed.png` on a missed boss door. Local `dev` is ahead by this notes commit only.
- **Tester Lucario** (1920x1080, **125%**, Spanish Windows, `OCR en-US of en-US es-ES es-MX`): the YES fallback works live (4 of 4). Now **misses the boss door** (3 of 3) though the compass
  reads -35 to -38 like ours; guess (unconfirmed): the E prompt is another size at 125%. Waiting for their logs (`door_missed.png`) or a screenshot at the door. Has the sell gamepass (2 sales sold);
  later sales end with no "sell these items?" question (cause not checked). One "never saw the race menu", recovered. Their earlier screenshots: `Downloads\image.png`, `image2.png`.
- **When the user says "logs":** `python fetch_logs.py`, open `raids/door_missed.png` (full size). A patch cut with `tools/cut_e_patch.py` is `templates/e_prompt_core_1920.png`, which `FindE` tries first on EVERY
  1920-wide PC (100% too): check it matches nothing on other frames before shipping.
- **Last full run (09:00-13:47, 2880x1800):** 19 of 19 door turns reached the door, 66 raids won, 0 lost, 19 sales. About half the cycles got only 3 raids (no tickets; why is not checked).
- **Never seen working live:** `HitQuestNpc`, stopping after 3 "no raid started" errors, the sale retry, F6/F8 pressed during a rejoin, Reconnect on a real Disconnected, low frame rates, `door_missed.png`.
- **Open:** (1) a paused macro is restarted by the watchdog after 3 h and then plays by itself (`watchdog.ahk` Check): quit with F8, don't leave it paused.
  (2) Tester STaticzeyn (1920x1080) fails at the squad step ("lost the SQUAD label"), cause unknown; logging the screen text there is offered, not approved.
  (3) E-prompt patch for 1920x1200 (gabueno; the new turn should fix their short turn). (4) Why a sale once said "sold" with the stash still full (2026-12-16 03:45).
  (5) Selling at 1280x720 fails (Python macro). (6) Untested sizes: 2560x1440, 4K, 1366x768, 1600x900, Windows scaling 175% (125%: see Lucario).
- **This PC, still changed for overnight runs** (restore if the user wants): toasts off (`HKCU\...\PushNotifications\ToastEnabled` = 0), display-off and sleep
  timeouts 0 on AC (were `powercfg /change monitor-timeout-ac 10`, `standby-timeout-ac 300`), the game's graphics preset on Low (was Medium).

## Raids
- `ahk/raids.ahk` (+ `boss.ahk`, `raidlib.ahk`, `raiddetect.ahk`, `OCR.ahk`): boss -> 4 raids -> Go To Island -> sell, reading the screen with Windows OCR.
  Run: `ahk\watchdog.ahk --live --cycles 0 --max-hours 5` (restarts the macro if it dies); one boss kill:
  `ahk\raids.ahk --live --boss-only --cycles 1 --force-boss --autostart`; `--rejoin` tests leave-and-rejoin alone. Roblox must be in front for any live run.
  Stop: F8, or `tools\quit_raids.ahk`. To stop everything by force, kill the watchdog FIRST, then raids.ahk.
- It rejoins the game (Esc, L, Enter, `roblox://placeId=76558904092080`, ~25 s) before the first boss run, after 2 errors in a row, and if Reconnect fails.
- Door turn: `FaceNorth` (boss.ahk) presses T, clicks Shop, "Go to Race Menu" and Close, which puts the camera north and level; then `TurnDeg` (arrow key,
  120 degrees a second) turns 35 right of north to the door, and 34 left at the start of the fight. No mouse drag: a drag turns by the camera sensitivity and the
  Windows scaling. Click nothing else in those menus (Robux buttons, Reroll). Never tune a new setup before measuring what the known-good one really does.
- Boss fight: z once after the first forward walk; after the Skip walk 6 s, then stand still and attack while the boss bar falls (boss_bars.py), x only while
  hitting, spin only when no damage for 3.5 s. Timing fixes not to undo: the first raid waits 15 s after the boss dies, FIND MATCH is clicked again after 40 s.
- Raids: waves 3-7 are timer-driven, so a raid has a floor of ~200 s. Boss waves spin (`HOLD_MODE`; spin beat hold over 91 raids). Skill: once in wave 8 and 9
  (boss bar above 50%), every cooldown in wave 10. 4 raids take ~14:30-15:20 (the user's damage buff lasts 15 minutes).
  Losses happen in wave 10 (two bosses; the logged "boss bar %" is the SUM of both). `DeathCheck` clicks the popup's **REVIVE** button; the word Revive on screen
  counts as dead, whatever the misread HP says.
- Screen sizes: the full chain works at 2880x1800 and a REAL fullscreen 1920x1080 (switch the display to test; a resized window lays the UI out differently).
  The E prompt needs a patch per width (`templates/e_prompt_core*.png`, `tools/cut_e_patch.py`): cut one from a real frame (a scaled patch was not trusted).
  Do not use StarDesk while it runs (its virtual display breaks the menus).
- Logs: `%LOCALAPPDATA%\ForgeMacro\raids.log`, `watchdog.log`, `raid_stats.csv` (`time,cycle,raid,variant,result,secs,wave8,wave9,wave10`).
  Offline detector test: `tests/test_raid_detect.ahk` over `research/raids/` (untracked, 134 MB+, never commit).
- **Testers:** `main` is what they get and the repo is **public** (`update.py` downloads the branch zip; `notify.json` is gitignored). Push `dev` first, then
  `git push origin dev:main`, only when the user says so. **After every push to `main`, announce it in Discord `#updates` with @everyone**
  (the user, 2026-12-16; how: memory `discord-update-log`). `ahk/main.ahk` has a "Raids" mode (Stop posts window message 0x5555 to raids.ahk: never kill raids.ahk,
  the watchdog restarts it and a kill leaves keys held); `Start raids.bat`, `Test what raids sees.bat` (`raids.ahk --check`). They need AutoHotkey v2 and English
  Windows OCR. Their logs: `Send logs - *.bat`, fetched with `python fetch_logs.py N` (needs `%LOCALAPPDATA%\ForgeMacro\discord_bot_token.txt`, never commit or print it).
- The game's UI does NOT shrink uniformly with the width: search buttons over a wide size range, never one scale. Re-test the Python macro's `WIDE_MENU_SCALES`
  at 1080 AND 2880 after any change.

## Mining
- The AHK launcher has only been watched for minutes with mining: for an overnight mining run use `launcher.pyw` or `Start ore hunt.bat`.
- The launcher's Update is unsafe on this checkout: it overwrites tracked files with GitHub's version of the branch (use git here).
- `config.json` has the user's own uncommitted edits (never commit or overwrite it).
- Run only one raids.ahk at a time (`#SingleInstance Force` kills the other). Stop only the processes you started; killing the macro leaves keys/mouse held
  (run a release script). Validate AHK from PowerShell with `Start-Process ... /ErrorStdOut /validate ahk\raids.ahk -Wait -PassThru` (check ExitCode 0).

## Commands
- Run: `python forge_topdown.py` (modes: `--moon-only`, `--ore-hunt`, `--record-ores`, `--test`, `--test-sell`)
- Run the AHK launcher: `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\main.ahk` (F6 / F8 are the Python macro's own keys; the launcher binds none)
- Tests (no game needed): `python tests/test_detect.py`, `python tests/test_walk.py`, `python tests/test_helper.py` and `python tests/test_launcher_cli.py`
- Launcher window: `pythonw launcher.pyw`
- After editing `Start raids.bat` or `find_ahk()`: `python tests/test_ahk_path.py` (runs the whole bat with the launch swapped for an echo)
- Raids (stop the Python macro first; it also binds F6/F8): `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\raids.ahk --check | --move | --live [--boss-only|--raids-only] [--cycles N]`
- Raid detector test (files only): `AutoHotkey64.exe tests\test_raid_detect.ahk | Out-String` (pipe it, or PowerShell shows nothing)

## Rules
- Work on `dev`. Never push to `main` unless I say so.
- AutoHotkey code is v2 only (`#Requires AutoHotkey v2.0` at the top of every file). Never use v1 syntax.
- Log notable changes in CHANGELOG.md, newest first.
- Don't read or print notify.json (private ntfy topic / Discord webhook).

## Gotchas
- In a `.bat`, a `)` inside an `echo` within an `if (...)` block ends the block: that broke Start raids.bat for every tester on 2026-12-16.
- AHK v2 traps found 2026-12-15: a script that includes only `raidlib.ahk` and uses variables defined in `boss.ahk` gets an "unassigned variable" warning dialog at load, hidden behind fullscreen Roblox, so it looks like a hang (keep functions next to their variables); `ln` is a built-in function (do not use it as a variable); `//` wants integers (`Round` a calibrated distance).
- Following the log: `tools/poll.ps1` keeps one position mark shared by every caller (two monitors steal each other's lines and replay old history): use ONE poller, or `tools/watchlog.ps1 -Since "yyyy-MM-dd HH:mm:ss"` which keeps its own position. Filter log reads with `$_ -match '^\d{4}-\d\d-\d\d '` (a multi-line error leaves an unstamped continuation line that sorts after every date).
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
- Never follow `raids.log` with `tail -F` (Git Bash tail, also what the Monitor tool runs): tested 2026-12-15 on a scratch file, 150 of 150 AHK
  FileAppend calls failed while tail ran, 150 of 150 worked without it. The macro's log lines get dropped, the watchdog sees a dead log and kills a
  healthy macro. Poll with `powershell -File tools\poll.ps1 -Wait 540` (shared-read open, keeps its own position mark) or `Get-Content -Tail`.
- `tools/disp.py` (show / set the display mode: `python tools/disp.py set 1920 1080 120`, restore `set 2880 1800 120`; announce it to the user first), `tools/quit_raids.ahk` (graceful stop of a running raids.ahk, same as F8), `tools/cut_e_patch.py` (cut an E-prompt patch for a new screen width), `tools/watchlog.ps1` (a log watcher with its own position; keep watchers few and quiet: every event wakes the assistant and costs its usage limit).
- `tools/`: `poll.ps1` (the safe log poll above), `rb.py` (Roblox helper: `front` brings it to the front, `shot`, `key`, `click`, `move`, `scroll`; never use
  it while a run is live), `game_settings_baseline.txt` (the game's original Graphics settings, to restore them).
- Editing the live macro: copy `ahk/raids.ahk` to `ahk/raids_tmp.ahk`, edit the copy, validate it, `mv` it over `raids.ahk`, commit. The running process keeps
  its old code; restart it at a cycle boundary (`Stop-Process` the raids.ahk pid, the watchdog restarts it in ~15 s; a restart rejoins the game).
- Raids OCR: search text only in tight regions and as whole words (the OCR drops letters from small text, and a short word like
  "Skip" matched the capture tooltip). Never draw anything over the game while it runs (a tooltip is read as game text).
  `ahk/boss.ahk` can't be validated alone (it needs raids.ahk's helpers; the validator hangs): validate `ahk\raids.ahk`.
  A script with an error dialog stays alive: stop only the process you started.
- `vision_helper.py`, `ahk/vision_loop.ahk`, `ahk/helper.ahk`, `docs/protocol.md` and `tests/test_helper.py` are the
  AHK-walks experiment (kept, not used). `tests/test_helper.py` rebuilds rock_spots.json and looks at the game if Roblox
  is in front. Logs of the experiment: vision_helper.log, ahk_macro.log, ahk_events.log in %LOCALAPPDATA%\ForgeMacro.
- `fetch_logs.py` is the maker's own tool (downloads testers' log zips; needs a Discord bot token on this PC only).
- Every `git commit` prints "failed to delete '.git/worktrees/main_wt': Permission denied": a stale leftover folder,
  harmless; the commit still succeeds.
