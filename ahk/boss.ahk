#Requires AutoHotkey v2.0
; The BOSS half of a raid cycle (Asura's Incarnate, mythic: 4 tickets = 4 raids). Included by raids.ahk, which has the helpers
; (Act, Nap, WaitFor, Log, NotLive...). Steps: M map -> click the Asura's Temple icon -> check the question names the Temple
; -> YES -> face north (race menu), turn 35 degrees right with the arrow key -> hold W until the E prompt shows over the character -> E -> boss lobby ->
; difficulty to MYTHIC -> FIGHT - MYTHIC -> fight (W forward + camera spin + attack) until the "Raid Ticket" loot shows;
; the cutscene's Skip button is clicked whenever it shows. The boss lobby only opens every 10 minutes: E is tried again until it does.

TURN_DEG := 35               ; the door, in degrees right of NORTH, turned with the arrow key after FaceNorth. Live 2026-12-16 at 2880: 31 ended left of the door, 38 right of it, 35 dead centre (--turn N tries another)
BOSS_STEP_MS := 1500          ; E opened the map instead of the lobby: walk this much further forward, then try E again
MIN_WALK_MS := 3500          ; W held at least this long before an E prompt counts (the door is ~6 s from the teleport; the waypoint's E is much nearer)
WALK_TIMEOUT_MS := 12000     ; W held this long without an E prompt = a missed door (a good walk takes ~6 s; was 20 s)
LOBBY_WAIT_MS := 1500000     ; the lobby opens every 10 min but only for a short while: keep trying E for 25 (11 was too tight once a window was missed)
BOSS_TIMEOUT_MS := 420000    ; the mythic fight: give up after 7 min
BOSS_LOAD_MS := 1000         ; after clicking FIGHT: wait this long for the fight to load ...
BOSS_TURN_DEG := 34          ; ... then the fight starts by turning the camera this far LEFT with the arrow key (what the old 270 px drag turned at 2880) ...
BOSS_FORWARD_MS := 5000      ; ... then walking forward (W) this long, to get to the boss (6000 was too far: the boss's air attack lands behind you, you walk under it and past it; 4000 too short)
BOSS_SKIP_FORWARD_MS := 5000 ; after each Skip (and equipping the weapon): walk forward this long (the cutscene puts you back at the phase-1 start spot, so as far as at the start), then hit
BOSS_Z_PHASE1 := false       ; phase 1: z (a powerful overhead slash) once, right after the forward walk, before any spinning. Off: the skill is for phase 2 only
BOSS_Z_ANIM_MS := 1800       ; ... and stand still this long for it
BOSS_HIT_DROP := 0.004       ; phase 2: the boss bar fell by this much (0..1) between two readings = the swings land
BOSS_SKILL_DROP := 0.05     ; phase 2: the skill only once the boss bar is this far (0..1) below its highest reading since the Skip = good damage, not a refill or one lucky hit
BOSS_NOHIT_MS := 3500        ; phase 2: no fall for this long = not hitting: spin to find the boss (while hitting: just hold W)
BOSS_USE_SKILLS := true     ; z and x now and then, as in the raids
; after that the character spins in place as in the raids: W, A, S, D one after the other (KEY_MS each)

EquipWeapon() {   ; hotbar slot 2. 1 first (the pickaxe), then 2: the weapon is out whatever was in the hand before (2 alone toggles it away)
    Log("equipping the weapon (1, then 2)")
    TapKey("1")
    Nap(350)
    TapKey("2")
    Nap(400)
}

BossHalf() {
    if HitMapOpen(Scan.Screen()) {   ; a map left open covers the screen: E at the door does nothing under it
        Log("boss: the map is open: closing it")
        Act("key", "m", "close the map")
        Nap(800)
    }
    if HitBossLobby(Scan.Screen()) {   ; the lobby window is open already (the macro was picked up at the door): its difficulty and FIGHT
        Log("boss: the lobby window is open already")
        EnterLobby(true)
    } else {
        try GoToBossDoor()
        catch as e {   ; a missed door (frame rate, something in the way, a stuck character): a fresh game, then once more. Recovering from "wherever" repeated a miss 7 times on 2026-12-14
            if gMode != "live" || !InStr(e.Message, "without the E prompt")
                throw e
            Log("boss: missed the door: rejoining, then once more")
            RejoinGame()
            GoToBossDoor()
        }
        EnterLobby()
    }
    FightBoss()
}

ResetCharacter() {   ; Esc, R, Enter: the character respawns at the island spawn (the Python macro's own reset). Used when the character is stuck or the map thinks we're already at the temple
    Log("boss: resetting the character (Esc, R, Enter)")
    Act("key", "Escape", "open the menu")
    Nap(800)
    Act("key", "r", "reset")
    Nap(800)
    Act("key", "Enter", "confirm")
    Nap(9000)                                   ; the respawn and the loading
}

FindYes(s) {   ; the button's small "YES" is not read on a whole-screen scan at 1920x1080: then OCR just the question, enlarged 3x (scale 1 and 2 read nothing there; 2880 never needs this)
    if y := HitYes(s)
        return y
    if y := HitYes(Scan.Screen([0.27, 0.49, 0.45, 0.60], 3))
        return y
    if !(q := HitTeleportAsk(s))
        return ""
    Log("boss: YES not read: clicking where it sits under the question")   ; (a tester's PC never read it, 2026-12-16)
    return YesByQuestion(q)
}

AskScan() {   ; the teleport question as a Scan: the whole-screen scan when that reads it, else just its area enlarged 3x (at 1280x720 the question's text is too small on the whole-screen scan; the area keeps game coordinates, so every detector still works on it)
    s := Scan.Screen()
    if HitTeleportAsk(s)
        return s
    t := Scan.Screen([0.27, 0.43, 0.46, 0.60], 3)
    return HitTeleportAsk(t) ? t : s
}

AskSettled() => SettledAsk(() => (Nap(150), AskScan()))

GoToBossDoor(retry := true) {
    Log("boss: to Asura's Temple")
    CloseEvents()                               ; (an open F3 window would swallow the M key)
    s := Scan.Screen()
    if !HitMapOpen(s) {
        Act("key", "m", "open the map")
        try s := WaitFor(HitMapOpen, STEP_TIMEOUT_MS, "the map").s
        catch as e {
            if !InStr(e.Message, "timed out")
                throw e
            Act("key", "m", "open the map, once more")   ; (the first key after the game comes to the front is sometimes lost)
            s := WaitFor(HitMapOpen, STEP_TIMEOUT_MS, "the map").s
        }
    }
    for off in [[0, 0], [-14, -10], [14, 10], [0, 18]] {   ; the icon is small: nudge until the teleport question shows
        s := AskScan()
        if HitTeleportAsk(s)
            break
        Act("click", {cx: Round(MAP_ICON[1] * s.gw) + Round(off[1] * s.gw / 2880), cy: Round(MAP_ICON[2] * s.gh) + Round(off[2] * s.gw / 2880)}, "Asura's Temple icon", s)
        Nap(900)
    }
    s := AskSettled()
    if !HitTeleportAsk(s) {
        Act("key", "m", "close the map")         ; (e.g. "Asura's Temple (You)": we are near it already and the icon asks nothing; the map must not stay open)
        if retry {
            ResetCharacter()                     ; a known place again: the island spawn
            return GoToBossDoor(false)
        }
        throw Error("clicking the map never brought up the teleport question")
    }
    if !HitTeleportTarget(s)
        throw Error("the teleport question isn't about Asura's Temple - not teleporting")
    ok := false
    for off in [0, -22, -40, -10] {                ; (still up after a click: read again where YES is, and click a little higher)
        if !HitTeleportTarget(s) || !(yes := FindYes(s))
            break
        Act("click", {cx: yes.cx, cy: yes.cy + Round(off * s.gw / 2880)}, "YES (teleport)", s)
        try {
            WaitFor((t) => !HitMapOpen(t) && !HitTeleportAsk(t), off = 0 ? 8000 : 5000, "the map to close")
            ok := true
            break
        } catch as e {
            if e.Message = "quit"
                throw e
            Log("boss: the teleport question is still up: clicking YES a little higher")
            s := AskSettled()
        }
    }
    if !ok {
        if retry {
            Log("boss: YES did not teleport: asking once more from the map")
            return GoToBossDoor(false)
        }
        throw Error("the teleport YES never closed the map")
    }
    Nap(4000)                                   ; the teleport loads
    TurnCamera()
    WalkToDoor()
}

FaceNorth() {   ; T -> the Shop tab -> Go to Race Menu -> Close: the game puts the camera back facing north (and level), whatever it was. No Esc or Enter and no other button: the shop sells for Robux, the race menu has Reroll
    Log("boss: north: opening the race menu and closing it")
    if !HitShopTab(Scan.Screen())               ; (T toggles)
        Act("key", "t", "open the inventory")
    for attempt in [1, 2] {                    ; the panel slides up after T: the first scan found Shop ~40 px too high (1267, settled 1311; 2026-12-20, 3 of 3) and the click missed. Wait, scan again, click
        r := NorthStep(HitShopTab, "the Shop tab")
        Nap(800)
        r := NorthStep(HitShopTab, "the Shop tab")
        Act("click", r.hit, "Shop", r.s)
        try {
            WaitFor(HitRaceMenuBtn, 3000, "Go to Race Menu")
            break
        } catch as e {
            if e.Message = "quit"
                throw e
            Log("boss: north: the Shop click did not open the shop: looking again")
        }
    }
    r := NorthStep(HitRaceMenuBtn, "Go to Race Menu")
    Act("click", r.hit, "Go to Race Menu", r.s)
    r := NorthStep((s) => HitRaceOpen(s) ? HitRaceClose(s) : "", "the race menu")
    Act("click", r.hit, "Close (race menu)", r.s)
    NorthStep((s) => !HitRaceOpen(s) && !HitShopTab(s), "the race menu to close")
}

NorthStep(fn, what) {   ; WaitFor, and on a miss log what is on screen and keep the frame (a tester's log must show why)
    try
        return WaitFor(fn, STEP_TIMEOUT_MS, what)
    catch as e {
        if e.Message = "quit"
            throw e
        Log("boss: north: never saw " what ". On screen: " SubStr(StrReplace(Scan.Screen().text, "`n", " | "), 1, 220))
        try RunWait(Format('"python" "{1}\..\capture_shot.py" "{2}\wait_last.png"', A_ScriptDir, LOGDIR), , "Hide")
        throw e
    }
}

TurnCamera() {   ; north, then the arrow key: the same turn on every PC (a mouse drag turned by the camera sensitivity and the screen scaling)
    if gMode != "live"
        NotLive("face north (T, Shop, race menu, Close) and turn " TURN_DEG " degrees right with the arrow key")
    FaceNorth()
    h0 := CompassHeading()                      ; (both readings are only for the log: north should read about 0)
    Gate()
    TurnDeg(TURN_DEG)
    Nap(400)
    h1 := CompassHeading()
    Log("boss: turning the camera " TURN_DEG " degrees right of north (compass " (h0 = "" ? "unreadable" : Round(h0)) " -> " (h1 = "" ? "unreadable" : Round(h1)) ")")
}

WalkToDoor() {
    Log("boss: walking to the door")
    if gMode != "live"
        NotLive("hold W until the E prompt shows over the character")
    start := A_TickCount
    toldNpc := false
    KeyDown("w")
    Loop {
        Nap(80)
        if !gHeldKeys.Has("w")
            KeyDown("w")                        ; (after a pause)
        if A_TickCount - start > MIN_WALK_MS && (e := FindE()) {   ; (an E before this is the waypoint's, not the door's: never press E until we have really walked toward the door)
            g := GameRect()
            ex := (e.x - g.x) / g.w, ey := (e.y - g.y) / g.h
            if !HitQuestNpc(Scan.Screen([ex - 0.08, ey - 0.22, ex + 0.08, ey - 0.02], 2), ex, ey)
                break
            if !toldNpc
                Log("boss: that E is the quest NPC's: walking on"), toldNpc := true
        }
        if A_TickCount - start > WALK_TIMEOUT_MS {
            ReleaseAll()
            try RunWait(Format('"python" "{1}\..\capture_shot.py" "{2}\door_missed.png"', A_ScriptDir, LOGDIR), , "Hide")   ; (where the walk ended, for a tester's "Send logs")
            Log("boss: no E prompt: saved the screen to " LOGDIR "\door_missed.png")
            throw Error("walked for " WALK_TIMEOUT_MS // 1000 " s without the E prompt showing at the door")
        }
    }
    ReleaseAll()
    Log("boss: at the door after " (A_TickCount - start) " ms")
    Nap(250)
}

EnterLobby(open := false) {
    end := A_TickCount + LOBBY_WAIT_MS
    if !open {
        Loop {
            if HitMapOpen(Scan.Screen()) {      ; (a map that is open covers the door: found open more than once; close it before every try)
                Log("boss: E opened the map: this is the waypoint, not the boss door: closing it and walking a little further")
                Act("key", "m", "close the map")
                Nap(800)
                KeyDown("w")                    ; (the waypoint's E prompt sits a few steps before the door's: the walk stopped there)
                Nap(BOSS_STEP_MS)
                KeyUp("w")
                Nap(400)
            }
            if no := HitQuestTalk(s := Scan.Screen()) {   ; (his label was missed on the way and E went to him: 12 minutes of E at an open conversation, 2026-12-27)
                Log("boss: E went to the quest NPC, not the boss door: saying no and trying the door again")
                Act("click", no, "I have no part in this", s)
                Nap(4000)                       ; (he answers first; from the same spot E then opened the lobby)
            }
            Act("key", "e", "interact with the door")
            try {
                WaitFor(HitBossLobby, 6000, "the Boss Lobby")
                break
            } catch as e {
                if e.Message = "quit"
                    throw e
                if A_TickCount > end
                    throw Error("the boss lobby never opened in " LOBBY_WAIT_MS // 60000 " min")
            }
            Log("boss: the lobby isn't open yet (it opens every 10 min): E again in 15 s")
            Nap(15000)
        }
    }
    SetMythic()
    s := Scan.Screen()
    fight := HitFightMythic(s)
    if !fight
        throw Error("no FIGHT - MYTHIC button (is the difficulty really mythic?)")
    Act("click", fight, "FIGHT - MYTHIC", s)    ; (Act pauses 700 ms after a click)
    Nap(Max(0, BOSS_LOAD_MS - 700))             ; the fight loads, then FightBoss turns the camera
}

SetMythic() {
    Loop 6 {
        s := Scan.Screen()
        if HitDiffMythic(s)
            return
        lab := DiffLabel(s)
        if !lab
            throw Error("can't read the boss difficulty")
        Act("click", {cx: lab.cx + Round(DIFF_ARROW_DX * s.gw), cy: lab.cy}, "difficulty > (now " lab.name ")", s)
        Nap(500)
    }
    throw Error("couldn't set the difficulty to MYTHIC")
}

FightBoss(resume := false) {   ; resume: the fight is already on (a boss-only run started in the arena, or the last run ended early): no weapon swap, camera turn or forward walk, phase 2 rules from the start
    Log("boss: " (resume ? "resuming the fight" : "fighting"))
    if gMode != "live"
        NotLive("turn the camera " BOSS_TURN_DEG " degrees left, hold the attack, walk forward (W) " BOSS_FORWARD_MS " ms, then spin with W A S D, click Skip in cutscenes, until the Raid Ticket loot shows")
    if !resume {
        EquipWeapon()                           ; (just spawned into the arena: the weapon isn't out)
        TurnDeg(-BOSS_TURN_DEG)                 ; left
        Nap(300)
    }
    start := A_TickCount
    nextScan := start + 1000
    nextSkill := start + SKILL_EVERY_MS
    keys := ["w", "a", "s", "d"]
    ki := 0, cur := "", keyUntil := 0
    fwdUntil := resume ? start : start + BOSS_FORWARD_MS   ; (set again after each Skip)
    barSeen := false, barGone := 0, why := ""
    phase2 := resume, lastFall := 0, prevSum := -1, wasHitting := false   ; phase 2 = after the first Skip
    away := false                               ; a long pause since the boss bar was last seen
    zDone := false, zTries := 0, spin := false, peak := -1, goodDmg := false
    Loop {
        t0 := A_TickCount
        Nap(30)                                 ; (pausing lets go of everything: it is all pressed again below)
        now := A_TickCount
        if now - t0 > 30000 {                   ; back from a long pause: that time doesn't count, and we may have died meanwhile
            start += now - t0, away := true
            Log("boss: paused for " (now - t0) // 1000 " s: looking whether the fight is still on")
        }
        BossBarsTick()                          ; (how full the boss bar is, from pixels, in the background)
        if bbSum >= 0 {
            if prevSum >= 0 && bbSum < prevSum - BOSS_HIT_DROP
                lastFall := now
            prevSum := bbSum
            if phase2 && bbSum > peak
                peak := bbSum
            if phase2 && !goodDmg && peak >= 0 && peak - bbSum >= BOSS_SKILL_DROP {
                goodDmg := true
                Log("boss: good damage (bar down " Round((peak - bbSum) * 100) "% since the phase started): skill allowed")
            }
        } else
            prevSum := -1
        hitting := phase2 && now - lastFall < BOSS_NOHIT_MS
        if phase2 && hitting != wasHitting {
            wasHitting := hitting
            Log("boss: phase 2 " (hitting ? "hitting the boss: standing still and attacking, skill allowed" : "no damage for " BOSS_NOHIT_MS // 1000 " s: spinning to find it again"))
        }
        if BOSS_Z_PHASE1 && !phase2 && !zDone && now >= fwdUntil {   ; the walk to the boss is over: z first, no spinning before it
            fired := UseSkill("boss z", ["z"], BOSS_Z_ANIM_MS)
            zTries += 1
            zDone := true                           ; (one press: a second try 3 s later is too late, the Skip comes soon)
            continue
        }
        if hitting && !spin {                   ; the swings land (phase 2): stand still and kill it (walking on carries you past the boss) - until the skill is used: then spin, to turn back to the boss
            if cur != ""
                KeyUp(cur), cur := ""
            if gHeldKeys.Has("w")
                KeyUp("w")
        } else if now < fwdUntil {              ; first: forward, to the boss
            if cur != ""
                KeyUp(cur), cur := ""
            if !gHeldKeys.Has("w")
                KeyDown("w")
        } else if now >= keyUntil {             ; then: W, A, S, D in turn = a small square
            if cur != ""
                KeyUp(cur)
            else
                KeyUp("w")                      ; (the forward walk ends: no diagonal on the first step)
            ki := Mod(ki, 4) + 1, cur := keys[ki]
            KeyDown(cur)
            keyUntil := now + KEY_MS[cur]
        } else if !gHeldKeys.Has(cur)
            KeyDown(cur)
        AttackDown()
        if BOSS_USE_SKILLS && phase2 && hitting && goodDmg && A_TickCount >= nextSkill {   ; the skill only once the swings land in phase 2
            fired := UseSkill("boss")
            nextSkill := A_TickCount + (fired ? SKILL_EVERY_MS : SKILL_RETRY_MS)
            if !spin {
                spin := true                    ; the user: after the skill, spin (the boss's air attack leaves you past it and standing still never turns you back)
                Log("boss: skill used: spinning from now on")
            }
        }
        if A_TickCount >= nextScan {
            s := Scan.Screen()
            nextScan := A_TickCount + 1000
            skip := HitSkip(s)
            if HitBossTicket(s) || HitTicketCap(s) {
                why := "the ticket loot showed"
                break
            }
            if HitBossBar(s) {
                barSeen := true, away := false
                barGone := 0
            } else if (barSeen || away) && !skip {
                barGone += 1                    ; the boss bar was there and is gone (dead: you are back at spawn)
                if barGone >= 8 && away         ; (without us nobody beat it: no tickets, so not on to the raids)
                    throw Error("the boss fight ended during the pause")
                if barGone >= 8 {                ; (8 scans: a cutscene between two Skips hides the bar for a few seconds, 3 called a live boss dead on 2026-12-15)
                    why := "the boss bar went away"
                    break
                }
            }
            if skip {
                barGone := 0
                ReleaseAll()
                Act("click", skip, "Skip", s)
                Nap(500)
                EquipWeapon()                   ; (the cutscene puts the weapon away)
                cur := "", keyUntil := 0        ; (ReleaseAll let go of the spin key)
                fwdUntil := A_TickCount + BOSS_SKIP_FORWARD_MS   ; and the cutscene moved us back: forward as far as at the start
                phase2 := true, lastFall := 0, prevSum := -1, wasHitting := false, spin := false, peak := -1, goodDmg := false
                continue
            }
            if A_TickCount - start > BOSS_TIMEOUT_MS
                throw Error("the boss fight took over " BOSS_TIMEOUT_MS // 60000 " min with no ticket loot")
        }
    }
    ReleaseAll()
    Log("boss: dead after " (A_TickCount - start) // 1000 " s (" why ")")
    Nap(15000)                                  ; the loot toasts, and the teleport back to the island: FIND MATCH 3 s after the kill failed twice (2026-12-15 01:24 and 01:49: "Traveling...", then the menu again, no raid)
}
