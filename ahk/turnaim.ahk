#Requires AutoHotkey v2.0
; How the raids aim on the boss waves (the main way since 2026-12-25; --old-aim: facing W D S A in turn). Not a script of its own: raids.ahk includes it.
; Shift lock on (Ctrl: the character then looks where the camera looks) and the camera turns with the Right arrow, so the character never walks out
; of the middle. The boss bars are read many times a second in here (boss_bars.py takes 1.4 s): the turn stops the moment damage lands.
; Wave 10: Asura first; an angle that only hits the other boss is kept only when a whole turn finds nothing better.
; Since 2026-12-29 it does not turn blindly any more: it reads the enemies' name plates (plates.ahk), turns the short way to the nearest one and walks up to
; it (only straight ahead: walking while it turned went round and round the last enemies). --no-hunt: off.
; Both skills, on any weapon, as soon as their labels say they are ready: the stronger one first (it takes the whole Ewalkerite build-up), the other
; right behind it. Every menu click turns shift lock off first (RealClick, raidlib.ahk). When this finds no boss, the raid goes on with the old way.

TURN_AIM := true
; A hit is a sword strike, counted in health points: a strike takes 34,000-50,000 of any boss, the damage thrown back when a boss hits us and
; burning 400-5,300 (measured on 126 s of boss waves, 2026-12-25). In percent of the bar the two overlap. What a strike does is learned on the way.
TURN_STRIKE_PART := 0.3        ; a fall this large next to a usual strike is a strike
TURN_STRIKE_MAX := 14000       ; ... and one of this many points always is (what a skill leaves burning had been learned as a strike: none of the real ones on a giant boss counted, 17 and 26 s, 2026-12-29)
TURN_STRIKE_MS := 300          ; the bar takes this long to slide down after one
TURN_HIT_MS := 400             ; falls are measured over this long
TURN_HIT := Map(8, 0.05, 9, 0.035, 10, 0.02)   ; until a strike is known, or when the health number is not read: a fall of this part of the bar, by wave (1% was thrown-back damage on a Small golem: both skills went into the air, 2026-12-29)
TURN_HIT_FACING := 0.012       ; ... with the boss in sight and in reach (a wave 9 without skills, 35 s: every strike was 3.4%)
TURN_LOST_MS := 1400           ; standing still without a strike for this long: turn on. Once the time between strikes is known: about one missed swing (TurnLostMs)
TURN_ROUND_MS := 3000          ; a whole turn (CAM_KEY_DEG_PER_S)
HUNT := true                   ; look for the name plates and go there
ZOOM_OUT := 7                  ; at the start of a raid the camera goes in to first person (i) and this many presses back out (o): always the same distance, whatever it was before (it stays from raid to raid). Up close the name plate of a boss is above the screen. A key held down is one step, however long
; Where an enemy is, from its name plate: the width gives its distance from the camera, the camera stands CAM_BACK behind the character (measured 2026-12-29)
CAM_PLATE := 4610              ; a plate is this / its distance in studs wide (px at 2880x1800)
ZOOM_SMALL := Map(8, 3, 9, 5)  ; for a Small boss it zooms in: its plate shows only within 30 studs of the camera (10 s without a strike, and two of its hits took 85% of our health, 2026-12-29). The golem further in than Hellbringer: from 26 studs behind us it could be seen only up to 4 studs ahead (31 s of looking), and Hellbringer's plate would be behind the boss bars
BOSS_HEALTH := Map(8, 542000, 9, 815000), PLATE_SMALL := 0.68, PLATE_GIANT := 1.25   ; the usual health of the boss of wave 8 and 9 in a Mythic raid: Small ones have 0.4 of it, Giant ones 1.4 to 1.6, and that much smaller or larger plates (measured 2026-12-29: 128 px instead of 104 when we hit it). shortcut: in an easier raid every boss counts as Small until the first strikes say otherwise
CAM_BACK := ZOOM_OUT * 5.14    ; studs, after that zoom (12.5 before it)
CAM_SIDE := 1.3                ; ... and that far to the right of it (shift lock)
HUNT_SPEED := 22               ; studs a second, sprinting (a guess): it runs on to where an enemy was seen, for plates show only within 46 studs of the CAMERA: zoomed out that is 10 studs ahead of us, but all of them beside and behind us
HUNT_ROUND := 3300, HUNT_RUN := 1300   ; ms: a boss not seen in one whole turn is more than 30 studs away (zoomed out the plates of those further off do not show; 20 s lost in a wave 8, 2026-12-29): run that long, turn again
HUNT_NEAR := 6                 ; waves 1-7: an enemy this close (studs) is at the sword: stop walking
HUNT_SPRINT := 14              ; still further than this: sprint there without swinging (swinging slows the walk down, the user)
HUNT_SPRINT_BOSS := 10         ; ... to a boss we are not hitting yet: nearly all the way (the user, 2027-01-01)
DASH_FROM := 20                ; ... and with the dash (q) from this far (studs). shortcut: how far a dash goes is not known, too low and we fly past the boss; the log says it ("dash: 30 -> 14 studs"), then set this to its length + HUNT_NEAR_BOSS
DASH_EVERY_MS := 1100          ; it is ready again after 0.98 s (measured 2026-12-27)
HUNT_NEAR_BOSS := 8            ; waves 8-10: close enough to stop walking
HUNT_HIT := 10                 ; ... where a boss is when a strike lands (its plate 100 px wide in 72 strikes, 2026-12-29; it was 140-175, so behind us, when nothing landed)
HUNT_SKILL := 12               ; ... and close enough for the skills, without waiting for a strike: a skill that lands does 250,000-1,400,000, the sword about 40,000 a second (measured 2026-12-29)
CROWD_WAVES := ""              ; off: waves 2-7 took as long with skills as without (16.6 s each, 2027-01-01), the user wants them kept for the bosses. "2-7" = in these waves the skills (CrowdSkill) go into the crowd as soon as it is there: 47,000 health each, one Earthbreaker is 5 swings to all of them
CROWD_NEAR := 6                ; ... that many plates near is the crowd (those behind each other are not seen). With 4 it went into the first 8 of 28, and the others came 3 s later
CROWD_WAITED := 2              ; ... with --gather, after its wait: they stand behind each other then (47 of 108 waves got no skill with 6, 2026-12-31)
GATHER := false                ; --gather: waves 1-7 stand still without swinging until the crowd is there, then hit: the Supernova's pull takes them all at once (a tester's speed runs, 2026-12-30: faster than swinging at the first ones; to be compared)
GATHER_NEAR := 3, GATHER_SETTLE_MS := 1200   ; the crowd is there: that many plates near, and for so long not one more
GATHER_MS := 5000              ; ... or this long after the first plate showed (47 recorded waves: most of them are round us 3-5 s after it)
GatherMs(wave) => Min(GATHER_MS, wave >= 6 ? 3000 : wave = 5 ? 4000 : GATHER_MS)   ; the later waves are large and quickly there (the user, 2027-01-02)
gGatherTest := false           ; --gather-test: see NextGather in raids.ahk
GATHER_BLIND_MS := 12000       ; ... or this long after the wave's number, whatever it sees
gZoom := ZOOM_OUT             ; the presses of o now
gStrikes := [], gSwings := []  ; the last strikes (health points) and the time between them (ms): kept from raid to raid
TURN_GIVE_UP_MS := 45000       ; no hit in this long with a boss there: the old way for the rest of this wave (the wave 8 boss does not walk to the player at once, often not for 14-22 s: at 20 s it gave up on 15 of 78 raids, 2026-12-25)
BEHIND_MS := 1000              ; our colour covered for this long while we hit the boss: it stands between us and the camera, turn round (see BossBehind)
SKILL_AIM_MS := 900            ; so much longer than the pause before a skill it may take to get the boss in front
TURN_SKILL_MIN_BAR := 0.25     ; waves 8 and 9: a boss this low is finished with swings, the skills are kept for the next one
TURN_SKILL_MIN_DMG := 3        ; skills under this many swings of damage are buffs (War Cry, Giant Slayer, Tauntcry): not used

BarFills() {   ; how full the two boss bars are, 0..1, -1 for no bar: boss_bars.py's rows and colours
    g := GameRect(), s := g.w / 2880, w := Round(1181 * s), h := Round(132 * s)
    return BarsIn(OCR.CreateHBitmap(g.x + Round(851 * s), g.y + Round(166 * s), w, h), w, h, s)
}

BarsIn(bmp, w, h, s) {   ; the same from a picture of that strip. Each bar is followed from its left end (see boss_bars.py)
    bits := Buffer(w * h * 4, 0), head := Buffer(40, 0)
    NumPut("uint", 40, "int", w, "int", -h, "ushort", 1, "ushort", 32, head)
    dc := DllCall("GetDC", "ptr", 0, "ptr")
    DllCall("GetDIBits", "ptr", dc, "ptr", bmp, "uint", 0, "uint", h, "ptr", bits, "ptr", head, "uint", 0)
    DllCall("ReleaseDC", "ptr", 0, "ptr", dc)
    out := [], long := Round(1101 * s)
    for top in [0, 98] {
        ends := []
        for line in [3, 5, 27, 29, 31] {              ; (above and below the health numbers)
            at := (Round((top + line) * s) * w + Round(40 * s)) * 4, end := -1, x := -1
            while ++x < long && x - end <= 10 * s {
                c := NumGet(bits, at + x * 4, "uint"), r := c >> 16 & 255, gr := c >> 8 & 255
                if r > 95 && gr > 28 && gr < 150 && (c & 255) < 125 && r - gr > 45
                    end := x
            }
            if end >= 6 * s
                ends.Push(end)
        }
        out.Push(ends.Length < 3 ? -1 : Min(1, Median(ends) / (1101 * s)))
    }
    return out
}

Median(list) {
    l := list.Clone()
    Loop l.Length - 1                                 ; (nine at most)
        Loop l.Length - 1
            if l[A_Index] > l[A_Index + 1]
                v := l[A_Index], l[A_Index] := l[A_Index + 1], l[A_Index + 1] := v
    return l[l.Length // 2 + 1]
}

BarHealth(s, f, known, guess := "") {   ; the bosses' whole health from the numbers on their bars ("363,609 / 823,483"), 0 = not read. The OCR drops and swaps digits: only a pair that fits the bar counts, or `guess`: the left number alone, when two looks agree (of a giant boss's seven digits the right number was mostly missing, and its health unknown for 25 s, 2026-12-29)
    out := known.Clone()
    for ws in s.lines {
        txt := ""
        for wd in ws
            txt .= wd.r " "
        y := (ws[1].y + ws[1].h / 2) * 2880 / s.gw, i := y < 220 ? 1 : 2
        if y < 160 || y > 305
            continue                                  ; (not on a bar)
        if !out[i] && RegExMatch(txt, "(\d{1,3}(?:[,.]\d{3})+)[ /]*(?:[1Il|] +)?(\d{1,3}(?:[,.]\d{3})+)", &m) {
            left := Number(RegExReplace(m[1], "\D")), whole := Number(RegExReplace(m[2], "\D"))
            if Abs(left / whole - f[i]) < 0.05
                out[i] := whole
        }
        if !out[i] && IsObject(guess) && f[i] > 0.1 && RegExMatch(txt, "^\D{0,3}(\d{1,3}(?:[,.'’]\d{3})+)[ /]", &m) {
            whole := Number(RegExReplace(m[1], "\D")) / f[i]
            if Abs(whole / Max(1, guess[i]) - 1) < 0.03
                out[i] := Round(whole)
            guess[i] := whole
        }
    }
    return out
}

Strikes(t, f, now) {   ; [did a strike just land on the first boss, on the second]
    global gStrikes
    hit := [false, false]
    for i, h in t.hist {
        if h.Length && (f[i] < 0 || f[i] > h[h.Length].f + 0.02)
            h.Length := 0, t.health[i] := 0, t.fall[i] := ""   ; (no bar, or another boss's)
        if f[i] < 0
            continue
        if now < t.quiet
            h.Length := 0                             ; (what a skill leaves behind is no strike)
        h.Push({t: now, f: f[i]})
        while h.Length > 2 && h[1].t < now - TURN_HIT_MS
            h.RemoveAt(1)
        if t.fall[i] {                                ; a strike is still sliding down the bar: then see what it did
            if now - t.fall[i].t < TURN_STRIKE_MS
                continue
            if t.health[i] && (did := (t.fall[i].f - f[i]) * t.health[i]) > 0 {
                if gStrikes.Length && did > 4 * Median(gStrikes)
                    gStrikes := []                    ; (those were no strikes)
                gStrikes.Push(did)
                if gStrikes.Length > 9
                    gStrikes.RemoveAt(1)
            }
            t.fall[i] := "", h.Length := 0, h.Push({t: now, f: f[i]})
            continue
        }
        need := t.health[i] ? Max(0.002, Min(TURN_STRIKE_MAX, TURN_STRIKE_PART * (gStrikes.Length ? Median(gStrikes) : 40000)) / t.health[i]) : TURN_HIT[t.wave]
        if now - t.seenAt < 500 && t.away <= HUNT_SKILL && Abs(t.seenDeg) < 35
            need := Min(need, TURN_HIT_FACING)        ; (it is right in front of us: that was our sword)
        if gAbyss
            need := Min(need, TURN_HIT[t.wave])       ; (from 13,000 health on floor 10 to 4,850,000 on floor 90)
        if h.Length > 1 && now - t.upAt > 1000 && h[1].f - f[i] >= need   ; (two looks are enough: with three wanted, a busy PC, over 200 ms a look, never saw a hit, 45 s in a wave 9, 2026-12-29)
            hit[i] := true, t.fall[i] := {t: now, f: h[1].f}
    }
    return hit
}

TurnLostMs() => gSwings.Length < 3 ? TURN_LOST_MS : Min(2600, Max(1000, 2.6 * Median(gSwings)))   ; (a combo ends with a pause of about two swings: that is no miss)

AsuraBar(s) {   ; which bar is Asura's (1 or 2), 0 when the name is not read. Each name stands above its bar
    for ws in s.lines
        for wd in ws
            if InStr(wd.n, "asura") && wd.y > 0.03 * s.gw && wd.y < 0.1 * s.gw
                return wd.y + wd.h / 2 < 182 / 2880 * s.gw ? 1 : 2
    return 0
}

SkillTable() {   ; name -> {dmg (in swings), cast (seconds)}: the calculator's own table
    static table := ""
    if !IsObject(table) {
        table := Map(), at := 1, txt := FileRead(A_ScriptDir "\..\app\calc.js", "UTF-8")
        while at := RegExMatch(txt, "'([A-Z][A-Za-z ]+)': \[\d+, ([\d.]+), ([\d.]+), \d+\]", &m, at)
            table[m[1]] := {dmg: Number(m[2]), cast: Number(m[3])}, at += m.Len
    }
    return table
}

SkillLabels(s) {   ; the two skills as the labels at the bottom right say: [{key, name, dmg, cast, left (seconds of cooldown, 0 = ready)}], z on the left
    found := []
    for name, k in SkillTable()
        if hit := s.Find(name) {
            left := 0
            for ws in s.lines
                for wd in ws
                    if Abs(wd.y - hit.y) < hit.h && wd.x >= hit.x + hit.w - 2 && wd.x < hit.x + hit.w + 3 * hit.h && (cd := CooldownShown(wd.r)) != ""
                        left := Integer(RegExReplace(RegExReplace(cd, "[Il]", "1"), "[Oo]", "0"))
            found.Push({key: "", name: name, x: hit.x, dmg: k.dmg, cast: k.cast, left: left})
        }
    if found.Length != 2
        return []
    found[1].key := found[1].x < found[2].x ? "z" : "x", found[2].key := found[1].key = "z" ? "x" : "z"
    return found
}

ReadSkills() => SkillLabels(Scan.Screen([0.55, 0.88, 1.0, 1.0], GameRect().w < 1700 ? 3 : 1))

ReadSkillsTwice() {   ; two looks: one in 25 misses a cooldown (it then stopped attacking to press a skill that could not fire), one in 8 misses a label
    a := ReadSkills()
    Sleep(120)
    b := ReadSkills()
    if !a.Length || !b.Length
        return a.Length ? a : b
    for i, k in a
        k.left := k.left && b[i].left ? Min(k.left, b[i].left) : Max(k.left, b[i].left)
    return a
}

TurnState() => {off: false, offWave: 0, flipAt: 0, missAt: 0, coverAt: 0, oursAll: 0, oursSeen: 0, dashAt: 0, dashFrom: 0, gEnd: 0, left: 0, xToo: false, cd: [], zoomed: false, hold: false, hist: [[], []], health: [0, 0], guess: [0, 0], fall: ["", ""], quiet: 0, unread: 0, upAt: A_TickCount, hitAt: 0, struckAt: 0, glowAt: 0, sureAt: 0, shotAt: 0, sameAt: 0, sameX: 0, sameY: 0, searchAt: A_TickCount, sideAt: -1, sideOk: false, turned: 0, last: 0, side: 1, seenAt: 0, away: 0, one: false, seenDeg: 0, wave: 8, seenFirst: "", near: 0, plate: 1, plateW: 0, plateAt: 0, probeAt: 0, blindTill: 0, facedAt: 0, goTill: 0, barAt: 0, sawIt: false, plateY: 0, looks: 0, sized: false, avoidY: 0, avoidTill: 0, asura: 0, namesAt: 0, skillAt: 0, logged: false, wait: false, gWave: 0, gAt: 0, gSeen: 0, gMost: 0, gMostAt: 0}

TurnAim(t, n, wave, f := "") {   ; one look and what follows from it, every pass of the fight loop. False when this raid goes the old way
    global bbSeen, bbPresent, bbSum, gStrikes, gTwoBars
    if t.off || t.offWave >= wave && t.offWave
        return false
    if t.offWave {                                    ; a new wave after one that was given up: a fresh search
        Log("raid " n ", wave " wave ": turning to the boss again")
        t.offWave := 0, t.upAt := t.searchAt := A_TickCount, t.hold := t.sized := false
    }
    if !ShiftLock(true) {
        TurnOff(t, n, "shift lock (Ctrl) does not come on")
        return false
    }
    if !t.zoomed && !f {
        t.zoomed := true
        global gZoom := ZOOM_OUT
        Loop 14 + ZOOM_OUT
            TapKey(A_Index <= 14 ? "i" : "o", 50), Sleep(50)
    }
    now := A_TickCount
    if gHeldKeys.Has("Right") || gHeldKeys.Has("Left")
        t.turned += now - t.last
    t.last := now, t.wave := Min(10, Max(8, wave))
    live := !f
    f := f ? f : wave >= BOSS_WAVE_FROM ? BarFills() : [-1, -1]   ; (given: the test)
    if gAbyss && live
        f[2] := -1                                    ; (one boss: a glow under its bar looked like a second one)
    Cost("bars", now)
    bbSeen := true, bbPresent := f[1] >= 0, bbSum := bbPresent ? f[1] + Max(f[2], 0) : -1
    if bbPresent
        t.looks++, t.barAt := now
    else {
        if live && t.looks > 20
            Log("raid " n ", wave " t.wave ": " t.looks " looks, " Round((t.barAt - t.upAt) / t.looks) " ms each:" CostText(t.looks))
        gCost.Clear(), t.guess := [0, 0], t.looks := 0, t.upAt := now, t.searchAt := now, t.hold := false, t.sideAt := -1, t.sideOk := false, t.logged := false, t.plate := gZoom = ZOOM_OUT ? 1 : PLATE_SMALL, t.sized := false, t.probeAt := 0
    }
    if live && gZoom != ZOOM_OUT && now - t.barAt > 1500
        ZoomTo(ZOOM_OUT)                              ; (the small boss is dead)
    two := bbPresent && f[2] >= 0, t.one := bbPresent && !two, gTwoBars := two || (wave = 10 && now - t.upAt < 4000)   ; (the second bar comes a moment later: it was taken for an enemy behind us)
    if bbPresent && now >= t.namesAt && (two || !t.health[1]) {
        s := Scan.Screen([0.25, 0.04, 0.75, 0.2], GameRect().w < 2300 ? 2 : 1), t.health := BarHealth(s, f, t.health, t.guess)
        Cost("names", now), t.asura := two ? AsuraBar(s) : 0, t.namesAt := A_TickCount + (t.health[1] && (!two || t.health[2]) ? 3000 : 700)
        if t.one && t.health[1] && !t.sized && BOSS_HEALTH.Has(wave) {
            t.sized := true, t.plate := BossPlate(wave, t.health[1])
            if live && t.plate = PLATE_SMALL
                ZoomTo(ZOOM_SMALL[wave])
            Log("raid " n ", wave " wave ": the boss has " t.health[1] " health" (t.plate = 1 ? "" : t.plate > 1 ? ": a giant one" : ": a small one, zoomed in"))
        }
    }
    hit := Strikes(t, f, now)
    if (hit[1] || hit[2]) && t.one && now - t.plateAt < 300 && Abs(t.seenDeg) < 40
        t.plate += (Min(1.6, Max(0.6, t.plateW * (gZoom * 5.14 + HUNT_HIT) / PlateSize())) - t.plate) / 4   ; (a Giant's plate is larger, a Small one's smaller: a strike says how far away it really is)
    any := hit[1] || hit[2], main := two && t.asura ? hit[t.asura] : any
    if any && !main && !t.hold && t.sideAt < 0
        t.sideAt := t.turned
    if !t.hold && (main || (any && (now - t.seenAt < 500 || (t.sideAt >= 0 && t.turned - t.sideAt >= TURN_ROUND_MS)))) {
        StopTurn()                                    ; (stop where it is: turning back lost the boss, the user, 2026-12-25)
        t.hold := true, t.hitAt := t.struckAt := A_TickCount, t.sideOk := !main, t.sideAt := -1
        if !t.logged
            Log("raid " n ", wave " wave ": hitting " (two ? (hit[1] && hit[2] ? "both bosses" : (main && t.asura ? "Asura" : "one of the bosses")) : "the boss") " " Round((now - t.searchAt) / 1000, 1) " s after looking for it began" (t.seenFirst ? " (" t.seenFirst ")" : ""))
        t.logged := true
    } else if t.hold && (main || (any && t.sideOk)) {
        if now - t.hitAt < 2000
            gSwings.Push(now - t.hitAt)
        if gSwings.Length > 9
            gSwings.RemoveAt(1)
        t.hitAt := t.struckAt := now
    }
    if t.hold && now - t.hitAt > TurnLostMs()
        t.hold := false, t.sideOk := false, t.searchAt := now, t.logged := false
    if live && t.one && !t.hold && t.sized && ZOOM_SMALL.Has(wave) && BossPlate(wave, t.health[1]) = PLATE_SMALL
        ZoomTo(SmallZoom(wave, now - t.searchAt))
    left := t.left := t.one ? bbSum : two ? Min(f[1], f[2]) : 0
    if t.wait := live && GATHER && HUNT && Gathering(t, n, wave, now)
        KeyUp("w"), t.goTill := t.probeAt := t.sameAt := 0   ; (w was still held from the wave before: it walked on into wave 7, the user, 2027-01-02. Nothing is hit now: that does not mean they are behind us)
    if !t.hold {
        if live && bbPresent && now - t.searchAt > 4000 && t.shotAt != t.searchAt && DirExist(shots := A_ScriptDir "\..\research\raids") {   ; a slow search: pictures of it, to find out why (only on the maker's PC: nobody else has that folder)
            t.shotAt := t.searchAt
            Log("raid " n ", wave " wave ": no hit in 4 s, taking pictures: last seen " Round((now - t.seenAt) / 1000, 1) " s ago, " Round(t.seenDeg) " degrees, " Round(t.away) " studs, zoom " gZoom)
            Run(Format('python "{1}\..\capture_shot.py" "{2}\slow_{3}_w{4}" 24 850', A_ScriptDir, shots, A_Now, wave), , "Hide")
        }
        if bbPresent && now - t.searchAt > TURN_GIVE_UP_MS {
            TurnOff(t, n, "no hit in " TURN_GIVE_UP_MS // 1000 " s of turning", wave)
            return false
        }
        if bbPresent && now - t.searchAt > 2 * TURN_ROUND_MS
            gStrikes := []                            ; (two whole turns without one: what it takes for a strike may be wrong)
        TurnHunt(t, wave, live && HUNT ? Plates(BandOf(t, now), left) : [])
    } else if live && HUNT {
        TurnHunt(t, wave, Plates(BandOf(t, now), left))
    } else
        KeyUp("w")
    Approach(t, n, wave, A_TickCount)
    if bbPresent && wave >= SKILL_FROM_WAVE && SkillDue(t, wave, now) && BossClose(t, now) && (wave >= SKILL_SPAM_WAVE || bbSum > TURN_SKILL_MIN_BAR)
        TurnSkills(t, n, wave)
    if !t.wait && CrowdWave(wave) && SkillDue(t, wave, now, true) && CrowdNear(t, now) >= (GATHER ? CROWD_WAITED : CROWD_NEAR)
        TurnSkills(t, n, wave, true)
    return true
}

CrowdNear(t, now) => now - t.gEnd < 4000 ? Max(t.near, t.gMost) : t.near   ; (they are still there when our effects cover their plates: 6 of 24 waves got no skill with up to 12 near, 2027-01-01)

Gathering(t, n, wave, now) {   ; --gather: true while it waits for the crowd of this wave (t.near, t.sawIt: from the look before)
    if wave < 1 || wave >= BOSS_WAVE_FROM
        return false
    if wave != t.gWave
        t.gWave := wave, t.gAt := now, t.gSeen := t.gMost := 0
    if !t.gAt                                         ; (this wave's wait is over)
        return false
    if t.sawIt && !t.gSeen
        t.gSeen := now
    if t.near > t.gMost
        t.gMost := t.near, t.gMostAt := now
    if !(t.gMost >= GATHER_NEAR && now - t.gMostAt > GATHER_SETTLE_MS) && !(t.gSeen && now - t.gSeen > GatherMs(wave)) && now - t.gAt < GATHER_BLIND_MS
        return true
    Log("raid " n ", wave " wave ": hitting the crowd after " Round((now - t.gAt) / 1000, 1) " s (" (t.gSeen ? Round((now - t.gSeen) / 1000, 1) " s after the first one showed, " t.gMost " near" : "nobody seen") ")")
    t.gAt := 0, t.gEnd := now
    return false
}

WalkOn(t) {
    if t.wait
        KeyUp("w")
    else if !gHeldKeys.Has("w")
        KeyDown("w")
}

Approach(t, n, wave, now) {   ; on the way to an enemy: sprint, and dash to a boss that is far off
    Sprint(gHeldKeys.Has("w") && t.away > (wave >= BOSS_WAVE_FROM && !t.hold ? HUNT_SPRINT_BOSS : HUNT_SPRINT))
    if t.dashFrom && now - t.dashAt > 400 && t.plateAt - t.dashAt > 400 {
        Log("raid " n ", wave " wave ": dash: " Round(t.dashFrom) " -> " Round(t.away) " studs in " Round((t.plateAt - t.dashAt) / 1000, 1) " s, " Round(t.seenDeg) " degrees")
        t.dashFrom := 0
    }
    if DashDue(t, wave, now) {
        t.dashAt := now, t.dashFrom := t.away
        TapKey("q", 50)
    }
}

DashDue(t, wave, now) => wave >= BOSS_WAVE_FROM && !t.hold && gHeldKeys.Has("w") && now - t.seenAt < 300 && t.away >= DASH_FROM && Abs(t.seenDeg) <= 10 && now - t.dashAt > DASH_EVERY_MS

BandOf(t, now) => t.one && now - t.plateAt < 400 && t.sawIt ? t.plateY : -1   ; one boss, in sight the look before: only round there

CrowdWave(wave) => RegExMatch(CROWD_WAVES, "^(\d+)-(\d+)$", &m) && wave >= Integer(m[1]) && wave <= Integer(m[2])

BossClose(t, now) => (now - t.seenAt < 400 ? t.away <= HUNT_SKILL && Abs(t.seenDeg) < 30 && now - t.struckAt < 2500 : t.hold && now - t.struckAt < 1000 && !BossBehind(t, now))   ; (a strike landed just now, and the boss is still in front of us. In wave 8 too: z at once, without a strike, missed 3 of 9, and no skill may miss: the user, 2027-01-01)

; The boss stands between us and the camera while we hit it: our armour's blue or cyan is covered by it (the user's idea and colour, 2027-01-02; 247 pictures of boss fights: gone for a second only then).
; A missing plate alone does not say so: two of three turns in wave 10 were wrong, and a giant's plate hides behind the boss bars in front of us too. In another colour: only after a skill that missed without a plate in sight
BossBehind(t, now) => now - t.flipAt < 1500 || !gAbyss && gZoom = ZOOM_OUT && now - t.flipAt > 3000 && (OursWorn(t) ? t.coverAt && now - t.coverAt > BEHIND_MS : t.missAt > Max(t.flipAt, t.upAt) && now - Max(t.plateAt, t.quiet) > BEHIND_MS)
OursWorn(t) => t.oursAll > 100 && t.oursSeen > 0.7 * t.oursAll
WatchOurs(t, now) {   ; after every look for plates: since when our colour is covered (coverAt, 0 = it is not), and how often it shows at all
    if (seen := OursSeen()) = ""
        return
    t.oursAll++, t.oursSeen += seen, t.coverAt := seen ? 0 : t.coverAt ? t.coverAt : now
}

IsTall(y, depth) => (1104 / gAspect - y) * depth > 7000 * 1.6 / gAspect   ; the golem's plate hangs high over the camera, Asura's as high as the camera (row 690 of the plates' strip, whatever the distance; 20 raids, 2026-12-29)

BossPlate(wave, health) => (r := health / BOSS_HEALTH[wave]) < 0.6 ? PLATE_SMALL : r > 1.25 ? PLATE_GIANT : 1

ZoomTo(steps) {   ; the camera this many presses of o away from first person
    global gZoom
    while gZoom != steps
        k := gZoom > steps ? "i" : "o", gZoom += k = "o" ? 1 : -1, TapKey(k, 50), Sleep(30)
}

SmallZoom(wave, since) => Mod(since // 10000, 2) ? ZOOM_OUT : ZOOM_SMALL[wave]   ; a Small boss not found in 10 s: 10 s zoomed out, where more of the arena shows, then in again (4 of 185 raids lost 45 s zoomed in, 2027-01-02)

PlateSize() => CAM_PLATE * 1.6 / gAspect   ; px at 2880 wide, times the distance

TurnHunt(t, wave, seen) {   ; turn the short way to the enemy that is reached soonest and walk to it; none in sight: turn on, to the side where the last one was
    best := "", least := 99, now := A_TickCount, t.sawIt := seen.Length > 0, t.near := 0, boss := wave >= BOSS_WAVE_FROM, WatchOurs(t, now), first := wave = 10 && !t.one && t.hitAt < t.upAt   ; (wave 10 before the first strike: the golem walks to us, Asura dashes about; turning to whichever was nearer swung to and fro for 4 s, 2026-12-29)
    if now < t.blindTill                              ; (turning round: see below)
        return
    look := wave < 8 ? now - t.seenAt > 400 || t.seenAt < t.upAt : (wave = 8 || gAbyss) && now - t.glowAt > 250 && (now - t.sureAt > 1500 || t.sureAt < t.upAt), far := !t.hold && look && (boss || !seen.Length) ? Glow(boss && now - t.searchAt < 12000, gZoom < ZOOM_OUT ? 600 : 350) : ""   ; (nothing hit for 12 s: what it follows is not the boss)
    if boss && far != "" && seen.Length && !seen[1].run          ; (only an orange level and no line: mushrooms in the light of its beam, 2026-12-30)
        seen := []
    for q in seen {
        if first && now < t.avoidTill && Abs(q.y - t.avoidY) < 120
            continue
        if boss && t.one
            q.w := Max(q.w, Round(q.run / Max(0.15, bbSum)))   ; (one boss: its bar says how much of the line is gone)
        p := PlaceOf(q.x, PlateSize() * t.plate / q.w, boss ? 3 : 5), p.w := q.w, p.x := q.x, p.run := q.HasOwnProp("run") ? q.run : 0, p.y := q.HasOwnProp("y") ? q.y : 0, t.near += p.away < HUNT_SPRINT
        if (cost := Abs(p.deg) / CAM_KEY_DEG_PER_S + p.away / 20 + (now < t.avoidTill && Abs(p.y - t.avoidY) < 120 ? 4 : 0) + (first && !IsTall(p.y, PlateSize() * t.plate / q.w) ? 3 : 0)) < least   ; (seconds)
            least := cost, best := p
    }
    if !best {
        if boss && t.hold && !t.wait && BossBehind(t, now) {
            Log("raid: wave " wave ": hitting the boss, but it is behind us (" (OursWorn(t) ? "our colour is covered" : "a skill missed") "): turning round")
            TurnTo(t.side, 180), t.flipAt := now, t.coverAt := 0, t.blindTill := now + 1500, t.hitAt := now, t.goTill := 0, KeyUp("w")
            return
        }
        if far != "" {                                ; the golem shoots from beyond the reach of its plate
            p := PlaceOf(far, 85, 0), t.away := p.away, t.seenDeg := p.deg, t.side := p.deg < 0 ? -1 : 1
            if t.seenAt < t.searchAt
                t.seenFirst := "its shots seen after " Round((now - t.searchAt) / 1000, 1) " s, " Round(p.deg) " degrees"
            t.seenAt := t.glowAt := now, TurnTo(t.side, Max(3, Abs(p.deg))), RunOn(t, now, HUNT_NEAR_BOSS)
        }
        if now < t.goTill {                           ; on the way to where it was
            if now >= t.facedAt - 150 {
                WalkOn(t)
                t.away := Max(HUNT_NEAR, (t.goTill - now) / 1000 * HUNT_SPEED + HUNT_NEAR)
            }
            return
        }
        if now - t.seenAt < (boss ? 1500 : 300) && (!boss || t.seenAt > t.upAt)
            return                                    ; (it may be back in a moment)
        since := now - (boss ? Max(t.searchAt, t.seenAt) : t.seenAt + 3700)   ; (the small waves: the pause between two of them is no search)
        if since > 0 && t.seenAt + boss && !t.hold && t.sideAt < 0 && Mod(since, HUNT_ROUND + HUNT_RUN) > HUNT_ROUND {   ; it is not round here: look elsewhere
            StopTurn(), t.away := 99
            WalkOn(t)
            return
        }
        KeyUp("w")
        if !t.hold
            TurnTo(t.side)
        return
    }
    if boss || !t.sameAt || now - t.seenAt > 600 || Abs(best.x - t.sameX) > 0.03 || Abs(best.y - t.sameY) > 60
        t.sameAt := now, t.sameX := best.x, t.sameY := best.y
    else if now - t.sameAt > 5000 {                   ; an enemy that hangs in the same place of the picture is behind us, between us and the camera: 18 s of swinging at nothing (2026-12-30)
        keys := ""
        for k in ["w", "Left", "Right", "LShift"]
            keys .= gHeldKeys.Has(k) ? " " k : ""
        Log("raid: wave " wave ": the same enemy in the same place for 5 s (" Round(best.deg) " degrees, " Round(best.away, 1) " studs, " seen.Length " in sight, keys" (keys = "" ? " none" : keys) ", tried for " (t.probeAt ? now - t.probeAt : 0) " ms): turning round")
        TurnTo(t.side, 180), t.blindTill := now + 1500, t.probeAt := t.sameAt := 0, KeyUp("w")
        return
    }
    if !t.seenAt || t.seenAt < t.searchAt
        t.seenFirst := "seen after " Round((now - t.searchAt) / 1000, 1) " s, " Round(best.deg) " degrees, " Round(best.away) " studs"
    t.seenAt := t.plateAt := now, t.sureAt := best.run ? now : t.sureAt, t.plateW := best.w, t.plateY := best.y, t.away := best.away, t.seenDeg := best.deg, t.side := Abs(best.deg) > 120 && (gHeldKeys.Has("Left") || gHeldKeys.Has("Right")) ? (gHeldKeys.Has("Left") ? -1 : 1) : best.deg < 0 ? -1 : 1   ; (nearly behind us: go on the way it turns, or it swings to and fro)
    RunOn(t, now, boss ? HUNT_NEAR_BOSS : HUNT_NEAR)
    walk := best.away > (boss ? HUNT_NEAR_BOSS : HUNT_NEAR), quiet := 0
    if best.away > (boss ? HUNT_SPRINT : HUNT_NEAR) || Abs(best.deg) > 30   ; (a boss's distance jumps between 3 and 10 while we stand at it)
        t.probeAt := 0
    else if !t.probeAt
        t.probeAt := now
    else if (quiet := now - Max(t.probeAt, boss ? t.hitAt : 0)) > 3000 {   ; it should be in reach and nothing happens: a step forward did not help either, so it is behind us
        TurnTo(t.side, 180), t.blindTill := now + 1500, t.probeAt := 0, KeyUp("w")
        return
    }
    if boss && (seen.Length > 1 || first) && quiet > 1200 && now > t.avoidTill {   ; Asura floats out of reach in the first seconds of wave 10, and the golem comes: take that one (3 s lost, 2026-12-29)
        t.avoidY := best.y, t.avoidTill := now + 3000, t.probeAt := 0
        if seen.Length = 1 {                          ; ... or turn round to find it (4 s of swinging under Asura)
            t.seenAt := t.goTill := 0, KeyUp("w"), TurnTo(t.side)
            return
        }
    }
    if Abs(best.deg) > (best.away < HUNT_NEAR ? 25 : 8)
        TurnTo(t.side, Abs(best.deg))
    else
        StopTurn()
    if (walk || quiet > (boss ? 600 : 1300)) && Abs(best.deg) < 30 && !(boss && now - t.hitAt < 900)
        WalkOn(t)
    else
        KeyUp("w")
}

RunOn(t, now, near) {   ; when it faces the enemy just seen, and until when it runs there if the plate is lost
    t.facedAt := now + Abs(t.seenDeg) / CAM_KEY_DEG_PER_S * 1000
    t.goTill := t.away > near ? t.facedAt + Min(2500, (t.away - near) / HUNT_SPEED * 1000) : 0
}

PlaceOf(x, depth, unsure) {   ; a plate at x (-0.5..0.5 of the width) that far from the camera -> where it is from the character: degrees to the right of straight ahead, studs away. Less than `unsure` studs behind the character counts as in front of it
    side := 2 * x * Tan(35 * 0.0174533) * gAspect * depth + CAM_SIDE, ahead := depth - gZoom * 5.14
    if ahead < 3 && ahead > -unsure
        ahead := 3                                    ; (Roblox sees 70 degrees from top to bottom)
    return {deg: DllCall("msvcrt\atan2", "double", side, "double", ahead, "cdecl double") / 0.0174533, away: Sqrt(side * side + ahead * ahead)}
}

TurnTo(side, deg := 0) {   ; the camera turns to that side: `deg` degrees, 0 = until something stops it
    k := side < 0 ? "Left" : "Right"
    KeyUp(side < 0 ? "Right" : "Left")
    if !gHeldKeys.Has(k)
        KeyDown(k)
    SetTimer(StopTurn, deg ? -Max(15, Round(deg / CAM_KEY_DEG_PER_S * 1000)) : 0)
}

Sprint(on) {   ; (while Shift is held the fight loop does not attack)
    if !on
        KeyUp("LShift")
    else if !gHeldKeys.Has("LShift")
        AttackUp(), KeyDown("LShift")
}

StopTurn() {
    SetTimer(StopTurn, 0)
    KeyUp("Right"), KeyUp("Left")
}

Z_HIT := 0.15                  ; wave 8: a z that takes this much of the bar has hit (a skill takes 30% and more of it, a strike of the sword about 7%)
; wave 8: Unstoppable Force is kept for wave 9, its boss was dead before it landed; it goes when z did not hit (the user, 2026-12-30). Every other weapon uses both (the user, now with the Greataxe, 2027-01-01)
SkillKeys(wave, xToo) => wave = 8 && !xToo ? ["z"] : ["z", "x"]
SkillOk(k, wave, xToo) => k.dmg >= TURN_SKILL_MIN_DMG && (wave != 8 || xToo || k.name != "Unstoppable Force")

TrackSkills(t, both) {   ; the cooldown tracker: when each of the two is ready again (at), by the seconds beside its label
    for k in both
        k.at := A_TickCount + k.left * 1000
    if both.Length
        t.cd := both
    return both
}

FromMemory(cd, now) {
    for k in cd
        k.left := Ceil(Max(0, k.at - now) / 1000)
    return cd
}

CrowdSkill(k, other) => k.cast <= other.cast || k.name != "Unstoppable Force"   ; both into the crowd (Windcaller is back after 5 to 9 s, 2027-01-01), but not the long dash

SkillDue(t, wave, now, crowd := false) {   ; is one ready that may be used in this wave? Each by its own cooldown: with one time for both, x stood ready until z was back, 7 s into wave 9 (2026-12-30)
    if now < t.skillAt                                ; (a press that failed, or labels that were not read)
        return false
    for i, k in t.cd
        if SkillOk(k, wave, t.xToo) && now >= k.at && !(crowd && !CrowdSkill(k, t.cd[3 - i]))
            return true
    return !t.cd.Length
}

ZMissed(wave, was, left) => wave = 8 && left >= 0 && was - left < Z_HIT   ; (no bar: dead)

CheckZ(t, n, wave, was) {   ; after the skills of wave 8: did z take its share of the bar? If not, x goes as soon as the boss is in reach
    if wave != 8 || t.xToo
        return
    Loop 3                                            ; (a flash hides the bar for a moment)
        if (left := BarFills()[1]) >= 0
            break
        else
            Sleep(100)
    if t.xToo := ZMissed(wave, was, left)
        t.skillAt := 0
    Log("raid " n ", wave 8: z " (left < 0 ? "finished the boss" : "took " Round((was - left) * 100) "% of the boss" (t.xToo ? ": it missed, x too" : "")))
}

FollowBoss(t, wave, ms, walk) {   ; keep the boss in front for that long, before and during a skill: it runs about, above all in wave 9, and x and z took 7% and 2% there (the user, 2026-12-30)
    end := A_TickCount + ms, t.wait := !walk
    Loop {
        TurnHunt(t, wave, Plates(BandOf(t, A_TickCount), t.left))
        Sleep(15)
    } until A_TickCount >= end
    KeyUp("w"), t.wait := false
}

SkillHit(t, was) => (f := BarFills())[1] >= 0 && was - f[1] - (t.one ? 0 : Max(f[2], 0)) > 0.1   ; the skill landed: the boss is in front

InFront(t, now) => now - t.seenAt < 300 ? t.plateAt = t.seenAt && t.away <= HUNT_SKILL && Abs(t.seenDeg) < 25 && now - t.struckAt < 3200 : t.hold && now - t.struckAt < 2000 && !BossBehind(t, now)   ; (not seen for a moment, but struck just now)
; It may as well stand behind us, where we overran it: z hit 7 of 7 times after a strike and missed 3 of 9 without one (2026-12-31)
; struckAt = the last strike that proves it, hitAt = until when to stay (set after every skill, hit or not). Unstoppable Force dashes through the boss, which then stands behind us:
; a z right after it missed 7 of 12 times in wave 9 (filmed, 2026-12-31), so first a strike again

AimSkill(t, wave, ms) {   ; true: the boss is in front of us and in reach, press now
    FollowBoss(t, wave, ms, true)
    end := A_TickCount + SKILL_AIM_MS
    while !(ok := InFront(t, A_TickCount)) && A_TickCount < end
        FollowBoss(t, wave, 0, true)
    return ok
}

TurnSkills(t, n, wave, crowd := false) {   ; every skill that is ready, the stronger one first. `crowd`: see CrowdSkill
    both := TrackSkills(t, ReadSkillsTwice()), ready := [], was := bbSum
    if crowd {
        if !both.Length && t.cd.Length                ; (effects over the labels, for as long as the wave lived: by the cooldowns it knows)
            both := FromMemory(t.cd, A_TickCount)
        if !both.Length || Min(both[1].dmg, both[2].dmg) < TURN_SKILL_MIN_DMG {
            t.skillAt := A_TickCount + 700
            return
        }
        both := CrowdSkill(both[1], both[2]) ? CrowdSkill(both[2], both[1]) ? both : [both[1]] : [both[2]]
    }
    for k in both
        if !SkillOk(k, wave, t.xToo)
            continue
        else if !k.left
            ready.Push(k)
    if !both.Length {
        if ++t.unread < 6 {                           ; (bright effects over the labels: look again soon, and go on attacking)
            t.skillAt := A_TickCount + 700
            return
        }
        fired := UseSkill("raid " n ", wave " wave, SkillKeys(wave, t.xToo))   ; never read (another weapon, another language): both keys, z first
        t.unread := 0, t.skillAt := A_TickCount + (fired ? 10000 : SKILL_RETRY_MS), t.hitAt := A_TickCount, t.quiet := t.hitAt + 500
        CheckZ(t, n, wave, was)
        return
    }
    t.unread := 0
    if !ready.Length
        return
    if ready.Length = 2 && ready[2].dmg > ready[1].dmg
        ready := [ready[2], ready[1]]
    ReleaseAll()                                      ; (the swing in progress has to end, or the skill does not start)
    follow := HUNT && wave >= BOSS_WAVE_FROM, said := "", stood := ""
    if !follow
        Sleep(SKILL_PRE_MS)
    for k in ready {
        if follow && !AimSkill(t, wave, said ? 0 : SKILL_PRE_MS)
            break                                     ; (it got away: the skill is kept, and the tracker knows that it is ready)
        if k.name = "Unstoppable Force"               ; (it dashes forward, through the boss: walking back holds us there, the user, 2026-12-14)
            KeyDown("s")
        if follow                                     ; (for the log: why does a skill miss?)
            stood .= (stood ? "; " : "") k.key " at " Round(t.away) " studs, " Round(t.seenDeg) " degrees, seen " (A_TickCount - t.seenAt) " ms ago, struck " (A_TickCount - t.struckAt) " ms ago"
        gone := A_TickCount - t.plateAt > BEHIND_MS, TapKey(k.key, 120)
        if follow
            FollowBoss(t, wave, Round(k.cast * 1000), false), landed := SkillHit(t, was), t.missAt := gone && !landed ? A_TickCount : t.missAt, t.struckAt := landed && k.name != "Unstoppable Force" ? A_TickCount : 0, t.quiet := A_TickCount   ; (it missed: the strike before it proves nothing any more, x went into the air after it, 2026-12-31)
        else
            Sleep(Round(k.cast * 1000))
        KeyUp("s")
        said .= (said ? ", then " : "") k.key " (" k.name ")"
        if follow && !t.struckAt                      ; (the other one after the next strike, not after a wait without swinging)
            break
    }
    AttackDown()
    if !said {
        Log("raid " n ", wave " wave ": the boss got away before the skill: kept for later")
        t.skillAt := A_TickCount + 300
        return
    }
    f := BarFills(), left := f[1] < 0 ? -1 : f[1] + (t.one ? 0 : Max(f[2], 0))
    missed := "", readyNow := false, again := TrackSkills(t, ReadSkillsTwice())
    if !again.Length                                  ; (not read after it either: do not stand still for it again right away)
        for k in ready
            if InStr(said, k.key " (")
                k.at := A_TickCount + 8000
    for k in again
        if !SkillOk(k, wave, t.xToo) || (crowd && k.key != ready[1].key)
            continue
        else if k.left
            continue
        else if InStr(said, k.key " (")
            missed .= " " k.key
        else
            readyNow := true                              ; its cooldown ended during the other one's cast: at once, not after the wait for a press that failed (3 s lost, about once a raid, 2026-12-30)
    t.skillAt := A_TickCount + (!readyNow && (missed || !again.Length) ? SKILL_RETRY_MS : 0), t.hitAt := A_TickCount, t.quiet := t.hitAt + 500
    Log("raid " n ", wave " wave ": skills " said (wave < 8 || was < 0 ? "" : left < 0 ? ", the bar is gone" : ", took " Round((was - left) * 100) "%") (missed ? "; no cooldown on" missed ": again soon" : "") (readyNow ? "; the other one is ready: " (t.struckAt ? "at once" : "after a strike") : "") (stood ? " [" stood "]" : ""))
    CheckZ(t, n, wave, was)
}

TurnOff(t, n, why, wave := 0) {   ; for this wave, or (0) for the rest of the raid
    t.offWave := wave, t.off := !wave
    StopTurn(), KeyUp("w")
    ZoomTo(ZOOM_OUT)
    ShiftLock(false)
    BossBarsReset()
    Log("raid " n ": " why ": the old way of aiming for the rest of this " (wave ? "wave" : "raid"))
}
