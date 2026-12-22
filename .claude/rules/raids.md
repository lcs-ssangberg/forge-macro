---
paths:
  - "ahk/**/*.ahk"
  - "boss_bars.py"
  - "arena_shift.py"
  - "capture_shot.py"
  - "tools/cut_e_patch.py"
  - "tests/test_raid_detect.ahk"
---

# Raids macro: how it works and what not to undo

- It rejoins the game (Esc, L, Enter, `roblox://placeId=76558904092080`, ~25 s) before the first boss run, after 2 errors in a row, and if Reconnect fails.
- Door turn: `FaceNorth` (boss.ahk) presses T, clicks Shop, "Go to Race Menu" and Close, which puts the camera north and level; then `TurnDeg` (arrow key,
  120 degrees a second) turns 35 right of north to the door, and 34 left at the start of the fight. No mouse drag: a drag turns by the camera sensitivity and the
  Windows scaling. Click nothing else in those menus (Robux buttons, Reroll). Never tune a new setup before measuring what the known-good one really does.
- Boss fight: z once after the first forward walk; after the Skip walk 6 s, then stand still and attack while the boss bar falls (boss_bars.py), x only while
  hitting, spin only when no damage for 3.5 s. Timing fixes not to undo: the first raid waits 15 s after the boss dies, FIND MATCH is clicked again after 40 s.
- Raids: waves 3-7 are timer-driven, so a raid has a floor of ~200 s. Boss waves (`HOLD_MODE` "hold", since 2026-12-19): face one side per boss-bar reading, stand still on the side that took damage; the older hold lost to spinning, this one won 71 of 71 on 12-21. Skill: once in wave 8 and 9
  (boss bar above 50%), every cooldown in wave 10. 4 raids take ~14:30-15:20 (the user's damage buff lasts 15 minutes).
  Losses happen in wave 10 (two bosses; the logged "boss bar %" is the SUM of both). `DeathCheck` clicks the popup's **REVIVE** button; the word Revive on screen
  counts as dead, whatever the misread HP says.
- Screen sizes: the full chain works at 2880x1800 and a REAL fullscreen 1920x1080 (switch the display to test; a resized window lays the UI out differently).
  The E prompt needs a patch per width (`templates/e_prompt_core*.png`, `tools/cut_e_patch.py`): cut one from a real frame (a scaled patch was not trusted).
  Do not use StarDesk while it runs (its virtual display breaks the menus).
- The game's UI does NOT shrink uniformly with the width: search buttons over a wide size range, never one scale. Re-test the Python macro's `WIDE_MENU_SCALES`
  at 1080 AND 2880 after any change.
- The game opens the Events (F3) window by itself on every new server (joining, entering a raid, back on the island) while the daily reward is unclaimed. It hides the HUD and RAID VICTORY:
  every step that waits for the screen after a server change must survive it (`CloseEvents`, raids.ahk; froze every raid for 7 h on 2026-12-21).
- `FaceNorth` can not be skipped after a rejoin: the camera is not north there (compass read 33, the door was missed, 2026-12-20). The inventory slides up after T: wait before clicking a tab.
- `boss.ahk`, `raidlib.ahk` and `raiddetect.ahk` are parts of raids.ahk: validate `ahk\raids.ahk`, never them alone.

## Traps
- AHK v2 traps found 2026-12-15: a script that includes only `raidlib.ahk` and uses variables defined in `boss.ahk` gets an "unassigned variable" warning dialog at load, hidden behind fullscreen Roblox, so it looks like a hang (keep functions next to their variables); `ln` is a built-in function (do not use it as a variable); `//` wants integers (`Round` a calibrated distance).
- Editing the live macro: copy `ahk/raids.ahk` to `ahk/raids_tmp.ahk`, edit the copy, validate it, `mv` it over `raids.ahk`, commit. The running process keeps
  its old code; restart it at a cycle boundary (`Stop-Process` the raids.ahk pid, the watchdog restarts it in ~15 s; a restart rejoins the game).
- Raids OCR: search text only in tight regions and as whole words (the OCR drops letters from small text, and a short word like
  "Skip" matched the capture tooltip). Never draw anything over the game while it runs (a tooltip is read as game text).
  `ahk/boss.ahk` can't be validated alone (it needs raids.ahk's helpers; the validator hangs): validate `ahk\raids.ahk`.
  A script with an error dialog stays alive: stop only the process you started.
