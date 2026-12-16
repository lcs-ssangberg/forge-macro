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
- **Raids (2026-12-14), history (the later bullets are current):** `ahk/raids.ahk` (+ `boss.ahk`, `raidlib.ahk`, `raiddetect.ahk`, `OCR.ahk`) does boss -> 4 raids -> Go To Island,
  reading the screen with Windows OCR. Run: `ahk\watchdog.ahk --live --cycles 0 --max-hours 5` (restarts the macro if it dies); one boss kill:
  `ahk\raids.ahk --live --boss-only --cycles 1 --force-boss --autostart`; `--rejoin` tests leave-and-rejoin alone. Roblox must be in front for any live run.
  Watched working: F3 menu -> Tower of Hell -> 4 raids chained with Retry, "No Ticket" detection, selling, drift correction, the boss kill (33-70 s),
  leave-and-rejoin (29 s: Esc, L, Enter, then `roblox://placeId=76558904092080`). Rejoin happens before the first boss run, after 2 errors in a
  row, and if Reconnect fails; a load over 1 min rejoins again. Boss fight: z once after the first forward walk; after the Skip walk 6 s, then stand
  still and attack while the boss bar falls (boss_bars.py), x only while hitting, spin only when no damage for 3.5 s.
  Known problems: the walk to the boss door fails after a world event or a turned camera (now: rejoin once and retry); a macro that "Disconnected"
  stopped it once (now clicks Reconnect). Still NOT watched live: Reconnect on a real Disconnected, phone alerts arriving.
  Logs: `%LOCALAPPDATA%\ForgeMacro\raids.log`, `watchdog.log`. Offline detector test: `tests/test_raid_detect.ahk` over `research/raids/` (untracked, 134 MB+,
  never commit). Details of every change: CHANGELOG.md (top entries).
- **Overnight run 2026-12-15, history:** `ahk\watchdog.ahk --live --cycles 0 --max-hours 7` ran the whole chain (boss -> 4 raids ->
  Go To Island -> sell -> boss ...) for hours. Boss waves were A/B tested (`HOLD_MODE`): **spin 62/63 won (208 s), hold 25/28 won (217 s)** over 91 raids, so
  the default is "spin" (`--hold` / `--ab` bring the variants back). Waves 3-7 are timer-driven (15-17 s each, sd ~2 s), so a raid has a floor of
  ~200 s; the macro is within ~5% of it. Every raid appends `time,cycle,raid,variant,result,secs,wave8,wave9,wave10` to `%LOCALAPPDATA%\ForgeMacro\raid_stats.csv`.
  Fixes made on the way: boss "dead" check waits 8 scans; boss-only runs
  resume a fight already on; the first raid waits 15 s after the boss dies (FIND MATCH right after the kill failed: "Traveling..." then the menu);
  FIND MATCH is clicked again after 40 s; the teleport YES retries higher (its OCR position drifts); a missed boss door rejoins once.
  Facing test is off by default (it cost a raid; its wave-10 readings were invalid). Graphics: the game's own Settings > Graphics (top-left menu >
  Settings) has the real options; Potato/Low did not change win times (~210-240 s, ~0 deaths in the last 20 raids). If StarDesk (remote desktop) is
  used it can make its virtual display the only screen (2556x1179): the macro then can't find its menus; it needs the 2880x1800 panel.
  PC settings changed for the night (restore if wanted): toasts off (`HKCU\...\PushNotifications\ToastEnabled` = 0), display-off/sleep timeouts 0 on AC
  (`powercfg /change monitor-timeout-ac 10`, `standby-timeout-ac 300`), game preset on Low (was Medium).
- **Raids, state 2026-12-15 (last update 22:00; the live run and the day-to-day status are in the assistant's memory notes, not here):** **Pushed 2026-12-15 ~19:55: `dev` and `main` on GitHub are both at the same commit** (fast-forward; testers' `Update.bat` / the launcher's Update read `main`). The repo is **public** (`update.py` downloads the branch zip without a login; `notify.json` is gitignored and untracked). Keep `main` = what testers get: push `dev` first, then fast-forward `main` (`git push origin dev:main`), only when the user says so. Maker-side log retrieval: `python fetch_logs.py N` (needs `%LOCALAPPDATA%\ForgeMacro\discord_bot_token.txt`, never commit or print it; testers' zips come from `Send logs - raids.bat` / `Send logs - mining.bat`). The shared Python macro matching ranges (`WIDE_MENU_SCALES`) must be re-tested at 1080 AND 2880 after any change (a wider range broke the 1080 sale once).
  **Resolutions:** the full chain (boss, 4 raids, sell) works live at 2880x1800 and at a REAL fullscreen 1920x1080 (switch the display with `ChangeDisplaySettingsEx`, temporary; a resized window lays the UI out differently and is not a valid test; Windows was at 100% there).
  **Door turn (since 2026-12-16):** `FaceNorth` (boss.ahk) presses T, clicks Shop, "Go to Race Menu" and Close, which puts the camera north and level; then `TurnDeg` (arrow key, 120 degrees a second) turns 35 right of north to the door, and 34 left at the start of the fight. No mouse drag: a drag turns by the camera sensitivity and the Windows scaling. Click nothing else in those menus (Robux buttons, Reroll). Never tune a new setup before measuring what the known-good one really does.
  The E prompt needs a patch per screen size (`templates/e_prompt_core.png` 2880, `e_prompt_core_1080.png`): cut one from a real frame at a new size (a scaled patch needs a tolerance of ~110+ and was not trusted). Next: 1280x720, 1600x1000, 1920x1200, 2560x1600 on this panel (it also offers 1680x1050, 1280x800 and 4:3 ones); 2560x1440, 4K, 1366x768, 1600x900 need tester data.
  **Skill:** once in wave 8 and once in wave 9 (only while the boss bar is above 50%), every cooldown in wave 10 (started 0.4 s before the cooldown ends). Buff: +4%/s up to 140%, resets on cast; x dashes the character off the boss. 4 raids take ~14:30-14:50 (a 15 minute damage buff covers them). One raid lost in wave 10 at 1080 (a short wave 9 made its cast delay wave 10's).
  `DeathCheck` (raids.ahk) reads HP every 2.5 s from wave 8 and clicks the **REVIVE** button of the death popup (a Resurrection Stone icon with a REVIVE button under it, "Once per raid"). It works (revived live at 1280x720, 1600x1000 and 2880). The HP bar OCR drops digits ("367" for 0), so the word **Revive** on screen counts as dead, whatever the HP number says; `REVIVE_WORDS` tries Revive first (clicking the stone's title does nothing). Wave 10 (two bosses, the logged "boss bar %" is the SUM of both bars) is where every lost raid happened (10 of 192); after a death the win panel reveals itself, so the Reveal All wait also accepts Retry.
  **For testers:** `ahk/main.ahk` has a "Raids" mode (it starts the watchdog; Stop posts window message 0x5555 to raids.ahk, which quits like F8: never kill raids.ahk, the watchdog restarts it and a kill leaves keys held). `Start raids.bat`, `Test what raids sees.bat` (`raids.ahk --check`), a README section, and `collect_logs.py` sends the raids logs. They need AutoHotkey v2 and the Windows OCR language (English).
  Lessons from the Python macro's multi-screen work (CHANGELOG 2026-12 entries): the game's UI does NOT shrink uniformly with the width (the E prompt box, the compass strip, the F3 list), so search buttons over a wide size range, never one scale.
- **Raids, state 2026-12-16 09:00 (newest):** nothing is running; `dev` and `main` are at the same commit. The north-reset door turn was watched live: 2880 boss killed; 1920x1080 door, lobby and fight start (stopped on purpose there). Not tested: the raids after it, the quest-NPC check (`HitQuestNpc`, never saw its label offline), low frame rates. The squad-label screen logging for testers is not approved yet.
- **Raids, state 2026-12-16 07:35 (history):** nothing is running. `dev` is 2 commits ahead of `main` (`69bc915`): `ce7b587` (3 "no raid started" errors in a row stop the run with an alert; `SellStash` retries 3x and waits for Roblox; "stash is full" text counts) and `469bb0f` (`RejoinGame` no longer pulls Roblox forward and answers F6/F8). Only `--rejoin` was tested live; the rest is validated only. Overnight 02:06-03:44 won 15 raids, then a 3.5 h stall: the stash was full, the sale said "sold" yet it stayed full (cause unknown). Empty the stash by hand before a run; never start the macro unasked. To stop everything: kill the watchdog first, then raids.ahk (the graceful `tools\quit_raids.ahk` can be missed mid-rejoin). Open: arrow-key door turn for gabueno (`088d0cb` in history), E-prompt patch for 1920x1200. Details: the assistant's memory handoff, CHANGELOG.md top entries.
- Run only one raids.ahk at a time (`#SingleInstance Force` kills the other). Stop only the processes you started; killing the macro leaves keys/mouse held
  (run a release script). Validate AHK from PowerShell with `Start-Process ... /ErrorStdOut /validate ahk\raids.ahk -Wait -PassThru` (check ExitCode 0).
- The ponytail plugin's prompt hook needed Node.js: installed 2026-12-14 (winget OpenJS.NodeJS.LTS); restart Claude Code to pick up the PATH.

## Commands
- Run: `python forge_topdown.py` (modes: `--moon-only`, `--ore-hunt`, `--record-ores`, `--test`, `--test-sell`)
- Run the AHK launcher: `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\main.ahk` (F6 / F8 are the Python macro's own keys; the launcher binds none)
- Tests (no game needed): `python tests/test_detect.py`, `python tests/test_walk.py`, `python tests/test_helper.py` and `python tests/test_launcher_cli.py`
- Launcher window: `pythonw launcher.pyw`
- Raids (stop the Python macro first; it also binds F6/F8): `"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe" ahk\raids.ahk --check | --move | --live [--boss-only|--raids-only] [--cycles N]`
- Raid detector test (files only): `AutoHotkey64.exe tests\test_raid_detect.ahk | Out-String` (pipe it, or PowerShell shows nothing)

## Rules
- Work on `dev`. Never push to `main` unless I say so.
- AutoHotkey code is v2 only (`#Requires AutoHotkey v2.0` at the top of every file). Never use v1 syntax.
- Log notable changes in CHANGELOG.md, newest first.
- Don't read or print notify.json (private ntfy topic / Discord webhook).

## Gotchas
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
