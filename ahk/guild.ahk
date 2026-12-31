#Requires AutoHotkey v2.0
; The guild boss (Fallen Guardian), between raids. Included by raids.ahk, which has the helpers (Act, Nap, WaitFor, Log, RejoinGame...).
; Off unless %LOCALAPPDATA%\ForgeMacro\guild_times.txt has the times of the boss, e.g. 2:00,8:00,14:00,20:00,boss 1,after 2,utc 540
; (the app writes it: Settings, Guild boss. boss and after = the loadouts for the boss and for after it, 0 = don't change; utc = GuildNow)
; Before a raid or the raid boss that would not end in time: loadout 1 (low damage) -> F4 -> Go to Guild Island -> wait. A guild member summons
; the boss and the game teleports everybody to it -> right, attacking after 2 s, a square on the boss's circle, until the buff popup shows we hit it (the user, 2026-12-27) -> back 4 s -> stand
; still until the boss bar is gone -> rejoin the game (that is the way back) -> loadout 2 -> the raids go on.
; raids.ahk --live --guild-only does nothing else, until it is stopped (GuildOnly).
; raids.ahk --live --guild-now does it once by itself; with no boss within GUILD_NOW_MIN minutes it only goes there and comes back.

GUILD_LOADOUT := 1             ; the user, 2026-12-27: 1 = mining, low damage (no big weapons at the guild boss), 2 = raids. guild_times.txt can say otherwise
RAID_LOADOUT := 2
GUILD_RAID_MIN := 11           ; no new raid when the boss is this near: a raid takes ~4 min, the loadout and the trip ~1.5, and be there 5 min early (the user, 2026-12-27)
GUILD_CYCLE_MIN := 20          ; ... and no new raid boss: its lobby opens every 10 min. shortcut: this can wait up to 19 min on the island, stop the lobby wait instead if that costs too much
GUILD_WAIT_MIN := 10           ; no boss bar this long after the time: go back
GUILD_NOW_MIN := 20
GUILD_SWING_MS := 2000         ; right without attacking first
GUILD_RUN_MS := 4500           ; right to the rune circle, where the boss stands: the three hits so far came 4.5 to 5.5 s after the start
GUILD_LEG_MS := 600
GUILD_TAG_MS := 900            ; it goes on for so long to where the boss's name was read last
GUILD_HIT_MS := 12000          ; no popup this long after the start: stop hitting and walk back anyway (the popup ends it at the first hit: the user wants as little damage as possible)
GUILD_BACK_MS := 4000
GUILD_KILL_MS := 600000
GUILD_GONE := 60                 ; no bar in this many looks (about a second each) = over, when the "defeated" message was missed. 8 was too few: the bar went unread for 9 s with the boss in front of the camera (2026-12-28)
GUILD_DIR := EnvGet("LOCALAPPDATA") "\ForgeMacro"   ; (raids.ahk sets LOGDIR only after its includes have run)
GUILD_MARK := GUILD_DIR "\guild_loadout.txt"   ; there while the guild boss's loadout may be on: a restart puts the raid loadout back first
GUILD_DONE := GUILD_DIR "\guild_done.txt"       ; written after every guild boss: a macro started in the minutes after it (also by abyss.py) went there again and waited for nothing (2026-12-30)
gGuildTimes := [], gGuildFile := ""
try {
    gGuildFile := FileRead(GUILD_DIR "\guild_times.txt")
    gGuildTimes := GuildTimes(gGuildFile)
    GUILD_LOADOUT := GuildLoadouts(gGuildFile)[1], RAID_LOADOUT := GuildLoadouts(gGuildFile)[2]
}
guildWent := 0

GuildDue(within) => gMode = "live" && GuildIn(gGuildTimes, GuildNow(gGuildFile)) <= within && (!guildWent || A_TickCount - guildWent > 3600000) && !(FileExist(GUILD_DONE) && DateDiff(A_Now, FileGetTime(GUILD_DONE), "Minutes") < 60)

GuildOnly() {   ; wait for the boss, go there, come back, again and again. Between two bosses the PC is free: Roblox needs not be in front, and nothing is pulled forward
    global failStreak
    if !gGuildTimes.Length {
        Alert("Guild boss: no times", "Set them in the app: Settings, Guild boss")
        return
    }
    if RAID_LOADOUT && FileExist(GUILD_MARK) && !GuildDue(GUILD_RAID_MIN)
        SetLoadout(RAID_LOADOUT)                ; (a guild boss that was cut short left the wrong gear on)
    note := 0, touched := A_TickCount
    Loop {
        if GuildDue(GUILD_RAID_MIN) {
            if UserBusy() && !WinActive(ROBLOX)
                Alert("Guild boss soon", "You are using the PC: click on Roblox, or leave the mouse and keyboard alone for " PULL_IDLE_MS // 60000 " min, and it goes there")
            else {
                if !WinExist(ROBLOX)
                    RejoinGame()
                WinActivate(ROBLOX)
                Nap(1500)                       ; (this also finds a Disconnected message, after hours without a key: it joins again, and RunForever comes back here)
                GuildBoss()
                failStreak := 0, touched := A_TickCount
            }
        }
        if A_TickCount >= note {                ; (a quiet log would make the watchdog restart us)
            Log("guild: waiting here, the next boss is in " Max(0, GuildIn(gGuildTimes, GuildNow(gGuildFile))) " min")
            note := A_TickCount + 240000
        }
        if A_TickCount - touched > 600000 && WinActive(ROBLOX) && !UserBusy() {   ; (Roblox disconnects after 20 min without a key)
            TapKey("Space")
            touched := A_TickCount
        }
        RejoinNap(1000, false)
    }
}

GuildBoss() {   ; from the island or the hub, with no menu open
    global guildWent
    guildWent := A_TickCount                    ; (first: an error here must not send us back again and again)
    mins := GuildIn(gGuildTimes, GuildNow(gGuildFile))
    Log("guild: going to the guild island" (mins < 1440 ? ", the boss is due in " mins " min" : ""))
    try {
        CloseEvents()
        if GUILD_LOADOUT
            SetLoadout(GUILD_LOADOUT)
        GuildTravel(true)
        if mins <= GUILD_NOW_MIN
            GuildFight(A_TickCount + (mins + GUILD_WAIT_MIN) * 60000), FileOpen(GUILD_DONE, "w").Write("done")
        else
            Log("guild: no boss soon: only the trip")
    } catch as e {
        if e.Message = "quit" || e.Message = "disconnected"
            throw e
        Alert("Guild boss missed", e.Message, "default")
        try RunWait(Format('"python" "{1}\..\capture_shot.py" "{2}\guild_error.png"', A_ScriptDir, LOGDIR), , "Hide")
    }
    ReleaseAll()
    try GuildTravel(false)
    catch as e {
        if e.Message = "quit" || e.Message = "disconnected"
            throw e
        Log("guild: no way back by the button (" e.Message "): leaving the game and joining again")
        RejoinGame()
        CloseEvents()
    }
    if RAID_LOADOUT
        SetLoadout(RAID_LOADOUT)
    Log("guild: done")
}

SetLoadout(n) {   ; T -> Equipments -> the loadout's number -> Equip. Never Save, beside it: that overwrites the loadout
    Log("guild: loadout " n)
    if n != RAID_LOADOUT && !FileExist(GUILD_MARK)
        FileAppend(n, GUILD_MARK)
    Loop 3 {
        if !HitShopTab(Scan.Screen())           ; (T toggles)
            Act("key", "t", "open the inventory")
        try {
            WaitFor(HitEquipments, STEP_TIMEOUT_MS, "the Equipments tab")
            break
        } catch as e {                          ; (just landed on the island the game did not take the key, and the whole guild boss was skipped, 2026-12-29)
            if e.Message = "quit" || A_Index = 3
                throw e
            Log("guild: the inventory did not open: again")
        }
    }
    Nap(800)                                    ; (the panel slides up)
    r := WaitStable(HitEquipments, STEP_TIMEOUT_MS, "the Equipments tab")
    Act("click", r.hit, "Equipments", r.s)
    r := WaitStable(HitLoadouts, STEP_TIMEOUT_MS, "the loadouts")
    at := LoadoutAt(r.hit, n, r.s.gw)
    Loop 3 {
        Act("click", at, "loadout " n, r.s)
        Nap(700)
        p := r.s.Pt(at)
        if chosen := LoadoutLit(PixelGetColor(p.x - Round(LOADOUT_EDGE * r.s.gw), p.y))
            break
    }
    if !chosen
        throw Error("loadout " n " could not be selected")
    s := Scan.Screen()
    if !HitLoadoutOn(s) {
        if !(eq := HitEquip(s))
            throw Error("no Equip button for loadout " n)
        Act("click", eq, "Equip", s)
        WaitFor(HitLoadoutOn, STEP_TIMEOUT_MS, "loadout " n " to be equipped")
    }
    Act("key", "t", "close the inventory")
    WaitFor((t) => !HitShopTab(t), STEP_TIMEOUT_MS, "the inventory to close")
    if n = RAID_LOADOUT && FileExist(GUILD_MARK)
        FileDelete(GUILD_MARK)
}

GuildTravel(there) {   ; the guild tab's button: to the guild island (true), or back to the main world (false)
    what := there ? "the guild island" : "the main world", want := there ? HitGuildIsland : HitMainWorld, other := there ? HitMainWorld : HitGuildIsland
    Act("key", "F4", "open the guild tab")
    r := WaitStable((s) => want(s) || other(s), STEP_TIMEOUT_MS, "the guild tab's travel button")
    if other(r.s) {                             ; (a restart can find us there)
        Act("key", "F4", "close the guild tab")
        Log("guild: in " what " already")
        return
    }
    Loop 2 {
        Act("click", r.hit, "the button to " what, r.s)
        try {
            w := WaitFor((s) => HitTravelBack(s) || !HitHudLevel(s), 15000, "the trip to " what)   ; (the loading screen hides the HUD)
            if HitTravelBack(w.s) {             ; "Travel back from Guild Island?" (2026-12-28 14:01)
                Act("click", w.hit, "Return", w.s)
                WaitFor((s) => !HitHudLevel(s), 15000, "the trip to " what)
            }
            break
        } catch as e {
            if e.Message = "quit" || A_Index = 2
                throw e
            Log("guild: still here: clicking again")
        }
    }
    WaitFor(HitHudLevel, 90000, what " to load")
    Nap(3000)
    CloseEvents()
    Log("guild: in " what)
}

GuildKey(t, side := 0, at := 0) {   ; at: when the boss's name tag was last read (0 = not yet), side: how far beside the middle of the screen (-0.5..0.5). To it, straight on once it is in the middle; at 3 s it ran past the boss and hit nothing (2026-12-31)
    if at && t - at < GUILD_TAG_MS
        return side > 0.06 ? "d" : side < -0.06 ? "a" : "w"
    if at
        t += GUILD_RUN_MS - at - GUILD_TAG_MS         ; (lost: it is about here)
    ; to the circle, then a small square on it, swinging to every side: running on, it passed the boss and hit the wall behind the circle (2026-12-29 2:00)
    return t < GUILD_RUN_MS ? "d" : ["s", "a", "w", "d"][Mod((t - GUILD_RUN_MS) // GUILD_LEG_MS, 4) + 1]
}

GuildFight(giveUp) {
    note := 0
    Loop {                                      ; wait for the summoning
        Nap(200)
        s := Scan.Look()
        if HitBossHp(s)
            break
        if A_TickCount > giveUp
            throw Error("no guild boss showed up")
        if A_TickCount > note {                 ; (also: a quiet log makes the watchdog restart us)
            Log("guild: waiting for the boss. On screen: " SubStr(StrReplace(s.text, "`n", " | "), 1, 200))
            note := A_TickCount + 60000
            TapKey("Space")                     ; (Roblox disconnects after 20 min without a key)
            try Run(Format('"python" "{1}\..\capture_shot.py" "{2}\guild_wait.png"', A_ScriptDir, LOGDIR), , "Hide")   ; the compass before the teleport, to compare with guild_last (the user, 2026-12-29)
        }
    }
    Log("guild: the boss is here: " SubStr(StrReplace(s.text, "`n", " | "), 1, 300))
    try DirDelete(LOGDIR "\guild_last", true)
    try Run(Format('"python" "{1}\..\capture_shot.py" "{2}\guild_last" 60 500', A_ScriptDir, LOGDIR), , "Hide")   ; 30 s of pictures, only the last boss is kept
    EquipWeapon()
    t0 := A_TickCount, side := at := 0
    Loop {
        Nap(30)
        t := A_TickCount - t0
        key := GuildKey(t, side, at)
        for k in ["s", "a", "w", "d"]
            if k != key && gHeldKeys.Has(k)
                KeyUp(k)
        if !gHeldKeys.Has(key)                  ; (a pause lets go of everything)
            KeyDown(key)
        if t >= GUILD_SWING_MS
            AttackDown()
        s := Scan.Look()
        if tag := HitGuildTag(s) {
            if !at
                Log("guild: the boss's name read after " t " ms, " Round(tag.cx / s.gw - 0.5, 2) " beside the middle")
            side := tag.cx / s.gw - 0.5, at := t
        }
        if hit := HitGuildBuff(s)
            break
        if t > GUILD_HIT_MS
            break
    }
    Log("guild: " (hit ? "the buff popup shows: the boss is hit" : "no buff popup in " GUILD_HIT_MS // 1000 " s") ". On screen: " SubStr(StrReplace(s.text, "`n", " | "), 1, 300))
    ReleaseAll()
    KeyDown("s")
    Nap(GUILD_BACK_MS)
    KeyUp("s")
    gone := 0, end := A_TickCount + GUILD_KILL_MS, note := 0, dead := false
    while !dead && gone < GUILD_GONE && A_TickCount < end {
        Nap(1000)
        s := Scan.Look()
        dead := HitGuildDead(s)
        gone := HitBossHp(s) ? 0 : gone + 1
        if A_TickCount > note {
            Log("guild: waiting until the boss is dead")
            note := A_TickCount + 60000
        }
    }
    Log("guild: " (dead ? "the boss is dead" : gone >= GUILD_GONE ? "no boss bar for " GUILD_GONE " looks: leaving" : "the boss still lives after " GUILD_KILL_MS // 60000 " min: leaving"))
    Nap(15000)                                  ; the loot
}
