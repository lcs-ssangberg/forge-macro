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

- It rejoins the game (Esc, L, Enter, `roblox://placeId=76558904092080`, ~25 s) after 2 errors in a row, after a missed boss door, and if Reconnect fails. Not at the start since 2026-12-24: `FaceNorth` sets the camera, so a start needs no fresh game.
- Door turn: `FaceNorth` (boss.ahk) presses T, clicks Shop, "Go to Race Menu" and Close, which puts the camera north and level; then `TurnDeg` (arrow key,
  120 degrees a second) turns 35 right of north to the door, and 34 left at the start of the fight. No mouse drag: a drag turns by the camera sensitivity and the
  Windows scaling. Click nothing else in those menus (Robux buttons, Reroll). Never tune a new setup before measuring what the known-good one really does.
- Boss fight: z once after the first forward walk; after the Skip walk 6 s, then stand still and attack while the boss bar falls (boss_bars.py), x only while
  hitting, spin only when no damage for 3.5 s. Timing fixes not to undo: the first raid waits 15 s after the boss dies, FIND MATCH is clicked again after 40 s.
- Raids: waves 3-7 are timer-driven, so a raid has a floor of ~200 s. Boss waves (`HOLD_MODE` "hold", since 2026-12-19): face one side per boss-bar reading, stand still on the side that took damage; the older hold lost to spinning, this one won 71 of 71 on 12-21. Skill: once in wave 8 and 9
  (boss bar above 50%), every cooldown in wave 10. 4 raids take ~14:30-15:20 (the user's damage buff lasts 15 minutes).
- Aiming on the boss waves: `turnaim.ahk`, the main way since 2026-12-25 (`--old-aim` = the hold mode above): shift lock (Ctrl) + Right arrow, bars read in AHK (`BarFills`), both skills by their labels (damage and cast time from `SKILLS` in app/calc.js).
  It never turns back after a hit, and turns on after about one missed swing (the user). A hit = a sword strike in health POINTS (34,000-50,000 a strike; reflected and burning damage 400-5,300), learned as it goes (`Strikes`): never in % of the bar, there they overlap.
  The bars are followed from their left end (also in boss_bars.py): the empty part is see-through and the red trees behind it read as health. `ReadSkillsTwice`: one look in 25 misses a cooldown. Live 2026-12-25: 78 of 78 won.
  The wave 8 boss does not walk to the player at once (first hit up to 22 s after the banner): `TURN_GIVE_UP_MS` must stay well above that.
  The goal is the time, not the win: old medians are 28 / 32 / 49 s for waves 8 / 9 / 10; variant `turn` in raid_stats.csv. `RealClick` turns shift lock off. Test: `tests/test_turn_aim.ahk`.
  Losses happen in wave 10 (two bosses; the logged "boss bar %" is the SUM of both). `DeathCheck` clicks the popup's **REVIVE** button; the word Revive on screen
  counts as dead, whatever the misread HP says.
- **Hunting (since 2026-12-29, `--no-hunt` = off):** `plates.ahk` finds every enemy by the thin health line of its name plate; `TurnHunt` (turnaim.ahk) turns to the one reached soonest, sprints (LShift; swinging slows the walk) and keeps swinging. All numbers there were measured on recorded raids:
  a plate is 4610 / studs px wide (at 2880) from the CAMERA, which stands 36 studs behind us (`ZOOM_OUT` = 7 presses of o from first person; i and o give one step a press, however long it is held). A boss we hit stands ~10 studs ahead: 100 px; 140 px and more = it is behind us.
  Plates show only within ~45 studs of the camera (Small enemies ~30, so it zooms in for a small boss). Small / Giant bosses have plates 0.68 / 1.25 as wide: told by their health (`BOSS_HEALTH`).
  A nearly dead enemy has no line: `PlateLevels` reads the orange "[Lvl. N]" instead (a Giant's NAME is orange too: only the level's own row counts). What looked like plates and was not: the second boss bar, sparks round our own head, rune circles under us (`PlateName` asks for white text there).
  **Never end in first person: the mouse is locked there and clicks do nothing** (the victory screen's Retry failed). To a boss it sprints up to 10 studs and dashes (q) from 20 (`Approach`, `DASH_FROM`, 2027-01-01): see "dash:" in the log before lowering it. Waves 2-7: no skills since 2027-01-01 (`CROWD_WAVES` = "": no faster with them, the user wants them kept for the bosses). Switched on, the crowd skill waits for 6 plates near; with 4 it hit the first 8 of 28. With `--gather`: 2 in sight are enough once its wait (5 s; 2 and 3.5 s were no faster, 2027-01-01) is over, both skills, and from the known cooldowns when effects hide the labels. On bosses a skill only right after a strike; the log line says in [ ] where the boss stood at each press. The easy waves' floor is ~14 s each: 4.6 s between waves, and the last enemies arrive ~8 s after GO.
  `--gather` (2026-12-30, off by default; app: Settings, Raids, Raid mode = pref `raid_gather`, which abyss.py passes on too): waves 1-7 wait for the crowd, no swing and no walking (`Gathering`, `WalkOn`), then hit. Clock = the first plate seen, not the wave number (0-7 s apart in 47 recorded waves). Variant `gather` in raid_stats.csv. Arrivals in a recording: `research/tools/wave_arrive.ahk`.
  Waits since 2027-01-02: `GatherMs` (5 s, wave 5: 4 s, waves 6-7: 3 s), block (f) held meanwhile. **Boss behind us** (`BossBehind`, only at `ZOOM_OUT`, not in the Abyss): our armour colour (`OursSeen`, plates.ahk: blue / cyan / green) covered for 1 s while hitting = turn 180. Without such armour (`OursWorn`): a skill that missed with the plate unseen. "Plate unseen" alone was wrong 2 of 3 times (the plate hides behind the boss bars, a giant Hellbringer's always).
  A small boss (zoomed in) that got out of sight was not found again in 4 of 185 raids (45 s lost, then the old aiming for the whole raid; pictures: `research/raids/slow_20270102151058_w8`). Since 2027-01-02 `SmallZoom` goes out after 10 s, in again after 20, and `TurnOff` gives up on that wave only (`offWave`): not seen live yet, look for "turning to the boss again".
  Wave 8: `Glow(true)` (plates.ahk) follows the grey boss and its beam in the red arena, a look every 250 ms. Under 30% health `Plates()` works out how long the line must be from the boss bar (`left`): a "Spatial" Asura has a purple name and no orange level. Not to try again: looking for far, dark enemies without a plate in waves 1-7 (ran to the arena's edge after dark specks, 173 -> 190 s, 2026-12-30). A boss search over 4 s saves pictures in `research/raids/slow_*`.
  Asura floats out of reach in the first seconds of wave 10: no strike for 1.2 s = it takes the golem. Tests: `test_plates.ahk`, `test_turn_aim.ahk`. The watchdog gives up after 6 restarts in an hour: while tuning, start a fresh one each time.
- Guild boss (`guild.ahk`, since 2026-12-27): on only when `%LOCALAPPDATA%\ForgeMacro\guild_times.txt` has times (set in the app: Settings, Guild boss; `2:00,20:00,boss 1,after 2`, boss / after = loadouts, 0 = don't change; `utc 540` = the clock the times were saved on, minutes ahead of UTC: `GuildNow`, also in abyss.py and forge_app.py). `raids.ahk --live --guild-now` runs it once (no boss within 20 min: only the trip there and back). Never click Save beside Equip.
  It walks to the rune circle (4.5 s) and swings to every side until the popup: hit live 2026-12-30 3:00. `guild_done.txt` = when the last one was done: not a second time within an hour.
  `HitGuildBuff` = the purple "Prismatic Shift" / blue "Polar Shift" box bottom left (from a real Asura fight; only a weapon with those ores shows it, without it the macro stops hitting after 12 s). The whole run worked live 2026-12-28 2:00, except what changed after it: `HitGuildDead` (the "defeated" / "mailbox" message, not the bar, says it is over) and the way back by "Return to Main World" (rejoin only if that fails); pictures of the last boss: `guild_last\`. Tests: `test_raid_detect.ahk` with `research/guild/`. The user: the guild boss system changes after the week of 2026-12-27.
- Screen sizes: the full chain works at 2880x1800 and a REAL fullscreen 1920x1080 (switch the display to test; a resized window lays the UI out differently).
  The 1080 E patch also fits real frames of 1366x768, 1440x900, 1600x900, 1680x1050, 1920x1200 and 2560x1440 (2026-12-24): no patch per width needed there.
  StarDesk's virtual screen: map, menus and rejoin worked on it at 1920x1080 (2026-12-24); it pulls other sizes back to that within seconds.
- The game's UI does NOT shrink uniformly with the width: search buttons over a wide size range, never one scale. Re-test the Python macro's `WIDE_MENU_SCALES`
  at 1080 AND 2880 after any change.
- The game opens the Events (F3) window by itself on every new server (joining, entering a raid, back on the island) while the daily reward is unclaimed. It hides the HUD and RAID VICTORY:
  every step that waits for the screen after a server change must survive it (`CloseEvents`, raids.ahk; froze every raid for 7 h on 2026-12-21).
- Reading small screens: `ReadEnlarged` (raidlib.ahk) enlarges with GDI+ mode 7. The OCR library's own enlarging has hard edges and reads far worse, and for files (`OCR.FromFile` with a scale) it enlarges twice.
  A full scan at 1920x1080 takes 95 ms plain and about 290 ms at 2x: hence `Scan.Look`, for loops. Try another scale with `FORGE_SCAN_SCALE` and tests/test_raid_detect.ahk (`FORGE_SHOTS`, `FORGE_SHOT_W`, `FORGE_SHOT_H`).
- A wave 1-7 that never ends (2026-12-25, wave 7 for 50 min, the server still connected): `WAVE_STUCK_MS` saves `stuck_*.png` and rejoins. It must stay under the watchdog's `STALE_S`, whose restart only picks the same wave up again.
- Recovery: `RejoinGame` tries every 5 min for 3 h; `gRejoining` keeps `CheckDisconnect` from starting a second one inside it. "paused (F6" in the log keeps the watchdog's hands off.
- The PC must be unlocked: behind the lock screen nothing can be read or pressed (the macro waits with "Roblox isn't in front").
- `FaceNorth` can not be skipped after a rejoin: the camera is not north there (compass read 33, the door was missed, 2026-12-20). The inventory slides up after T: wait before clicking a tab.
  The teleport question slides in too (`SettledAsk`): YES rests at 1020,973 at 2880x1800, a click at y 1000 or lower was read on the way and misses.
- `boss.ahk`, `raidlib.ahk` and `raiddetect.ahk` are parts of raids.ahk: validate `ahk\raids.ahk`, never them alone.

## Traps
- AHK ignores case: a local `turnState` hides the function `TurnState()` in the whole function, an error only when it runs (`/validate` says nothing). `python tests/test_ahk_names.py` finds these: run it after editing ahk/.
- AHK v2 traps found 2026-12-15: a script that includes only `raidlib.ahk` and uses variables defined in `boss.ahk` gets an "unassigned variable" warning dialog at load, hidden behind fullscreen Roblox, so it looks like a hang (keep functions next to their variables); `ln` is a built-in function (do not use it as a variable); `//` wants integers (`Round` a calibrated distance).
- Editing the live macro: copy `ahk/raids.ahk` to `ahk/raids_tmp.ahk`, edit the copy, validate it, `mv` it over `raids.ahk`, commit. The running process keeps
  its old code; restart it at a cycle boundary (`Stop-Process` the raids.ahk pid, the watchdog restarts it in ~15 s).
- Raids OCR: search text only in tight regions and as whole words (the OCR drops letters from small text, and a short word like
  "Skip" matched the capture tooltip). Never draw anything over the game while it runs (a tooltip is read as game text).
  `ahk/boss.ahk` can't be validated alone (it needs raids.ahk's helpers; the validator hangs): validate `ahk\raids.ahk`.
  A script with an error dialog stays alive: stop only the process you started.
