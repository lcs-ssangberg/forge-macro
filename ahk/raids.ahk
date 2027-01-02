#Requires AutoHotkey v2.0
#SingleInstance Force
#Include raidlib.ahk
#Include raiddetect.ahk
#Include boss.ahk
#Include plates.ahk
#Include turnaim.ahk
#Include guild.ahk
; Raids. One cycle = the BOSS half (boss.ahk: M map -> Asura's Temple -> door -> mythic boss -> 4 tickets) then the RAID half
; (Tower of Hell, solo): F3 menu -> Dungeons -> Tower of Hell -> squad 1 -> FIND MATCH -> fight (hold the attack, spin with
; W A S D, z and x now and then) until "RAID VICTORY" -> Reveal All -> Retry -> ... for RAIDS raids -> Go To Island.
; Start on the island (boss half first) or inside a raid / on its win screen (it carries on from there).
; Reads the screen with Windows' OCR and finds buttons by their text (raidlib.ahk / raiddetect.ahk). The Python macro must
; NOT be running (it binds F6 / F8 too): this is its own thing, used instead of it.
;
;   AutoHotkey64.exe ahk\raids.ahk --check          5 s to bring Roblox forward, then: what does each detector see? (no input at all)
;   AutoHotkey64.exe ahk\raids.ahk                  DRY RUN: finds its first target, logs what it would do, stops. Sends nothing.
;   AutoHotkey64.exe ahk\raids.ahk --move           same, but the mouse moves onto the first target (never clicks)
;   AutoHotkey64.exe ahk\raids.ahk --live [--raids N] [--cycles N] [--boss-only | --raids-only]
;                                                   the real thing: default 4 raids per boss kill, 1 cycle (--cycles 0 = until stopped)
;   ... --gather                                    waves 1-7: wait for the crowd, then hit (turnaim.ahk); without it the tried and tested way
; F6 = run / pause, F8 = quit. Pausing, quitting, an error or Roblox losing focus lets go of the mouse and W A S D.
; Log: %LOCALAPPDATA%\ForgeMacro\raids.log (what happened), raid_wins.log (the text of each win screen: the drops).
; Nothing is drawn over the game (a tooltip would be read by the OCR as text): it beeps instead. Start = rising, stop = falling.

; ---- settings (tune after watching) ----
RAIDS := 4                     ; raids per run (4 tickets = one mythic boss kill)
KEY_MS := Map("w", 70, "a", 70, "s", 70, "d", 70)   ; how long each spin key is held (user 2026-12-19: slower, the attack didn't seem to land all the time at 50; was 100 before "spin faster". Keep the four equal: an A-long / D-short bias made the character drift LEFT)
SKILL_KEYS := ["x"]             ; the skills pressed. x only: the user wants z off in the raids (2026-12-14)
BOSS_WAVE_FROM := 8             ; waves 8, 9, 10 have the bosses (the HP watch and the hold variants start here)
SKILL_FROM_WAVE := 8            ; the x skill is used from this wave on...
SKILL_MIN_HITS := 3               ; waves 8 and 9: the skill needs this many damaging bar readings in a row (user 2026-12-19: not one random shot, it can be the reflection of our own damage; one hit shows in about two readings)
SKILL_MIN_BOSS_HP := 0.5          ; waves 8 and 9: the skill only while the boss bar reads above this (a boss already low is finished by the swings; user, 2026-12-15). Wave 10 casts on every cooldown
SKILL_SPAM_WAVE := 10           ; ... once in each of waves 8 and 9, and on every cooldown in wave 10 (user, 2026-12-15: the skill-damage buff grows 4% a second to a cap of 140% and resets on every cast, wave 10 bosses have far more health and hit back; the dash also moves you off the boss)
SKILL_PRE_MS := 600               ; stop attacking this long before the key (the swing in progress has to end, or the skill doesn't start)
SKILL_ANIM_MS := 1000          ; ... and stay off the attack this long after it (the skill's own animation)
SKILL_RETRY_MS := 3000         ; no cooldown showing after a press = it didn't fire: try again this soon
SKILL_LEAD_MS := 400             ; the skill is started this long before its cooldown ends: UseSkill stops attacking for SKILL_PRE_MS first, so the press lands ~0.2 s after the cooldown ends (a press before it does not fire and costs a retry)
SKILL_EVERY_MS := 18000        ; x has an 18 s cooldown. In the raids it is only pressed while a boss health bar is up (waves 8-10)
SCAN_EVERY_MS := 1500          ; how often the fight looks for the win screen
RAID_TIMEOUT_MS := 600000      ; a raid takes ~4.5 min: after 10 min something is wrong
WAVE_STUCK_MS := 180000        ; waves 1-7 take 10-75 s: one that lasts this long never ends (2026-12-25: wave 7 stood still for 50 min). Keep it under the watchdog's STALE_S: its restart picks the same wave up again
CLICK_GAP_MS := 350            ; the pause after every click / key press of the menus (user 2026-12-19: shorter; was 700)
STEP_TIMEOUT_MS := 8000        ; menus: how long to wait for the next screen

LOGDIR := EnvGet("LOCALAPPDATA") "\ForgeMacro"
LOGFILE := LOGDIR "\raids.log"
WINSFILE := LOGDIR "\raid_wins.log"
CYCLES := 1                    ; boss + raids, this many times (0 = until stopped)
DO_BOSS := true
DO_RAIDS := true
paused := true
quitting := false
runStart := A_TickCount
RUN_FROM := FormatTime(, "yyyy-MM-dd HH:mm:ss"), lootFrom := RUN_FROM   ; lootFrom: the last message with the totals
statWon := 0
statFailed := 0
cycleTotal := 0
capCount := 0
dcNext := 0
alertAt := Map()
bbPid := 0                     ; boss bar reading (boss_bars.py) in the background
bbNext := 0
bbSum := -1                    ; the bars' fill added up (-1: no bar)
bbPresent := false
bbHitAt := 0                   ; when the swings last landed
bbLaunchN := 0, bbResN := 0, bbInst := -1   ; reading counters: launches, the launch the last result belongs to, the bar fall per second over its window (-1: none)
bbDmgRun := 0                  ; damaging bar readings in a row (a lone hit, or the reflection of our own damage, is one or two: the skill on waves 8 and 9 waits for SKILL_MIN_HITS)
bbDmgAt := 0                   ; when damage was last really seen on the boss bar (no benefit of the doubt, unlike bbHitAt): the skills wait for it
bbRate := 0                    ; how fast the bars are falling (fraction per second, smoothed)
bbBest := 0                    ; the best rate seen
bbLastAt := 0                  ; when the last reading came back
bbLogAt := 0
bbWave := 0                    ; the raid wave (for the damage estimate)
bbReads := []                  ; the bar readings of the current boss wave: {t, sum}
bbSeen := false                ; did a reading ever come back (else the old rule is used)
arenaU := ""                   ; the arena calibration (a Map when it worked)
arenaPid := 0
arenaNext := 0
checkOnly := false
autoStart := false
forceBoss := false            ; --force-boss: the first cycle starts with the boss step whatever the screen shows (e.g. after killing a macro in the middle of the boss fight)
doSell := false
gUnsold := true                 ; the stash may be full: set at the start and whenever a run begins its raids, cleared by a successful sale. A run that ends in an error (or a restart) never reaches its sale, and a full stash makes FIND MATCH do nothing: the next cycle sells first
SELL_EACH_CYCLE := true         ; after each cycle's raids, on the island: sell through the inventory (the stash then starts every cycle empty; a full stash mid-chain is still sold off)
MAX_HOURS := 0                 ; --max-hours N: stop after the cycle that ends past N hours (0: no limit)
ERRORS_MAX := 10               ; this many errors within 30 minutes stop the run for good (one error: wait, work out where the game is, go on; each wait is longer than the last: 20 s, 40 s ... up to 2 min, so a blocked path (a world event) can pass)
CAPTURE_MAX := 8               ; --capture-waves takes bursts in at most this many raids (the first raid of a cycle)
FACING := false                ; boss waves: stop spinning, hold one facing and turn 90 degrees whenever the boss bar stops falling (--facing turns it on: the first live try turned every 3 s and the waves took minutes)
BARS := true                   ; read the boss bars (boss_bars.py) in every mode: the damage rate goes to the log, and the x skill is pressed only while the bars fall
FACING_TEST := false            ; the facing experiment on 1 raid in 4 (--no-facing-test: off). Per boss wave: spin and measure how fast the bars fall, face each of W D S A for FACE_DWELL_MS and measure again, keep the best side only if it beats spinning by FACE_GAIN
DEATH_WATCH := true             ; boss waves: read the HP numbers (bottom middle) every 2.5 s; at 0 click the resurrection button (found by its text) and put the sword out again (1, 2). Below 30 % HP and at death it saves a screenshot (lowhp_* / death_* in the log folder) and logs the low-middle text, to learn what the button says
REVIVE_WORDS := ["Revive", "Resurrection", "Resurrect", "Stone"]   ; "Revive" first: the first live death (2026-12-15, 1080) read "RESURRECTION STONE ... REVIVE": the click on the stone's title did not revive, the REVIVE label is the button
HOLD_MAX_WAVE := 10              ; hold only in waves up to this one: the A/B overnight 2026-12-15 (16 spin / 12 hold raids, all won, both ~215 s) had hold faster in wave 9 (27.5 s against 35.6 s) and slower in wave 10 (55.2 s against 44.9 s)
HOLD_MODE := "hold"               ; boss waves (8-10): "hold" = stand still while the boss bars fall, spin only after FACE_PATIENCE_MS without damage (the boss fight's rule); "spin" = spin all the time; "ab" = hold on odd cycles, spin on even ones (--hold / --spin / --ab force one). Default "spin": the overnight A/B 2026-12-15 had spin 28/28 won (211 s) and hold 24/27 won (217 s) The summary line and raid_stats.csv name the variant
FACE_DWELL_MS := 2600          ; each side is held this long (two bar readings)
FACE_GAIN := 1.25              ; a side must kill this much faster than spinning to be kept
SKILL_HIT_RATE := 0.04          ; waves 8 and 9: a reading counts towards SKILL_MIN_HITS only when the bar fell faster than this per second
HIT_RATE := 0.02                ; one boss bar reading shows real damage when the bar fell faster than this per second (2 %/s: well above reflection damage and the first-second noise)
SWEEP_LAUNCHES := 2            ; hold mode, waves 8-10: each side is faced for this many bar readings (about 1.4 s each) before the next one is tried
FACE_PATIENCE_MS := 3000       ; no damage to the boss for this long = the swings miss: face the next direction
FACE_TAP_MS := 150             ; a key tapped this long turns the character that way (it moves less than a step)
FACE_MIN_RATE := 0.0025        ; the swings land when the boss bars fall faster than this per second (a fraction of a bar: 0.25 %/s; reflection damage alone is well under that)
FACE_RATE_SHARE := 0.4         ; ... and at least this share of the best rate seen so far in the wave (so it also holds when the damage grows)
BOSS_HP := Map(8, 538389, 9, 1237152, 10, 1424965)   ; boss health per wave (wave 10: the two bosses averaged, Golem 1,460,484 and Asura 1,389,446, the bars' fractions are averaged too): only for the damage estimate in the log
REWARDS_VISIBLE := 18          ; the win panel shows this many reward cards without scrolling: only more than that needs the wheel
ARENA := false                 ; (off by default since 2026-12-19, user: centering matters little and drift was never a problem; --arena turns it on) keep the character in the middle: measure how far the arena has drifted on screen (arena_shift.py) and walk back (--no-arena: don't)
ARENA_TOL_PX := 90             ; a drift smaller than this is left alone
ARENA_MIN_RESP := 0.45         ; ... and a reading less sure than this is ignored (explosions fill the screen)
ARENA_MAX_FIX_MS := 900        ; one correction holds a key at most this long (then it measures again)
ARENA_EVERY_MS := 2500         ; how often it measures
ARENA_CAL_MS := 250            ; calibration: how long D and W are held to see how far they move the arena (a small step keeps the pictures alike)
BAR_EVERY_MS := 700            ; boss bar readings this far apart (each takes ~0.6 s)
ARENA_CAL_RESP := 0.25         ; ... and the least sure a calibration reading may be
TOPDOWN := false               ; (off by default since 2026-12-19, user: nothing needs it; --topdown turns it on) at the start of a raid cycle (the first raid only: the camera stays) tilt the camera straight down and zoom out (--no-topdown: leave it)
TOPDOWN_DRAG_PX := 5000        ; as config.json topdown_sell.tilt_drag_px: the tilt stops at its limit (straight down)
TOPDOWN_ZOOM_STEPS := 15       ; steps of the zoom-out key o (0.12 s each, like zoom_step_s)
REC := false                    ; --record: in the first raid of a run, boss waves 8-10: one frame a second (research\raids\rec_*) and every boss bar reading (rec_bars.csv, same A_TickCount clock as the rec lines in the log), to work out where the bosses are when the bar isn't falling. Changes nothing else
CAPTURE_WAVES := []            ; --capture-waves: take screenshot bursts by itself in these waves (for working out where the bosses come from)
gNoStart := 0                 ; "timed out waiting for the raid to start" errors since a raid last started (3: stop the run and alert)
failStreak := 0               ; errors since the last finished cycle (2 in a row: leave and rejoin the game)
PYTHON := "python"
REJOIN_LOAD_MS := 150000        ; a rejoin that has not loaded after this long: leave and join again (60 s was too short for a slow PC: it loaded in 62 s, 2026-12-21, and the macro left each time just before)
REJOIN_AGAIN_MS := 300000      ; the game did not come back (no internet, Roblox down): try again this often ...
REJOIN_GIVE_UP_MS := 10800000  ; ... for this long, then the run ends
PULL_IDLE_MS := 120000         ; Roblox is only pulled to the front (and left / joined again) once nobody has touched the mouse or keyboard for this long (the user, 2026-12-28)
InstallKeybdHook(), InstallMouseHook()   ; for A_TimeIdlePhysical: your own input only, not the macro's
CLOSED_MS := 180000            ; no Roblox window at all for this long (it crashed or was closed): join the game again
NO_RAID_MS := 90000            ; a fight that shows nothing of a raid for this long: the raid is over (15 s after a long pause)
gRejoining := false            ; Reconnect / rejoin is busy: the disconnect check leaves it alone
PLACE_ID := "76558904092080"   ; The Forge (roblox.com/games/76558904092080)
doRejoin := false
doGuild := false
doGuildOnly := false
doAbyss := 0                    ; --abyss-boss N: only the boss of floor N of the Abyss, for abyss.py
DllCall("winmm\timeBeginPeriod", "uint", 1)   ; (Sleep(5) took 16 ms)
ProcessSetPriority "AboveNormal"   ; (a busy PC made each look at the boss bars take over 200 ms, 2026-12-29)
ROOT := A_ScriptDir "\.."

i := 1
while i <= A_Args.Length {
    a := A_Args[i]
    if a = "--live"
        gMode := "live"
    else if a = "--move"
        gMode := "move"
    else if a = "--check"
        checkOnly := true
    else if a = "--sell"
        doSell := true
    else if a = "--rejoin"
        doRejoin := true
    else if a = "--guild-now"
        doGuild := true
    else if a = "--abyss-boss" && i < A_Args.Length
        doAbyss := Integer(A_Args[++i])
    else if a = "--guild-only"
        doGuildOnly := true
    else if a = "--topdown"
        TOPDOWN := true
    else if a = "--no-topdown"
        TOPDOWN := false
    else if a = "--arena"
        ARENA := true
    else if a = "--no-arena"
        ARENA := false
    else if a = "--max-hours" && i < A_Args.Length
        MAX_HOURS := Number(A_Args[++i])
    else if a = "--no-sell"
        SELL_EACH_CYCLE := false
    else if a = "--autostart"
        autoStart := true
    else if a = "--force-boss"
        forceBoss := true
    else if a = "--no-facing"
        FACING := false
    else if a = "--facing"
        FACING := true
    else if a = "--no-facing-test"
        FACING_TEST := false
    else if a = "--facing-test"
        FACING_TEST := true
    else if a = "--hold"
        HOLD_MODE := "hold"
    else if a = "--spin"
        HOLD_MODE := "spin"
    else if a = "--ab"
        HOLD_MODE := "ab"
    else if a = "--old-aim"
        TURN_AIM := false
    else if a = "--no-hunt"
        HUNT := false
    else if a = "--gather"
        GATHER := true
    else if a = "--gather-test"
        gGatherTest := true
    else if a = "--record"
        REC := true
    else if a = "--capture-waves"
        CAPTURE_WAVES := [8]                 ; (wave 8 is the one that matters: its boss walks slowly; the others reach you fast)
    else if a = "--raids" && i < A_Args.Length
        RAIDS := Integer(A_Args[++i])
    else if a = "--turn" && i < A_Args.Length
        TURN_DEG := Number(A_Args[++i])
    else if a = "--cycles" && i < A_Args.Length
        CYCLES := Integer(A_Args[++i])
    else if a = "--boss-only"
        DO_RAIDS := false
    else if a = "--raids-only"
        DO_BOSS := false
    i += 1
}

if TURN_AIM
    gShiftLock := -1             ; (a macro that was killed may have left it on)
if autoStart                    ; (started by ahk\watchdog.ahk: no F6 needed)
    paused := false
F6::Toggle()
F8::Quit()
OnMessage(0x5555, (*) => (Quit(), 0))   ; the launcher (ahk\main.ahk) stops a run by posting this message: the same as F8, and unlike a Send it reaches this script
OnExit((*) => (ReleaseAll(), ShiftLock(false), 0))   ; whatever ends this script (a second copy replacing it included) lets go of the mouse and the keys

if doAbyss {
    gMode := "live", paused := false, done := false
    try done := AbyssBoss(doAbyss)
    catch as e
        Log("abyss: " e.Message "  (" e.What ", line " e.Line ")")
    ExitApp(done ? 0 : 1)                             ; (OnExit lets go of the keys and of shift lock)
}
try {
    if checkOnly
        CheckNow()
    else if doSell
        SellOnly()
    else if doRejoin {
        gMode := "live"
        RejoinGame()
    }
    else if doGuild {
        gMode := "live", paused := false
        WinActivate(ROBLOX)
        Sleep(1500)
        GuildBoss()
    }
    else
        RunForever()
} catch as e {
    if e.Message != "quit" {
        Log("STOPPED: " e.Message "  (" e.What ", line " e.Line ")")
        SoundBeep(300, 700)
        if e.Message != "disconnected"            ; (that one has been alerted)
            Alert("Raid macro STOPPED", e.Message, "urgent")
    }
}
ReleaseAll()
Log("finished")
SoundBeep(500, 150)
ExitApp()

; ------------------------------------------------------------------------------------------------ flow
Main() {
    global gUnsold
    Log("---- raids: mode " gMode ", boss " (DO_BOSS ? "yes" : "no") ", " (DO_RAIDS ? RAIDS : 0) " raid(s) per cycle, cycles " CYCLES ". F6 starts.")
    try Log("game " GameRect().w "x" GameRect().h ", Windows scaling " Round(DllCall("user32\GetDpiForSystem", "uint") / 96 * 100) "%, AutoHotkey " A_AhkVersion ", raids.ahk of " FormatTime(FileGetTime(A_ScriptFullPath), "yyyy-MM-dd HH:mm") ", OCR " OcrLang() " of " Trim(StrReplace(OCR.GetAvailableLanguages(), "`n", " ")))   ; (a tester's log says what it ran on)
    SoundBeep(700, 120), SoundBeep(900, 120)
    if gMode != "live" {                     ; dry / move runs send nothing, so they need no F6: bring Roblox forward and go
        global paused
        paused := false
        WinActivate(ROBLOX)
        Sleep(1500)
    } else if !paused {                      ; (--live --autostart, e.g. from the watchdog: nobody presses F6 or clicks the game)
        WaitUserIdle(true)
        try WinActivate(ROBLOX)
        Sleep(1500)
    }
    Gate()                                   ; (--live) waits for F6 and for Roblox to be in front
    if doGuildOnly
        return GuildOnly()
    cycle := 0
    Loop {
        cycle += 1
        s := Scan.Screen()
        stage := HitVictory(s) ? "win" : (HitFailed(s) ? "failed" : ((HitEnemiesLeft(s) || WaveNumber(s) > 0 || HitBossHp(s)) ? "fight" : "menu"))   ; (in a boss wave "ENEMIES LEFT" is covered: the wave banner or a boss bar says a raid is on)   ; (a raid already going on is finished first)
        if forceBoss {
            global forceBoss
            stage := "menu", forceBoss := false
            Log("--force-boss: starting with the boss step")
        }
        Log("cycle " cycle ": starting at " stage)
        if SELL_EACH_CYCLE && gMode = "live" && gUnsold && stage = "menu" {
            try {
                SellStash()
                gUnsold := false
            } catch as e {
                if e.Message = "quit"
                    throw e
                Log("the sale at the start of the cycle failed (going on): " e.Message)
            }
        }
        if stage = "menu" && gMode = "live" && RAID_LOADOUT && FileExist(GUILD_MARK)
            SetLoadout(RAID_LOADOUT)             ; (a guild boss that was cut short left the wrong gear on)
        if stage = "menu" && DO_BOSS && GuildDue(GUILD_CYCLE_MIN)
            GuildBoss()
        if stage = "menu" && DO_BOSS
            BossHalf()
        else if stage = "fight" && DO_BOSS && !DO_RAIDS {   ; a boss-only run that finds a boss bar already up: carry on with that fight
            Log("boss: a fight is on already")
            FightBoss(true)
        }
        if DO_RAIDS
            RaidHalf(stage)
        Log("cycle " cycle " done")
        if CycleDone() = "goal"
            break
        if CYCLES > 0 && cycleTotal >= CYCLES   ; (not `cycle`: that starts again at 1 after an error)
            break
        if MAX_HOURS > 0 && A_TickCount - runStart > MAX_HOURS * 3600000 {
            Log("the time limit (" MAX_HOURS " h) is up: stopping after this cycle")
            Report("summary", "Raid macro finished", "The " MAX_HOURS " h limit is up. " statWon " raids won, " statFailed " failed, " cycleTotal " cycles.")
            break
        }
    }
}

AbyssBoss(floor) {   ; a boss floor of the Abyss, fought like wave 10: abyss.py has left the cage, zoomed out as far as the raids do, and goes on afterwards. False: no way to hit it
    global gAbyss := true, dcNext := A_TickCount + 600000   ; (abyss.py looks for a disconnect itself)
    start := A_TickCount, sawBar := start + 3500, t := TurnState(), t.zoomed := true
    Log("abyss: floor " floor ", the boss as in the raids")
    while A_TickCount - start < 300000 {
        from := A_TickCount
        Nap(5)
        if A_TickCount - from > 3000                  ; (a pause)
            sawBar := A_TickCount
        if !TurnAim(t, floor, 10)
            return false
        if bbPresent {
            sawBar := A_TickCount
            if !gHeldKeys.Has("LShift")
                AttackDown()
        } else {
            AttackUp()                                ; (dead: the mouse is in the middle, where the cards come up)
            if A_TickCount - sawBar > 1500 {
                Log("abyss: floor " floor ": the boss bar is gone after " Round((A_TickCount - start) / 1000) " s")
                return true
            }
        }
    }
    return false
}

RunForever() {   ; Main(), and when something goes wrong: wait, then start a cycle again from wherever the game is (Main works that out)
    global failStreak, gNoStart
    errs := []
    Alert("Raid macro started", "mode " gMode ", " (CYCLES = 0 ? "until stopped" : CYCLES " cycle(s)") ", " (MAX_HOURS ? MAX_HOURS " h limit" : "no time limit"), "low")
    Loop {
        try {
            Main()
            break
        } catch as e {
            if e.Message = "quit" || e.Message = "disconnected"
                throw e
            Log("ERROR (recovering): " e.Message "  (" e.What ", line " e.Line ")")
            ReleaseAll()
            if InStr(e.Message, "raid to start") || InStr(e.Message, "no raid tickets") {   ; no raid ever starts (a full stash that selling doesn't clear, no tickets...): looping on it for hours helps nobody
                gNoStart += 1
                if gNoStart >= 3 {
                    Alert("Raid macro STOPPED", "no raid started 3 times in a row (stash full?). The last: " e.Message, "urgent")
                    throw e
                }
            }
            now := A_TickCount
            errs.Push(now)
            while errs.Length && now - errs[1] > 1800000
                errs.RemoveAt(1)
            if errs.Length >= ERRORS_MAX {
                Alert("Raid macro STOPPED", errs.Length " errors in 30 minutes. The last: " e.Message, "urgent")
                throw e
            }
            Alert("Raid macro error (recovering)", e.Message, "default")
            failStreak += 1
            if failStreak >= 2 && gMode = "live" {   ; the second failure in a row: a fresh game (camera, character, screens) beats waiting
                RejoinGame()
                failStreak := 0
            } else {
                try Nap(Min(120000, 20000 * errs.Length))   ; let it settle (a loading screen, a message, an event that blocks the path): longer each time
                catch as e2 {   ; (a disconnect during this wait was put right already: that must not end the run)
                    if e2.Message = "quit" || e2.Message = "disconnected"
                        throw e2
                    Log("while waiting: " e2.Message)
                }
            }
            Log("recovering: starting a cycle again from wherever the game is")
        }
    }
}

CycleDone() {
    global cycleTotal, failStreak, lootFrom
    failStreak := 0
    cycleTotal += 1
    Log("totals: " cycleTotal " cycle(s), " statWon " raid(s) won, " statFailed " failed, " Round((A_TickCount - runStart) / 60000) " min running")
    if GoalReached() {
        Log("THE GOAL IS REACHED: every ore of the list in the app is there. Stopping")
        Report("summary", "You have all the ores you wanted: raids stopped", statWon " raids won, " statFailed " failed, " cycleTotal " cycles.")
        return "goal"
    }
    if Mod(cycleTotal, 3) = 0 {   ; (its loot since the last one: counted from the start, one Galaxite was in every message of the run, 2026-12-28)
        Report("summary", "Raid macro: " cycleTotal " cycles", statWon " raids won, " statFailed " failed, " Round((A_TickCount - runStart) / 60000) " min (loot: since the last of these messages)", lootFrom)
        lootFrom := FormatTime(, "yyyy-MM-dd HH:mm:ss")
    }
}

Report(what, title := "", text := "", from := "") {   ; messages with loot (raid_report.py), in the background: "raid" = a rare drop of the raid just won, "summary" = the totals of this run
    if gMode != "live"
        return
    if title != ""
        Log("MESSAGE: " title " - " text)
    try Run(Format('"{1}" -W ignore "{2}\raid_report.py" {3} "{4}" "{5}" "{6}"', PYTHON, ROOT, what, title, text, from || RUN_FROM), ROOT, "Hide")
}

GoalReached() {   ; only when the user set a goal in the app ("Stop the raids when I have all of these", off by default): are those ores there now?
    if gMode != "live" || !FileExist(LOGDIR "\goal.json")
        return false
    try {
        Run(Format('"{1}" -W ignore "{2}\raid_report.py" goal', PYTHON, ROOT), ROOT, "Hide", &pid)
        h := DllCall("OpenProcess", "uint", 0x101000, "int", 0, "uint", pid, "ptr")   ; (its exit code can be read as long as this is open)
        end := A_TickCount + 120000
        while ProcessExist(pid) && A_TickCount < end
            Nap(250)
        code := 0
        DllCall("GetExitCodeProcess", "ptr", h, "uint*", &code)
        DllCall("CloseHandle", "ptr", h)
        Log("goal: " (code = 10 ? "everything is there" : "not everything is there yet"))
        return code = 10
    } catch as e {
        if e.Message = "quit" || e.Message = "disconnected" || InStr(e.Message, "rejoined")
            throw e
        Log("goal: could not be checked: " e.Message)
    }
    return false
}

NextGather() {   ; --gather-test: every raid another wait for the crowd (raid_stats.csv says which). 0 / 1.5 / 3 / 5 s took 114 / 109 / 108 / 105 s for waves 1-7 (2026-12-31, 4-6 raids each): then 5 / 6.5 / 8 / 10 s took 108 / 106 / 111 / 112 s (5 each): so round 6 (5 / 6 / 7 s with the Greataxe: 110 / 114 / 114 s, 7 each). 2 / 3.5 / 5 s took 115 / 116 / 110 s (4 each): 5 s stays, shorter waits gain nothing (2027-01-01). Three waits and four raids: each wait meets every raid number
    global GATHER, GATHER_MS, GATHER_BLIND_MS
    static waits := [5000, 6000, 7000], i := Random(0, 2)
    if gGatherTest
        i := Mod(i, 3) + 1, GATHER := true, GATHER_MS := waits[i], GATHER_BLIND_MS := GATHER_MS + 7000
}

CountRaid(res) {
    global statWon, statFailed
    if res = "won"
        statWon += 1
    else if res = "failed"
        statFailed += 1
}

Alert(title, msg, prio := "high") {   ; a phone / Discord message through the Python macro's notify (--setup-phone): the same title at most once in 5 minutes; nothing if none is set up
    global alertAt
    msg := StrReplace(msg, '"', "'")
    if alertAt.Has(title) && A_TickCount - alertAt[title] < 300000
        return
    alertAt[title] := A_TickCount
    Log("ALERT: " title " - " msg)
    if gMode != "live"
        return
    try Run(Format('"{1}" /c ""{2}" -W ignore "{3}\forge_topdown.py" --notify "{4}" "{5}" {6}"', A_ComSpec, PYTHON, ROOT, title, msg, prio), ROOT, "Hide")
}

CheckDisconnect() {   ; every 20 s while running: Roblox's Disconnected message ends the run (a rejoin isn't automated) with an alert
    global dcNext, gRejoining
    if gMode != "live" || gRejoining || A_TickCount < dcNext   ; (Rejoin waits with Nap, which comes here: without gRejoining it started itself again every 20 s and never got to RejoinGame)
        return
    dcNext := A_TickCount + 20000
    s := Scan.Screen([0.2, 0.12, 0.8, 0.9])
    if HitSignedOut(s) && WaitSignedIn()
        throw Error("rejoined after signing in")
    if HitDisconnected(s) {
        Alert("Raid macro: disconnected", "Roblox shows the Disconnected message: trying Reconnect", "high")
        gRejoining := true
        try {
            if !Rejoin()
                RejoinGame()
        } finally
            gRejoining := false
        throw Error("rejoined after a disconnect")   ; RunForever starts a cycle again from wherever the game is
    }
}

HudUp() {   ; the game's own HUD is showing (the "Leaderboard" tab, top right): a loaded game, not a loading screen or the Roblox home page
    try return !!Scan.Screen([0.7, 0.02, 1.0, 0.16]).Find("Leaderboard", [0, 0, 1, 1])
    return false
}

RejoinGame() {   ; RejoinTry until the game is back: an internet that is down for a while must not end the night. Throws "disconnected" when it gives up
    start := A_TickCount
    while !RejoinTry() {
        if A_TickCount - start > REJOIN_GIVE_UP_MS {
            Alert("Raid macro: DISCONNECTED", "the game did not come back in " REJOIN_GIVE_UP_MS // 3600000 " hours: the macro stopped", "urgent")
            throw Error("disconnected")
        }
        Alert("Raid macro: can't join the game", "trying again every " REJOIN_AGAIN_MS // 60000 " minutes (F8 stops the macro)", "high")
        end := A_TickCount + REJOIN_AGAIN_MS
        while A_TickCount < end {
            Log("rejoin: the next try is in " Round((end - A_TickCount) / 1000) " s")   ; (a quiet log would make the watchdog restart us)
            RejoinNap(Min(60000, Max(1, end - A_TickCount)))
        }
    }
}

RejoinTry() {   ; leave the game (Esc, L, Enter) and join it again by Roblox's link: camera, character and every screen start fresh. Loading for over 1 min: leave and join again (3 tries). true when the game is back
    Log("rejoin: leaving the game (Esc, L, Enter) and joining again")
    Alert("Raid macro: rejoining", "leaving the game and joining again", "low")
    t0 := A_TickCount
    closed := 0
    Loop 3 {
        ReleaseAll()
        if WaitSignedIn()
            return true
        WaitUserIdle()
        if A_Index > 1
            Log("rejoin: not loaded after " Round(REJOIN_LOAD_MS / 1000) " s: leaving and joining again (try " A_Index ")")
        if WinExist(ROBLOX) {
            RejoinNap(500)                            ; (RejoinNap, not Nap: leaving the game closes Roblox, and Nap would wait for it to be in front forever)
            for k in ["Escape", "l", "Enter"]
                if WinActive(ROBLOX)                  ; (never into another window)
                    TapKey(k), RejoinNap(700)
            t := A_TickCount
            while A_TickCount - t < 15000 && WinExist(ROBLOX) && HudUp()   ; (the game's HUD goes: we have left)
                RejoinNap(500)
        }
        Run("roblox://placeId=" PLACE_ID)
        t := A_TickCount
        while A_TickCount - t < REJOIN_LOAD_MS {   ; the game's HUD again = loaded in
            RejoinNap(1500)
            if WinExist(ROBLOX) && !WinActive(ROBLOX) && UserBusy() {   ; it loads behind your window: look at it later, don't join again
                WaitUserIdle(true), t := A_TickCount
                continue
            }
            if WinExist(ROBLOX) && A_TickCount - t > 5000 {
                if HudUp() {
                    RejoinNap(2500)                   ; (the character gets control)
                    Log("rejoin: back in the game after " Round((A_TickCount - t0) / 1000) " s")
                    return true
                }
                if WaitSignedIn()
                    return true
                if closed < 3 && CloseEvents(RejoinNap)   ; (it hides the HUD: the macro waited 3 x 150 s for it, 2026-12-21)
                    closed += 1
            }
        }
        try Log("rejoin: try " A_Index " timed out. Window: " (WinExist(ROBLOX) ? "yes" : "no") ". On screen: " SubStr(StrReplace(Scan.Screen().text, "`n", " | "), 1, 200))   ; (a tester's log must show what the game was doing)
    }
    Log("rejoin: the game never came back")
    return false
}

WaitSignedIn() {   ; Roblox signed out by itself (2026-12-24): only the player can sign in, and our keys would end up on that page. Hands off until the game is back; true when it had to wait
    if !WinActive(ROBLOX) || !HitSignedOut(Scan.Screen())
        return false
    Alert("Raid macro: Roblox is SIGNED OUT", "Sign in on this PC and join The Forge: the macro then goes on by itself. It presses nothing until then", "urgent")
    start := A_TickCount
    while !HudUp() {
        if A_TickCount - start > REJOIN_GIVE_UP_MS {
            Alert("Raid macro: SIGNED OUT", "nobody signed in for " REJOIN_GIVE_UP_MS // 3600000 " hours: the macro stopped", "urgent")
            throw Error("disconnected")
        }
        Log("rejoin: signed out, waiting for you to sign in and join the game")   ; (a quiet log would make the watchdog restart us)
        Loop 12 {
            RejoinNap(5000, false)                    ; (not pulling Roblox to the front: a code may have to be read in another window)
            if HudUp()
                break
        }
    }
    RejoinNap(2500)                                   ; (the character gets control)
    Log("rejoin: signed in and back in the game after " Round((A_TickCount - start) / 1000) " s")
    return true
}

Rejoin() {   ; click Reconnect on Roblox's Disconnected message (up to 3 tries, 2 min each for the game to load back); true once the message is gone
    Loop 3 {
        s := Scan.Screen([0.2, 0.12, 0.8, 0.8])
        hit := ""
        for ws in s.lines   ; the lowest "Reconnect": error 273's sentence ("Reconnect if you prefer...") has the word too, above the button (2026-12-17: 8 clicks on the sentence)
            for wd in ws
                if wd.n = "reconnect" && (hit = "" || wd.y > hit.y)
                    hit := {y: wd.y, cx: wd.x + wd.w // 2, cy: wd.y + wd.h // 2}
        if hit {
            p := s.Pt(hit)
            Log("rejoin " A_Index ": click Reconnect at " p.x "," p.y)
            RealClick(p.x, p.y)
        } else {
            Log("rejoin " A_Index ": no Reconnect button found (screen: " SubStr(StrReplace(s.text, "`n", " | "), 1, 200) ")")
            if RegExMatch(s.text, "i)out\s+of\s+date|update\s+Roblox") {   ; error 280 (2026-12-30) has only Leave: Roblox updates itself when it is started anew
                Log("rejoin: Roblox is out of date, closing it so that it updates")
                try ProcessClose(WinGetPID(ROBLOX))
                WinWaitClose(ROBLOX, , 15)
                return false                      ; (RejoinGame starts it again by its link)
            }
        }
        t := A_TickCount
        while A_TickCount - t < 120000 {
            Nap(5000)
            if !HitDisconnected(Scan.Screen([0.2, 0.12, 0.8, 0.7])) && A_TickCount - t > 20000 {
                Log("rejoin: the Disconnected message is gone, waiting for the game to load")
                Nap(25000)
                return true
            }
        }
    }
    return false
}

RaidHalf(stage) {
    global gUnsold
    gUnsold := true
    res := stage = "win" ? "won" : (stage = "failed" ? "failed" : "")
    Loop RAIDS {
        n := A_Index
        if n = 1 && stage = "menu"
            StartFromMenu()
        if !(n = 1 && (stage = "win" || stage = "failed"))
            res := Fight(n, !(n = 1 && stage = "fight"), n = 1)
        if Collect(n, res) = "noTickets" {
            Log("OUT OF RAID TICKETS after " n " raid(s): the panel shows No Ticket instead of Retry")
            break
        }
        if n < RAIDS && GuildDue(GUILD_RAID_MIN) {
            LeaveRaid()
            StartFromMenu()                      ; (the guild boss first)
            continue
        }
        if n < RAIDS && PressRetry(n) = "noTickets" {
            Log("OUT OF RAID TICKETS after " n " raid(s): not going on (the game said so)")
            break
        }
    }
    LeaveRaid()
    Log(RAIDS " raid(s) done, back on the island")
    if SELL_EACH_CYCLE && gMode = "live" {
        try {
            SellStash()
            gUnsold := false
        } catch as e {
            if e.Message = "quit"
                throw e
            Log("the cycle's sale failed (going on): " e.Message)
        }
    }
}

LeaveRaid() {   ; the last win screen: leave the raid. A click can get lost (the panel stood there for 20 s, 2026-12-31): then again
    Loop 3 {
        s := Scan.Screen()
        if leave := HitGoToIsland(s)
            Act("click", leave, "Go To Island", s)
        else if A_Index = 1
            throw Error("no Go To Island button on the last win screen")
        try {
            WaitFor((t) => !HitVictory(t) && !HitFailed(t), 8000, "the result panel to close")
            break
        } catch as e {
            if A_Index = 3 || !InStr(e.Message, "timed out")
                throw e
        }
    }
    Nap(4000)
}

StartFromMenu() {   ; a full stash (the game says so when FIND MATCH is clicked) is sold off, then the raid is started again
    if GuildDue(GUILD_RAID_MIN)
        GuildBoss()
    Loop 3 {
        r := TryStartRaid()
        if r = "started"
            return
        if r = "noTickets" {   ; (was taken for a full stash: it sold twice and then said the stash was full)
            if DO_BOSS
                throw Error("no raid tickets: the boss has to be beaten first")
            Log("OUT OF RAID TICKETS and no boss in this run: done")
            Alert("Raid macro finished", "no raid tickets left. " statWon " raids won, " statFailed " failed.", "default")
            throw Error("quit")
        }
        if A_Index = 3
            throw Error("the stash is still full after selling twice")
        SellStash()
    }
}

CloseEvents(wait := Nap) {   ; true if the Events (F3) window was open. The game opens it by itself on EVERY new server (joining, entering a raid, back on the island) while the daily reward is unclaimed: claim it, then close the window
    s := Scan.Screen()
    if mail := HitMailbox(s) {   ; (2026-12-22)
        ReleaseAll()
        if claim := HitClaimAll(s) {
            p := s.Pt(claim)
            Log("the Mailbox window: Claim All at " p.x "," p.y)
            RealClick(p.x, p.y)
            wait(2500)
        }
        p := s.Pt(mail)
        Log("the Mailbox window is open: closing it")
        RealClick(p.x + Round(MAILBOX_X_DX * s.gw), p.y)
        wait(1500)
        s := Scan.Screen()   ; (the Events window can be open too)
        if !HitAnyMenu(s)
            return true
    }
    if !HitAnyMenu(s)
        return false
    ReleaseAll()
    if claim := HitDailyClaim(s) {
        p := s.Pt(claim)
        Log("the Events window shows the daily reward: claiming it at " p.x "," p.y)
        RealClick(p.x, p.y)
        wait(2000)
    }
    Log("the Events window is open: closing it (F3)")
    TapKey("F3")
    wait(1500)
    return true
}

TryStartRaid() {   ; "started", or "full" when the stash is full
    s := Scan.Screen()
    if !HitAnyMenu(s) {
        Act("key", "F3", "open the menu")
        s := WaitFor(HitAnyMenu, 15000, "the F3 menu").s   ; (right after a teleport back to spawn the menu comes up slowly: 10 s once; not pressed twice, F3 toggles)
    }
    if !HitFindMatch(s) {
        if !HitTowerCard(s) {
            Loop 3 {                         ; (the F3 menu can open on the daily reward page: the Dungeons click then did nothing once, 2026-12-20 17:00. Click it again)
                Act("click", HitEventsMenu(s), "Dungeons", s)
                try {
                    s := WaitFor(HitTowerCard, A_Index < 3 ? 3500 : STEP_TIMEOUT_MS, "the Tower of Hell card").s
                    break
                } catch as e {
                    if e.Message = "quit" || A_Index = 3
                        throw e
                    s := Scan.Screen()
                    if !HitEventsMenu(s)
                        throw e
                    Log("the Tower of Hell card did not show: clicking Dungeons again")
                }
            }
        }
        Act("click", HitTowerCard(s), "Tower of Hell", s)
        s := WaitFor(HitFindMatch, STEP_TIMEOUT_MS, "the FIND MATCH button").s
    }
    Loop 5 {                                 ; squad size 1: the button says SOLO RUN underneath (tiny text: read at 2x)
        s := Scan.Screen([0.58, 0.64, 0.86, 0.78], 2)
        if HitSoloRun(s)
            break
        if A_Index = 5
            throw Error("couldn't set the squad to 1 (SOLO RUN never showed)")
        s := Scan.Screen([0.28, 0.62, 0.48, 0.76])          ; the SQUAD label is further left than SOLO RUN
        lab := HitSquadLabel(s)
        if !lab
            throw Error("lost the SQUAD label")
        Act("click", {cx: lab.cx, cy: lab.cy + Round(SQUAD_ARROW_DY * s.gw)}, "squad arrow (<)", s)
        Nap(500)
    }
    s := Scan.Screen()
    Act("click", HitFindMatch(s), "FIND MATCH", s)
    return WaitRaidStart("the raid to start")
}

WaitRaidStart(what) {   ; a raid has begun once "ENEMIES LEFT" shows; a full stash stops the queue
    end := A_TickCount + 90000
    start := A_TickCount
    nextNote := start + 3000
    shot := false, clickedAgain := false, retryAt := start + 5000
    Loop {
        Gate()
        s := Scan.Screen()
        if HitEnemiesLeft(s) || (WaveNumber(s) = 1 && !HitVictory(s))   ; (the wave is there 2 s before the enemies: time for the weapon and the camera)
            return "started"
        if A_TickCount > retryAt && RetryMissed(s) {   ; the click on Retry was not taken: it waited 90 s before the open panel until the game went back to the island (2026-12-29 05:14)
            Act("click", HitRetry(s), "Retry (again: the panel is still there)", s)
            retryAt := A_TickCount + 6000
        }
        if !clickedAgain && A_TickCount - start > 40000 && (fm := HitFindMatch(s)) {   ; still in the menu after 40 s: the server hand-off failed ("Traveling..." then back, 2026-12-15 01:24): FIND MATCH once more
            clickedAgain := true
            Log("  still on the menu after 40 s: clicking FIND MATCH again")
            Act("click", fm, "FIND MATCH (again)", s)
        }
        if HitStashFull(s) {
            Log("the stash is full (the game says so)")
            return "full"
        }
        if RegExMatch(s.text, NO_TICKETS_RE) {
            Log("no raid tickets (the game says so): " SubStr(StrReplace(s.text, "`n", " | "), 1, 200))
            try RunWait(Format('"python" "{1}\..\capture_shot.py" "{2}\no_tickets.png"', A_ScriptDir, LOGDIR), , "Hide")
            return "noTickets"
        }
        if A_TickCount >= nextNote && A_TickCount - start > 6000 {   ; the load takes ~18 s: after 6 s say what the screen shows (diagnosis)
            Log("  still waiting for " what ". On screen: " SubStr(StrReplace(s.text, "`n", " | "), 1, 220))
            if !shot {
                shot := true
                try RunWait(Format('"python" "{1}\..\capture_shot.py" "{2}\wait_last.png"', A_ScriptDir, LOGDIR), , "Hide")
                Log("  saved the frame to " LOGDIR "\wait_last.png")
            }
            nextNote := A_TickCount + 3000
        }
        if A_TickCount > end
            throw Error("timed out waiting for " what)
        Nap(400)
    }
}

TopDownCamera() {   ; the Greedy Cey selling camera: right-drag fully down (the tilt stops straight down), then zoom out with o
    Log("raid: camera straight down and zoomed out")
    RightDragXY(0, TOPDOWN_DRAG_PX)
    Nap(300)
    Loop TOPDOWN_ZOOM_STEPS {
        KeyDown("o")
        Nap(120)
        KeyUp("o")
        Nap(40)
    }
    Nap(400)
}

UseSkill(what, keys := "", animMs := 0) {   ; stop attacking AND walking (a spin key left held ran the character off for the ~2 s this takes), let the swing end, press the skill keys, stay still while its animation plays, check the cooldown label, attack again. Returns when it was pressed (a tick count) if it fired, else 0
    ReleaseAll()                             ; (the fight loop presses its keys again afterwards)
    Sleep(SKILL_PRE_MS)
    Loop 2 {                                 ; (a skill does not start during another attack's animation: when no cooldown shows, the swing was longer than SKILL_PRE_MS and is over by now. If it did fire, the second press does nothing)
        at := A_TickCount
        if A_Index = 1
            firstAt := at
        for k in (keys ? keys : SKILL_KEYS) {
            TapKey(k, 120)
            Sleep(150)
        }
        t := SkillCooldownText()             ; (half a second + the read)
        if InStr(t, "it fired")
            break
    }
    if InStr(t, " " SKILL_EVERY_MS // 1000 " s:") = 0
        at := firstAt                        ; (less than the whole cooldown is left: it was the first press that fired)
    Sleep(Max(0, (animMs ? animMs : SKILL_ANIM_MS) - 700))
    AttackDown()
    fired := InStr(t, "it fired") ? at : 0
    Log(what ": skill pressed " (fired ? "and fired" : "but NO cooldown showed (trying again soon)") "  " t)
    return fired
}

; ---- keeping the character in the middle. The camera follows the character, the arena's red patches stay: arena_shift.py says how far
; the arena has moved on screen since the reference picture. Calibration: how far D and W move it per second, so a drift (dx, dy)
; can be answered with the right keys for the right time (rotation of the view included: two keys, solved as a 2x2).
ArenaRun(args) {   ; python arena_shift.py ARGS -> {dx, dy, resp}, or "" if it printed nothing readable
    out := LOGDIR "\arena_out.txt"
    try FileDelete(out)
    RunWait(Format('"{1}" /c ""{2}" "{3}\arena_shift.py" {4} > "{5}" 2>&1"', A_ComSpec, PYTHON, ROOT, args, out), ROOT, "Hide")
    return ArenaParse(out)
}

ArenaParse(out) {
    try txt := FileRead(out)
    catch
        return ""
    return RegExMatch(txt, "(-?[\d.]+) (-?[\d.]+) (-?[\d.]+)", &m) ? {dx: Number(m[1]), dy: Number(m[2]), resp: Number(m[3])} : ""
}

ArenaBegin(n, calibrate) {
    global arenaU, arenaPid, arenaNext
    arenaPid := 0, arenaNext := A_TickCount + 4000
    if !ARENA || gMode != "live"
        return
    ref := LOGDIR "\arena_ref.png"
    if calibrate || !IsObject(arenaU) {
        arenaU := ""
        Nap(1500)                                 ; (the view settles after the camera move)
        AttackDown()                              ; (attacking while it measures: the first enemies are on their way)
        u := Map()
        for k, back in Map("d", "a", "w", "s") {
            r := ""
            Loop 4 {                              ; (a reading can hit the screen blacking out at a wave change: again a moment later)
                ArenaRun('--grab "' ref '"')
                KeyDown(k)
                Nap(ARENA_CAL_MS)
                KeyUp(k)
                Nap(500)
                r := ArenaRun('"' ref '" --save "' LOGDIR '\arena_cal_' k '.png"')
                KeyDown(back)
                Nap(ARENA_CAL_MS)
                KeyUp(back)
                Nap(400)
                if IsObject(r) && r.resp >= ARENA_CAL_RESP
                    break
                Log("arena: reading of " k " no good (response " (IsObject(r) ? r.resp : "none") "): again in a moment")
                Nap(800)
            }
            if !IsObject(r) || r.resp < ARENA_CAL_RESP {
                Log("arena: couldn't read how " k " moves the arena (response " (IsObject(r) ? r.resp : "none") ", shift " (IsObject(r) ? Round(r.dx) "," Round(r.dy) : "?") "): no drift correction this cycle. The two pictures: arena_ref.png and arena_cal_" k ".png in " LOGDIR)
                return
            }
            t := ARENA_CAL_MS / 1000
            u[k] := {x: r.dx / t, y: r.dy / t}
            Log("arena: holding " k " for " ARENA_CAL_MS " ms moves the arena " Round(r.dx) "," Round(r.dy) " px (response " r.resp ")")
        }
        arenaU := u
    }
    ArenaRun('--grab "' ref '"')                  ; the reference: where the arena is with the character in the middle
    Log("arena: reference picture taken (raid " n ")")
}

ArenaTick(fixQueue) {   ; called every scan of the fight: start a measurement in the background, and when one is done plan the way back
    global arenaPid, arenaNext
    if !ARENA || !IsObject(arenaU) || gMode != "live"
        return
    out := LOGDIR "\arena_out.txt"
    if arenaPid {
        if ProcessExist(arenaPid)
            return
        arenaPid := 0
        r := ArenaParse(out)
        arenaNext := A_TickCount + ARENA_EVERY_MS
        if IsObject(r) && r.resp >= ARENA_MIN_RESP {
            d := Sqrt(r.dx ** 2 + r.dy ** 2)
            if d > ARENA_TOL_PX && d < 900
                ArenaPlan(r, fixQueue)
        }
        return
    }
    if A_TickCount >= arenaNext {
        try FileDelete(out)
        Run(Format('"{1}" /c ""{2}" "{3}\arena_shift.py" "{4}" > "{5}" 2>&1"', A_ComSpec, PYTHON, ROOT, LOGDIR "\arena_ref.png", out), ROOT, "Hide", &arenaPid)
    }
}

ArenaPlan(r, fixQueue) {   ; the arena has shifted by (dx, dy): hold D/A and W/S for as long as it takes to shift it back
    uD := arenaU["d"], uW := arenaU["w"]
    det := uD.x * uW.y - uW.x * uD.y
    if Abs(det) < 1000
        return                                    ; the two keys move the arena the same way: can't solve
    rx := -r.dx, ry := -r.dy
    a := (rx * uW.y - uW.x * ry) / det            ; seconds of D (a < 0: A)
    b := (uD.x * ry - rx * uD.y) / det            ; seconds of W (b < 0: S)
    Log("arena: drifted " Round(r.dx) "," Round(r.dy) " px (response " r.resp "): walking back, D " Round(a * 1000) " ms / W " Round(b * 1000) " ms")
    for step in [[a, "d", "a"], [b, "w", "s"]] {
        ms := Min(ARENA_MAX_FIX_MS, Round(Abs(step[1]) * 1000))
        if ms >= 80
            fixQueue.Push({key: step[1] > 0 ? step[2] : step[3], ms: ms})
    }
}

CapAllowed(w) {   ; --capture-waves: a burst in this wave of this raid? (at most CAPTURE_MAX raids per run)
    global capCount
    for cw in CAPTURE_WAVES
        if cw = w && capCount < CAPTURE_MAX {
            capCount += 1
            return true
        }
    return false
}

BarsNote(t, sum) {
    global bbReads
    if REC
        try FileAppend(t "," Round(sum, 4) "," bbWave "`n", LOGDIR "\rec_bars.csv")
    bbReads.Push({t: t, sum: sum})
    if bbReads.Length > 60
        bbReads.RemoveAt(1)
}

BarRateSince(t0) {   ; how fast the bars fell (fraction per second) over the readings since t0: -1 if there aren't two readings at least 0.9 s apart
    first := "", last := ""
    for rd in bbReads
        if rd.t >= t0 {
            if !IsObject(first)
                first := rd
            last := rd
        }
    if !IsObject(first) || last.t - first.t < 900
        return -1
    return Max(0, (first.sum - last.sum) / ((last.t - first.t) / 1000))
}

SetBossWave(w) {
    global bbWave
    bbWave := w
}

BossBarsReset() {
    global bbPid, bbNext, bbSum, bbPresent, bbHitAt, bbDmgAt, bbDmgRun, bbRate, bbBest, bbLastAt, bbLogAt, bbLaunchN, bbResN, bbInst
    bbPid := 0, bbNext := 0, bbSum := -1, bbPresent := false, bbHitAt := 0, bbDmgAt := 0, bbDmgRun := 0, bbRate := 0, bbBest := 0, bbLastAt := 0, bbLogAt := 0, bbLaunchN := 0, bbResN := 0, bbInst := -1
}

BossBarsTick() {   ; boss_bars.py in the background every second: how full the boss bars are. A fall of the bars = the swings landed
    global bbPid, bbNext, bbSum, bbPresent, bbHitAt, bbDmgAt, bbDmgRun, bbSeen, bbRate, bbBest, bbLastAt, bbLogAt, bbWave, bbLaunchN, bbResN, bbInst
    if !BARS || gMode != "live"
        return
    out := LOGDIR "\bossbars_out.txt"
    if bbPid {
        if ProcessExist(bbPid)
            return
        bbPid := 0
        txt := ""
        try txt := FileRead(out)
        if RegExMatch(txt, "(-?\d+\.\d+) (-?\d+\.\d+)", &m) {
            bbSeen := true
            p1 := Number(m[1]), p2 := Number(m[2])
            present := p1 >= 0
            sum := present ? p1 + Max(p2, 0) : -1
            now := A_TickCount
            bbResN := bbLaunchN, bbInst := -1
            if present && !bbPresent {
                bbHitAt := now, bbDmgAt := 0, bbDmgRun := 0   ; a bar just came up: the benefit of the doubt (for standing still; the skills wait for real damage)
                bbRate := 0, bbBest := 0
            } else if present && bbSum >= 0 && bbLastAt > 0 && now - bbLastAt > 200 {
                inst := Max(0, (bbSum - sum) / ((now - bbLastAt) / 1000))   ; bar fall per second since the last reading
                bbRate := 0.5 * bbRate + 0.5 * inst
                bbBest := Max(bbBest * 0.99, bbRate)
                bbInst := inst
                if bbRate >= Max(FACE_MIN_RATE, FACE_RATE_SHARE * bbBest)
                    bbHitAt := now                   ; falling fast enough: the swings land (not just reflection damage)
                if inst >= HIT_RATE                  ; this reading's own fall, not the smoothed rate (one big hit would pass the smoothed one for a second reading)
                    bbDmgAt := now
                if inst >= SKILL_HIT_RATE            ; the skill wants clearly more than a stray hit: 4 %/s (standing still and hitting the boss gives 7-10 %/s; the 22:53 raid cast at 3 %/s of noise)
                    bbDmgRun += 1
                else
                    bbDmgRun := 0
                if now - bbLogAt > 6000 {
                    bbLogAt := now
                    Log("  boss bar " Round(sum * 100) "%, falling " Round(bbRate * 100, 2) " %/s  (about " Round(bbRate * (BOSS_HP.Has(bbWave) ? BOSS_HP[bbWave] : 0) / 1000, 1) "k damage/s)")
                }
            }
            bbLastAt := now
            if present
                BarsNote(now, sum)
            else
                bbReads := []
            bbPresent := present, bbSum := sum
        }
        bbNext := A_TickCount + BAR_EVERY_MS
        return
    }
    if A_TickCount >= bbNext {
        try FileDelete(out)
        bbLaunchN += 1
        Run(Format('"{1}" /c ""{2}" -W ignore "{3}\boss_bars.py" > "{4}" 2>&1"', A_ComSpec, PYTHON, ROOT, out), ROOT, "Hide", &bbPid)
    }
}

DeathCheck(n, wave) {   ; true when it clicked a resurrection button (the caller lets go of its spin key)
    static next := 0, shots := 0, deathShots := 0, lastFrac := 1, lastAt := 0, tries := 0, lastRaid := 0
    if !DEATH_WATCH || gMode != "live" || wave < BOSS_WAVE_FROM || A_TickCount < next
        return false
    if lastRaid != n || A_TickCount - next > 60000   ; (a minute without a boss wave = another raid, also when it has the same number)
        lastRaid := n, tries := 0, lastFrac := 1
    next := A_TickCount + 2500
    s := Scan.Screen([0.28, 0.70, 0.72, 0.97])
    cur := "", mx := 0, frac := ""
    if RegExMatch(s.text, "(\d[\d,]*)\s*/\s*(\d[\d,]{3,})", &m) {
        cur := Number(StrReplace(m[1], ",", "")), mx := Number(StrReplace(m[2], ",", ""))
        if mx > 0
            frac := cur / mx
    }
    hit := ""
    for w in REVIVE_WORDS
        if (hit := s.Find(w, [0, 0, 1, 1]))
            break
    reviveBtn := s.Find("Revive", [0, 0, 1, 1])   ; the REVIVE button exists only on the death popup (the stone's name also sits in the hotbar, this word does not)
    dead := (frac != "" && cur <= 0) || reviveBtn || (frac = "" && hit && lastFrac < 0.4 && A_TickCount - lastAt < 8000)   ; (2026-12-15 20:54: the HP read "367" instead of 0 while the popup stood on screen for 8 s: the raid was lost without a click)   ; (the item's name may sit in the hotbar: a stone is only used at 0 HP)
    if frac != ""
        lastFrac := frac, lastAt := A_TickCount
    if (frac != "" && frac < 0.3) || dead {
        if dead ? deathShots < 8 : shots < 12 {   ; (separate counts: a run of low-HP misreads used up all 12 before the first real death, which then left no picture)
            dead ? deathShots += 1 : shots += 1
            try Run(Format('"python" "{1}\capture_shot.py" "{2}\{3}_{4}.png"', ROOT, LOGDIR, dead ? "death" : "lowhp", FormatTime(, "yyyyMMdd_HHmmss")), ROOT, "Hide")
        }
        Log("raid " n ", wave " wave ": hp " (frac = "" ? "?" : cur "/" mx) (dead ? " DEAD" : " low") "; low-middle text: " SubStr(StrReplace(s.text, "`n", " | "), 1, 160))
    }
    if dead && hit && tries < 3 {
        tries += 1
        Log("raid " n ": dead: clicking the resurrection button (try " tries ")")
        ReleaseAll()
        Act("click", hit, "resurrection stone", s)
        Nap(2500)
        EquipWeapon()                                ; (it takes the sword out of the hand: 1, then 2)
        if TOPDOWN {                                 ; the revive puts the camera back to the side view (user, 2026-12-19): tilt it straight down again, or the arena readings are garbage for the rest of the raid
            TopDownCamera()
            if ARENA && IsObject(arenaU) {
                r := ArenaRun('"' LOGDIR '\arena_ref.png"')   ; (the old reference still fits when only the tilt changed; if not, take a new one here)
                if !IsObject(r) || r.resp < ARENA_MIN_RESP {
                    Log("arena: the old reference doesn't fit after the revive: taking a new one")
                    ArenaRun('--grab "' LOGDIR '\arena_ref.png"')
                }
            }
        }
        return true
    }
    return false
}

SkillCooldownText() {   ; what the bottom-right skill labels say half a second after a press: "Unstoppable Force (17s)" = it fired
    Sleep(500)
    Loop 2 {   ; (a second look costs a third of a second, a needless second press two seconds without attacking)
        t := Scan.Screen([0.62, 0.90, 1.0, 1.0], GameRect().w < 1700 ? 3 : 1).text   ; (the small label is not read at 1280x720 / 1600x1000 unless enlarged: 4 of 6 presses logged "no cooldown" there against 2 of 35 at 1080 and 2880)
        if cd := CooldownShown(t)
            return "(on screen: a skill cooldown of " cd " s: it fired)"
        Sleep(200)
    }
    return "(NO cooldown showing: it may not have fired. Bottom right: " SubStr(StrReplace(t, "`n", " | "), 1, 90) ")"
}

SellOnly() {   ; --sell: just one sale through the inventory, to test it on its own (needs --live)
    Log("---- sell test: mode " gMode)
    Gate()
    SellStash()
    Log("sell test done")
}

SellStash() {   ; sell everything through the inventory (sell-anywhere gamepass), as the Eclipse Temple macro does: the Python macro's own routine
    Log("selling through the inventory (python forge_topdown.py --test-sell --stash-only)")
    ReleaseAll()
    if gMode != "live"
        NotLive("sell through the inventory")
    out := LOGDIR "\raid_sell.log"
    EnvSet("PYTHONIOENCODING", "utf-8")
    cmd := Format('"{1}" /c ""{2}" -u forge_topdown.py --test-sell --stash-only > "{3}" 2>&1"', A_ComSpec, PYTHON, out)
    Loop 3 {                                         ; Roblox moved out of the front aborts the sale (no result line): wait for it (Gate), then sell again
        Gate()
        CloseEvents()                                ; (it covers the inventory)
        try FileDelete(out)
        Run(cmd, ROOT, "Hide", &pid)
        end := A_TickCount + 150000
        while ProcessExist(pid) {
            if A_TickCount > end {
                KillTree(pid)
                throw Error("the sale took over 150 s")
            }
            before := A_TickCount
            try Nap(250)
            catch as e {                             ; quit: end the sale too
                KillTree(pid)
                throw e
            }
            end += Max(0, A_TickCount - before - 400)   ; (a pause in Gate doesn't count against the 150 s)
        }
        code := ""
        try code := RegExMatch(FileRead(out), "\[sell\] result: (\w+)", &m) ? m[1] : ""
        Log("the sale says: " (code != "" ? code : "nothing") "  (details: " out ")" (A_Index > 1 ? " [try " A_Index "]" : ""))
        if code = "sold" {
            Nap(800)
            return
        }
        Nap(2000)
    }
    throw Error("selling didn't work after 3 tries - not going on with a full stash")
}

KillTree(pid) {   ; a program started through cmd.exe: closing only cmd left its python clicking on in the game
    try RunWait("taskkill /T /F /PID " pid, , "Hide")
    Click("up")                                      ; (it may have been in the middle of a click)
}

Fight(n, fresh := true, camera := false) {   ; fresh: the raid has just started (the weapon is away), not picked up half way through
    global gNoStart
    gNoStart := 0
    Log("raid " n ": fighting")
    if gMode != "live"
        NotLive("press 2 (weapon), hold the attack, spin with W A S D, press the skills, until RAID VICTORY or RAID FAILED shows")
    if fresh
        EquipWeapon()                        ; (the key toggles: only pressed on a fresh spawn)
    if TOPDOWN && camera
        TopDownCamera()
    start := A_TickCount
    result := ""
    nextScan := start + SCAN_EVERY_MS, nextEvents := start
    nextSkill := start + SKILL_EVERY_MS
    castWave := 0                                       ; the wave of the last skill cast (waves 8 and 9 get one cast each)
    keys := ["w", "a", "s", "d"]
    ki := 0, cur := "", keyUntil := 0, bossUp := false, wave := 0, lastW := 0, capQueue := []
    fixQueue := [], fixKey := "", fixUntil := 0
    faceKeys := ["w", "d", "s", "a"], waveAt := Map()
    holdVar := HOLD_MODE = "hold" || (HOLD_MODE = "ab" && Mod(cycleTotal, 2) = 1), wasHold := false
    testRaid := FACING_TEST && Mod(n, 4) = 3          ; the facing experiment runs on every 4th raid (the 3rd of a cycle)
    fmode := "spin", fAt := 0, fBase := -1, fDirI := 0, fRates := [], fBest := 0, holdAt := 0, fRescans := 0, fWave := -1
    swWas := false, swMode := "sweep", swSide := 0, swHeld := 0, swSideAt := Map(), swLaunchSeen := 0, swResSeen := 0, swLockRate := 0, swMiss := 0, swGrace := 0
    aimState := TURN_AIM ? TurnState() : "", turn := false
    NextGather()
    lastSign := start                                 ; when the screen last showed anything of a raid
    BossBarsReset()
    ArenaBegin(n, camera)                    ; (the first raid of a cycle measures how the keys move the arena; every raid takes its reference picture)
    Loop {
        t0 := A_TickCount
        Nap(turn && bbPresent ? 5 : 30)      ; (pausing lets go of everything: it is all pressed again below)
        now := A_TickCount
        if now - t0 > 30000 {                ; back from a long pause: that time doesn't count, and the raid may have ended without us
            start += now - t0
            if wave > 0
                waveAt[wave] += now - t0
            lastSign := now - NO_RAID_MS + 15000
            Log("raid " n ": paused for " (now - t0) // 1000 " s: looking whether the raid is still on")
        }
        while capQueue.Length && now >= capQueue[1].t {   ; --capture-waves: a burst is due (started in the background: the fight goes on)
            tag := capQueue.RemoveAt(1).tag
            Run(Format('"python" "{1}\capture_shot.py" "{1}\research\raids\burst_{2}_{3}" 10 500', ROOT, tag, A_Now), ROOT, "Hide")
            Log("  screenshot burst " tag)
        }
        Cost("nap", t0), t1 := A_TickCount
        turn := IsObject(aimState) && TurnAim(aimState, n, wave)
        if turn && cur != ""                 ; (the old way was spinning: its key stayed down)
            KeyUp(cur), cur := "", keyUntil := 0
        Cost("aim", t1), t1 := A_TickCount
        if !turn
            BossBarsTick()
        faceNow := false
        if !turn && (FACING || testRaid) && bbSeen && bbPresent {   ; boss waves: measure spinning, then try the four sides, keep the best only if it beats spinning
            if wave != fWave && fmode != "spin"
                fmode := "spin"                              ; a new wave: start over
            if fmode = "spin" && wave != fWave {
                fWave := wave, fmode := "base", fAt := now, fRescans := 0
            }
            if fmode = "base" && now - fAt > 7000 {
                fBase := BarRateSince(fAt + 2000)
                if fBase >= FACE_MIN_RATE {
                    Log("raid " n ": facing test, wave " wave ": spinning kills at " Round(fBase * 100, 2) " %/s; trying the four sides")
                    fmode := "scan", fDirI := 0, fRates := [], fAt := 0
                } else if now - fAt > 13000 {
                    fmode := "locked"                        ; the boss isn't engaged yet: leave it
                }
            }
            if fmode = "scan" && (fAt = 0 || now - fAt > FACE_DWELL_MS) {
                if fAt != 0
                    fRates.Push(BarRateSince(fAt + 700))
                if fDirI >= 4 {
                    best := -1, bi := 1
                    for ri, rv in fRates
                        if rv > best
                            best := rv, bi := ri
                    Log("raid " n ": facing test: W " Round(fRates[1] * 100, 2) ", D " Round(fRates[2] * 100, 2) ", S " Round(fRates[3] * 100, 2) ", A " Round(fRates[4] * 100, 2) " %/s")
                    if best >= FACE_GAIN * fBase {
                        fmode := "hold", fBest := best, holdAt := now
                        fixQueue.Push({key: faceKeys[bi], ms: FACE_TAP_MS})
                        Log("raid " n ": facing test: holding " StrUpper(faceKeys[bi]) " (" Round(best / fBase, 2) "x spinning)")
                    } else {
                        fmode := "locked"
                        Log("raid " n ": facing test: no side beats spinning: spinning for the rest of the wave")
                    }
                } else {
                    fDirI += 1
                    fixQueue.Push({key: faceKeys[fDirI], ms: FACE_TAP_MS})
                    fAt := now
                }
            } else if fmode = "hold" && now - holdAt > 4000 {
                rr := BarRateSince(now - 3500)
                if rr >= 0 && rr < 0.5 * fBest {
                    if fRescans < 2 {
                        fRescans += 1, fmode := "scan", fDirI := 0, fRates := [], fAt := 0
                        Log("raid " n ": facing test: the damage fell: trying the sides again")
                    } else
                        fmode := "locked"
                }
            }
            faceNow := (fmode = "scan" || fmode = "hold")
        } else if fmode != "spin" && !bbPresent {
            fmode := "spin"                                  ; the bars are gone: the next boss wave starts fresh
        }
        if fixKey != "" {                    ; a drift correction (or a turn) is being walked
            if now >= fixUntil
                KeyUp(fixKey), fixKey := ""
            else if !gHeldKeys.Has(fixKey)
                KeyDown(fixKey)
        }
        if fixKey = "" && fixQueue.Length {
            if cur != ""
                KeyUp(cur), cur := ""
            keyUntil := 0
            st := fixQueue.RemoveAt(1)
            fixKey := st.key, fixUntil := now + st.ms
            KeyDown(fixKey)
        }
        sweepOn := !turn && holdVar && wave >= BOSS_WAVE_FROM && wave <= HOLD_MAX_WAVE && bbSeen && bbPresent   ; boss waves in hold mode: face ONE side per bar reading and stand still on the side that took the damage (a spin stops wherever it is when the reading arrives, ~1.3 s after the hit: that was the wrong direction)
        if sweepOn {
            if !swWas {
                swWas := true, swMode := "sweep", swSide := 0, swHeld := SWEEP_LAUNCHES, swSideAt := Map(), swLaunchSeen := bbLaunchN, swResSeen := bbResN, swMiss := 0, swGrace := 0
                Log("raid " n ", wave " wave ": looking for the boss: facing one side per bar reading (W D S A)")
            }
            if bbLaunchN != swLaunchSeen {           ; a reading just started: the window of its next result begins here
                swLaunchSeen := bbLaunchN
                if swMode = "sweep" {
                    if swHeld >= SWEEP_LAUNCHES {
                        swSide := Mod(swSide, 4) + 1, swHeld := 0
                        fixQueue.Push({key: faceKeys[swSide], ms: FACE_TAP_MS})
                    }
                    swHeld += 1
                }
                swSideAt[bbLaunchN] := swSide
            }
            if bbResN != swResSeen {                 ; a new result: it covers the window between the previous launch and its own
                swResSeen := bbResN
                hs := swSideAt.Has(bbResN - 1) ? swSideAt[bbResN - 1] : 0
                if bbInst >= 0 {
                    if swMode = "sweep" {
                        if bbInst >= HIT_RATE && hs > 0 {
                            swMode := "locked", swLockRate := bbInst, swMiss := 0, swGrace := 1
                            if hs != swSide
                                fixQueue.Push({key: faceKeys[hs], ms: FACE_TAP_MS})
                            swSide := hs
                            Log("raid " n ", wave " wave ": damage while facing " StrUpper(faceKeys[hs]) " (" Round(bbInst * 100, 1) " %/s): standing still facing it")
                        }
                    } else if bbInst >= Max(HIT_RATE / 2, 0.4 * swLockRate) {
                        swLockRate := 0.7 * swLockRate + 0.3 * bbInst, swMiss := 0, swGrace := 0
                    } else if swGrace > 0 {
                        swGrace -= 1                 ; (the window after a turn is only half on the new side)
                    } else {
                        swMiss += 1
                        if swMiss = 1 {
                            swSide := Mod(swSide, 4) + 1, swGrace := 1
                            fixQueue.Push({key: faceKeys[swSide], ms: FACE_TAP_MS})
                            Log("raid " n ", wave " wave ": damage stopped: trying the next side, " StrUpper(faceKeys[swSide]))
                        } else {
                            swMode := "sweep", swHeld := SWEEP_LAUNCHES
                            Log("raid " n ", wave " wave ": no damage on two sides: looking again, one side per reading")
                        }
                    }
                }
            }
        } else
            swWas := false
        holdStill := sweepOn && swMode = "locked"
        if (holdStill || sweepOn) && cur != ""
            KeyUp(cur), cur := "", keyUntil := 0
        if fixKey = "" && !fixQueue.Length && !faceNow && !sweepOn && !turn {   ; otherwise: spin on the spot (not on a boss wave: there the character stands facing the boss)
            if now >= keyUntil {
                if cur != ""
                    KeyUp(cur)
                ki := Mod(ki, 4) + 1, cur := keys[ki]
                KeyDown(cur)
                keyUntil := now + KEY_MS[cur]
            } else if !gHeldKeys.Has(cur)
                KeyDown(cur)
        }
        if !turn
            Sprint(false)
        if turn && aimState.wait {           ; (--gather: until the crowd is there, with the block up: the user, 2027-01-02)
            AttackUp()
            if !gHeldKeys.Has("f")
                KeyDown("f")
        } else {
            KeyUp("f")
            if !gHeldKeys.Has("LShift")
                AttackDown()
        }
        canSkill := !turn && wave >= SKILL_FROM_WAVE && (wave >= SKILL_SPAM_WAVE || (castWave != wave && (!bbSeen || (bbSum > SKILL_MIN_BOSS_HP && bbDmgRun >= SKILL_MIN_HITS)))) && (bbSeen ? (bbPresent && now - bbDmgAt < FACE_PATIENCE_MS) : (bossUp || wave >= BOSS_WAVE_FROM))   ; the x dash only while the bars are falling (the boss is in front and close); without a bar reading: from wave 8
        if canSkill && now >= nextSkill - SKILL_LEAD_MS {   ; (the cooldown runs from the last press)
            castAt := A_TickCount
            fired := UseSkill("raid " n ", wave " wave, wave = 8 ? ["z"] : "")
            nextSkill := fired ? fired + SKILL_EVERY_MS : castAt + SKILL_RETRY_MS
            if fired
                castWave := wave
        }
        if now >= nextEvents {                       ; the Events window hides RAID VICTORY: the fight never ended and the watchdog restarted it (2026-12-21, 12:07-19:27, every raid)
            ev := Scan.Screen([0.18, 0.20, 0.40, 0.52])
            if HitEventsMenu(ev) || HitMailbox(ev)
                CloseEvents()
            nextEvents := A_TickCount + 5000
        }
        Cost("keys", t1), t1 := A_TickCount
        if now >= nextScan {
            s := Scan.Look([0.10, 0.0, 0.90, 0.30])   ; the top strip is enough (and faster): result panels, the boss bar
            nextScan := A_TickCount + SCAN_EVERY_MS
            bossUp := HitBossHp(s) ? true : false
            if DeathCheck(n, wave)
                cur := "", keyUntil := 0
            ArenaTick(fixQueue)
            w := WaveNumber(s)                   ; (a frame that misses the banner reads 0; the wave only ever goes up)
            if w > wave && (wave = 0 || w <= wave + 2 || w = lastW) {   ; a bigger jump only when read twice in a row (reads get missed for a while)
                wave := w
                SetBossWave(w)
                waveAt[w] := A_TickCount
                Log("raid " n ": wave " wave)
                if REC && n = 1 && w >= 8 && gMode = "live" {
                    rdir := ROOT "\research\raids\rec_" A_Now "_w" w
                    DirCreate(rdir)
                    try FileCopy(LOGDIR "\arena_ref.png", rdir "\arena_ref.png", 1)
                    Run(Format('"python" "{1}\capture_shot.py" "{2}" 100 1000', ROOT, rdir), ROOT, "Hide")
                    Log("rec: wave " w ": 100 frames, one a second, in " rdir "; started at tick " A_TickCount)
                }
                if n = 1 && CapAllowed(w) {
                    capQueue.Push({t: A_TickCount + 1500, tag: "w" w "a"}, {t: A_TickCount + 8000, tag: "w" w "b"}, {t: A_TickCount + 16000, tag: "w" w "c"})
                }
            }
            if w > 0
                lastW := w
            if HitVictory(s) {
                result := "won"
                break
            }
            if HitFailed(s) {
                result := "failed"
                break
            }
            if w > 0 || bossUp || bbPresent || HitEnemiesLeft(s)
                lastSign := A_TickCount
            else if A_TickCount - lastSign > NO_RAID_MS {   ; (F6 in the middle of a raid: it ends meanwhile, and the macro fought the air on the island until the 10 minutes were up)
                if HudUp()                                  ; (the "Leaderboard" tab: the island has it, a raid does not)
                    throw Error("raid " n " is over: back on the island without a result")
                lastSign := A_TickCount - NO_RAID_MS + 15000   ; not the island either (a panel over the screen, a loading screen): look again in 15 s
            }
            if wave > 0 && wave < BOSS_WAVE_FROM && A_TickCount - waveAt[wave] > WAVE_STUCK_MS {
                Log("raid " n ": wave " wave " does not end: leaving the raid and joining the game again")
                try RunWait(Format('"python" "{1}\capture_shot.py" "{2}\stuck_{3}.png"', ROOT, LOGDIR, FormatTime(, "yyyyMMdd_HHmmss")), ROOT, "Hide")   ; (what is left standing there?)
                RejoinGame()
                throw Error("rejoined: raid " n " was stuck in wave " wave)   ; RunForever starts a cycle again
            }
            if A_TickCount - start > RAID_TIMEOUT_MS
                throw Error("raid " n " took over " RAID_TIMEOUT_MS // 60000 " min with no win screen")
        }
        Cost("scan", t1)
    }
    ReleaseAll()
    Log("raid " n ": " result " after " (A_TickCount - start) // 1000 " s")
    times := ""
    for bw in [8, 9, 10]
        if waveAt.Has(bw)
            times .= "  wave " bw ": " ((waveAt.Has(bw + 1) ? waveAt[bw + 1] : A_TickCount) - waveAt[bw]) // 1000 " s;"
    variant := turn ? (HUNT ? (GATHER ? "gather" (gGatherTest ? GATHER_MS : "") : "hunt") : "turn") : FACING ? "facing" : (testRaid ? "facing-test" : (holdVar ? "hold" : "spin"))
    Log("raid " n " summary: " result ", " (A_TickCount - start) // 1000 " s, " variant " on the boss waves;" times)
    wt := ""
    for bw in [8, 9, 10]
        wt .= "," (waveAt.Has(bw) ? ((waveAt.Has(bw + 1) ? waveAt[bw + 1] : A_TickCount) - waveAt[bw]) // 1000 : "")
    try FileAppend(FormatTime(, "yyyy-MM-dd HH:mm:ss") "," cycleTotal "," n "," variant "," result "," (A_TickCount - start) // 1000 wt "`n", LOGDIR "\raid_stats.csv", "UTF-8")   ; time,cycle,raid,variant,result,secs,wave8,wave9,wave10
    CountRaid(result)
    return result
}

Collect(n, res) {   ; returns "ok", or "noTickets" when the panel shows No Ticket instead of Retry
    Log("raid " n ": collecting the result panel (" res ")")
    if res = "failed" {   ; died: the panel already shows every reward (nothing to reveal) and Retry is there at once
        r := WaitStable(HitNext, 15000, "Retry on the failed panel")
        Log("raid " n ": FAILED (lost; the ticket is spent)")
        try FileAppend(FormatTime(, "yyyy-MM-dd HH:mm:ss") "  raid " n ": FAILED " StrReplace(StrReplace(r.s.text, "`r", ""), "`n", " | ") "`n", WINSFILE, "UTF-8")
        return HitNoTicket(r.s) ? "noTickets" : "ok"
    }
    ; the win panel animates in: act only once Reveal All stands still. Retry only exists once everything is revealed.
    if HitNext(Scan.Screen())                ; (already revealed: picked up on the finished panel)
        r := WaitStable(HitNext, 8000, "Retry or No Ticket")
    else
        r := WaitStable((s) => HitRevealAll(s) ? HitRevealAll(s) : HitNext(s), 25000, "Reveal All or Retry")   ; (after a death in the raid the panel reveals itself and there is no Reveal All to wait for: 2026-12-15 20:11, 50 s lost)
    Loop HitNext(r.s) ? 0 : 2 {
        Act("click", r.hit, "Reveal All", r.s)
        Nap(1500)
        try {
            r := WaitStable(HitNext, 12000, "Retry or No Ticket")
            break
        } catch as e {
            if e.Message = "quit" || A_Index = 2
                throw e
            Log("no Retry yet: pressing Reveal All again")
            r := WaitStable(HitRevealAll, 8000, "Reveal All")
        }
    }
    Log("raid " n ": drops revealed")
    LootShot()
    pages := ReadDrops(r.s.text)
    try FileAppend(FormatTime(, "yyyy-MM-dd HH:mm:ss") "  raid " n ": " pages "`n", WINSFILE, "UTF-8")
    Report("raid")
    return HitNoTicket(r.s) ? "noTickets" : "ok"
}

LootShot() {   ; a picture of the revealed panel for the app's loot page (loot.py reads the amounts from it, the OCR text has none, and deletes it)
    if gMode != "live"
        return
    kept := 0
    Loop Files LOGDIR "\loot\raid_*.jpg"
        kept++
    if kept < 100   ; (nobody opens the app: stop collecting)
        try RunWait(Format('"python" "{1}\capture_shot.py" "{2}\loot\raid_{3}.jpg"', ROOT, LOGDIR, FormatTime(, "yyyyMMdd_HHmmss")), ROOT, "Hide")
}

ReadDrops(firstText) {   ; a long list of drops is cut off at the bottom of the panel: scroll the rewards and read each page, then scroll back up. Returns all the pages as one line
    flat := (t) => StrReplace(StrReplace(t, "`r", ""), "`n", " | ")
    out := "page 1: " flat(firstText)
    if gMode != "live"
        return out
    if !RegExMatch(firstText, "(\d+)\s*/\s*(\d+)\s*REVEALED", &cnt) || Integer(cnt[2]) <= REWARDS_VISIBLE
        return out                                       ; everything fits (the wheel would only zoom the camera)
    Log("  " cnt[2] " rewards: more than the panel shows, scrolling")
    g := GameRect()
    MouseMove(g.x + g.w // 2, g.y + Round(g.h * 0.62), 0)   ; over the reward cards
    Sleep(300)
    RealClick(g.x + g.w // 2, g.y + Round(g.h * 0.62))      ; (a click first: the wheel did nothing until the list was clicked, per the user, 2026-12-21)
    Sleep(300)
    prev := firstText, scrolls := 0
    Loop 6 {
        Send("{WheelDown 3}")
        scrolls += 1
        Nap(500)
        t := Scan.Screen([0.12, 0.10, 0.88, 0.88]).text
        if SameWords(t, prev)
            break                                        ; nothing new came into view: that was the end
        out .= "  ||  page " (A_Index + 1) ": " flat(t)
        prev := t
        if A_Index = 1 && Integer(cnt[2]) <= REWARDS_VISIBLE + 9   ; one row more than fits: this was the end (a second look took 1 s)
            break
    }
    Loop scrolls {                                       ; back to the top (the panel stays as it was)
        Send("{WheelUp 3}")
        Sleep(150)
    }
    if InStr(out, "||  page ")
        Log("  the rewards list scrolled: " StrSplit(out, "||  page ").Length - 1 " more page(s) read")
    return out
}

SameWords(a, b) {   ; two OCR reads of the same screen: nearly the same words
    wa := Map(), shared := 0, total := 0
    for w in StrSplit(Trim(a), [" ", "`n", "`r"])
        if w != ""
            wa[w] := true
    for w in StrSplit(Trim(b), [" ", "`n", "`r"]) {
        if w = ""
            continue
        total += 1
        if wa.Has(w)
            shared += 1
    }
    return total = 0 || shared / total >= 0.9
}

PressRetry(n) {   ; "ok" once the next raid has started, "noTickets" if the game says there are no tickets left
    Loop 2 {
        s := Scan.Screen()
        hit := HitRetry(s)
        if !hit
            throw Error("Retry button gone")
        Act("click", hit, "Retry", s)
        r := WaitRaidStart("the next raid to start")
        if r = "started"
            return "ok"
        if r = "noTickets"
            return "noTickets"
        if A_Index = 2
            throw Error("the stash is still full after selling")
        SellStash()                          ; (the inventory over the result panel: not tried live yet. If it fails, SellStash stops the run)
    }
}

; ------------------------------------------------------------------------------------------------ checking
CheckNow() {
    Log("---- check: bringing Roblox to the front, reading in 3 s (no input is sent)")
    if !WinExist(ROBLOX)
        throw Error("Roblox isn't running")
    WinActivate(ROBLOX)
    Loop 3 {
        SoundBeep(600, 100)
        Sleep(900)
    }
    if !WinActive(ROBLOX)
        Log("  (Roblox is NOT in front: what follows is whatever is on top of it)")
    t0 := A_TickCount
    s := Scan.Screen()
    Log("read the whole game area in " (A_TickCount - t0) " ms")
    try RunWait(Format('"python" "{1}\..\capture_shot.py" "{2}\check_last.png"', A_ScriptDir, LOGDIR), , "Hide")   ; the picture it read (Roblox is in front)
    Log("  saved the frame to " LOGDIR "\check_last.png")
    for d in DETECTORS {
        hit := d[2](s)
        Log("  " d[1] ": " (hit ? "yes at " hit.cx "," hit.cy : "no"))
    }
    e := FindE()   ; (image search, not OCR: the E key glyph)
    Log("  E prompt (image search, middle of the screen): " (e ? "yes at " e.x "," e.y : "no"))
    Log("  text: " SubStr(StrReplace(s.text, "`n", " | "), 1, 500))
}

; ------------------------------------------------------------------------------------------------ helpers
Toggle() {
    global paused
    paused := !paused
    if paused {
        ReleaseAll()
        SoundBeep(500, 150)
    } else
        SoundBeep(900, 150)
}

Quit() {
    global quitting
    quitting := true
    ReleaseAll()
}

Gate() {   ; called all the time: quit, pause, and "Roblox isn't in front" all let go of everything and wait
    global quitting
    if quitting
        throw Error("quit")
    if !paused && WinActive(ROBLOX) {
        CheckDisconnect()
        return
    }
    ReleaseAll()
    if TURN_AIM
        ShiftLock(false)                 ; (you want the mouse back; the fight loop turns it on again)
    Log(paused ? "paused (F6 to go on)" : "Roblox isn't in front: waiting")
    waitStart := A_TickCount, told := false, goneAt := 0
    while !quitting && (paused || !WinActive(ROBLOX)) {
        Sleep(100)
        if paused || gMode != "live" || WinExist(ROBLOX)
            goneAt := 0
        else if !goneAt
            goneAt := A_TickCount
        else if A_TickCount - goneAt > CLOSED_MS {   ; Roblox crashed or was closed (it waited forever before)
            Alert("Raid macro: Roblox is closed", "opening the game again (F8 stops the macro)", "high")
            RejoinGame()
            throw Error("rejoined: Roblox was closed")   ; RunForever starts a cycle again from wherever the game is
        }
        if !paused && !told && A_TickCount - waitStart > 120000 {
            told := true
            Alert("Raid macro: waiting", "Roblox hasn't been in front for 2 minutes: the macro is paused until it is", "high")
        }
    }
    if quitting
        throw Error("quit")
    Log("running")
}

Nap(ms) {
    end := A_TickCount + ms
    while A_TickCount < end {
        Gate()
        Sleep(Max(1, Min(50, end - A_TickCount)))
    }
}

UserBusy() => A_TimeIdlePhysical < PULL_IDLE_MS

WaitUserIdle(orFront := false) {   ; hands off while somebody uses the PC; orFront: Roblox in front is enough too
    note := 0
    while UserBusy() && !(orFront && WinActive(ROBLOX)) {
        if A_TickCount >= note {                      ; (a quiet log would make the watchdog restart us)
            Log("somebody is using the PC: Roblox stays where it is until " PULL_IDLE_MS // 60000 " min without mouse or keyboard")
            note := A_TickCount + 60000
        }
        RejoinNap(1000, false)
    }
}

RejoinNap(ms, pull := true) {   ; Nap for a rejoin: a closed Roblox or one behind another window does not stop it (Gate would wait forever: the rejoin itself closes and reopens Roblox); it pulls the window forward, unless you are using the PC. F6 / F8 still work
    static lastTry := 0
    end := A_TickCount + ms
    while A_TickCount < end {
        if quitting
            throw Error("quit")
        if paused {
            ReleaseAll()
            Log("paused (F6 to go on)")   ; (the watchdog goes by this line)
            while paused && !quitting
                Sleep(100)
            Log("running")
            continue
        }
        if pull && !UserBusy() && A_TickCount - lastTry > 1000 && WinExist(ROBLOX) && !WinActive(ROBLOX) {
            lastTry := A_TickCount
            try WinActivate(ROBLOX)
        }
        Sleep(Max(1, Min(50, end - A_TickCount)))
    }
}

WaitFor(fn, timeoutMs, what) {
    end := A_TickCount + timeoutMs
    Loop {
        Gate()
        s := Scan.Look()
        hit := fn(s)
        if hit
            return {s: s, hit: hit}
        if A_TickCount > end
            throw Error("timed out waiting for " what)
        t := A_TickCount
        Nap(250)
        end += Max(0, A_TickCount - t - 250 - 100)   ; (a pause doesn't use up the time)
    }
}

WaitStable(fn, timeoutMs, what) {   ; the same spot twice in a row (an animation has finished)
    end := A_TickCount + timeoutMs
    prev := ""
    Loop {
        Gate()
        s := Scan.Look()
        hit := fn(s)
        if hit && prev != "" && Abs(hit.cx - prev.cx) <= 6 && Abs(hit.cy - prev.cy) <= 6
            return {s: s, hit: hit}
        prev := hit ? hit : ""
        if A_TickCount > end
            throw Error("timed out waiting for " what)
        t := A_TickCount
        Nap(200)
        end += Max(0, A_TickCount - t - 200 - 100)   ; (a pause doesn't use up the time)
    }
}

Act(kind, target, what, s := "") {   ; one input: logged, and only really sent in --live
    if kind = "key" {
        Log("press " target " (" what ")")
        if gMode != "live"
            NotLive("press " target)
        TapKey(target)
        Nap(CLICK_GAP_MS)
        return
    }
    p := s.Pt(target)
    Log("click " what " at " p.x "," p.y)
    if gMode != "live" {
        if gMode = "move" {
            MouseMove(p.x, p.y, 0)
            Sleep(1500)                                      ; (a hover tooltip shows if it is on a button)
            try RunWait(Format('"python" "{1}\..\capture_shot.py" "{2}\move_last.png"', A_ScriptDir, LOGDIR), , "Hide")   ; the mouse itself isn't in the picture, tooltips are
            Log("  saved the frame to " LOGDIR "\move_last.png")
        }
        NotLive("click " what)
    }
    RealClick(p.x, p.y)
    Nap(CLICK_GAP_MS)
}

NotLive(what) {   ; dry run / move test: the first thing it would do is the end of the run
    Log("[" gMode "] would " what " - stopping here (--live does it for real)")
    throw Error("quit")
}

Log(msg) {   ; never throws: another program reading raids.log at that instant made FileAppend fail with error 32, and the error dialog froze the whole macro
    line := FormatTime(, "yyyy-MM-dd HH:mm:ss") "  " StrReplace(StrReplace(msg, "`r"), "`n", " | ") "`n"   ; (one line: a second one without a time confuses the watchdog)
    Loop 8 {
        try {
            DirCreate(LOGDIR)
            FileAppend(line, LOGFILE, "UTF-8")
            return
        } catch
            Sleep(40 * A_Index)
    }
}
