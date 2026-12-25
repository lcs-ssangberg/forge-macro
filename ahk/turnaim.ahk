#Requires AutoHotkey v2.0
; How the raids aim on the boss waves (the main way since 2026-12-25; --old-aim: facing W D S A in turn). Not a script of its own: raids.ahk includes it.
; Shift lock on (Ctrl: the character then looks where the camera looks) and the camera turns with the Right arrow, so the character never walks out
; of the middle. The boss bars are read many times a second in here (boss_bars.py takes 1.4 s): the turn stops the moment damage lands.
; Wave 10: Asura first; an angle that only hits the other boss is kept only when a whole turn finds nothing better.
; Both skills, on any weapon, as soon as their labels say they are ready: the stronger one first (it takes the whole Ewalkerite build-up), the other
; right behind it. Every menu click turns shift lock off first (RealClick, raidlib.ahk). When this finds no boss, the raid goes on with the old way.

TURN_AIM := true
; A hit is a sword strike, counted in health points: a strike takes 34,000-50,000 of any boss, the damage thrown back when a boss hits us and
; burning 400-5,300 (measured on 126 s of boss waves, 2026-12-25). In percent of the bar the two overlap. What a strike does is learned on the way.
TURN_STRIKE_PART := 0.3        ; a fall this large next to a usual strike is a strike
TURN_STRIKE_MS := 300          ; the bar takes this long to slide down after one
TURN_HIT_MS := 400             ; falls are measured over this long
TURN_HIT := 0.01               ; until a strike is known, or when the health number is not read: a fall of this part of the bar
TURN_LOST_MS := 1400           ; standing still without a strike for this long: turn on. Once the time between strikes is known: about one missed swing (TurnLostMs)
TURN_ROUND_MS := 3000          ; a whole turn (CAM_KEY_DEG_PER_S)
gStrikes := [], gSwings := []  ; the last strikes (health points) and the time between them (ms): kept from raid to raid
TURN_GIVE_UP_MS := 45000       ; no hit in this long with a boss there: the old way for the rest of this raid (the wave 8 boss does not walk to the player at once, often not for 14-22 s: at 20 s it gave up on 15 of 78 raids, 2026-12-25)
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

BarHealth(s, f, known) {   ; the bosses' whole health from the numbers on their bars ("363,609 / 823,483"), 0 = not read. The OCR drops and swaps digits: only a pair that fits the bar counts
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
        need := t.health[i] && gStrikes.Length ? Max(0.002, TURN_STRIKE_PART * Median(gStrikes) / t.health[i]) : TURN_HIT
        if h.Length > 2 && now - t.upAt > 1000 && h[1].f - f[i] >= need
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

TurnState() => {off: false, hold: false, hist: [[], []], health: [0, 0], fall: ["", ""], quiet: 0, unread: 0, upAt: A_TickCount, hitAt: 0, searchAt: A_TickCount, sideAt: -1, sideOk: false, turned: 0, last: 0, asura: 0, namesAt: 0, skillAt: 0, logged: false}

TurnAim(t, n, wave, f := "") {   ; one look and what follows from it, every pass of the fight loop. False when this raid goes the old way
    global bbSeen, bbPresent, bbSum, gStrikes
    if t.off
        return false
    if !ShiftLock(true) {
        TurnOff(t, n, "shift lock (Ctrl) does not come on")
        return false
    }
    now := A_TickCount
    if gHeldKeys.Has("Right")
        t.turned += now - t.last
    t.last := now
    f := f ? f : wave >= BOSS_WAVE_FROM ? BarFills() : [-1, -1]   ; (given: the test)
    bbSeen := true, bbPresent := f[1] >= 0, bbSum := bbPresent ? f[1] + Max(f[2], 0) : -1
    if !bbPresent
        t.upAt := now, t.searchAt := now, t.hold := false, t.sideAt := -1, t.sideOk := false, t.logged := false
    two := bbPresent && f[2] >= 0
    if bbPresent && now >= t.namesAt && (two || !t.health[1]) {
        s := Scan.Screen([0.25, 0.04, 0.75, 0.2], GameRect().w < 2300 ? 2 : 1), t.health := BarHealth(s, f, t.health)
        t.asura := two ? AsuraBar(s) : 0, t.namesAt := A_TickCount + (t.health[1] && (!two || t.health[2]) ? 3000 : 700)
    }
    hit := Strikes(t, f, now)
    any := hit[1] || hit[2], main := two && t.asura ? hit[t.asura] : any
    if any && !main && !t.hold && t.sideAt < 0
        t.sideAt := t.turned
    if !t.hold && (main || (any && t.sideAt >= 0 && t.turned - t.sideAt >= TURN_ROUND_MS)) {
        KeyUp("Right")                                ; (stop where it is: turning back lost the boss, the user, 2026-12-25)
        t.hold := true, t.hitAt := A_TickCount, t.sideOk := !main, t.sideAt := -1
        if !t.logged
            Log("raid " n ", wave " wave ": hitting " (two ? (hit[1] && hit[2] ? "both bosses" : (main && t.asura ? "Asura" : "one of the bosses")) : "the boss") " " Round((now - t.searchAt) / 1000, 1) " s after looking for it began")
        t.logged := true
    } else if t.hold && (main || (any && t.sideOk)) {
        if now - t.hitAt < 2000
            gSwings.Push(now - t.hitAt)
        if gSwings.Length > 9
            gSwings.RemoveAt(1)
        t.hitAt := now
    }
    if t.hold && now - t.hitAt > TurnLostMs()
        t.hold := false, t.sideOk := false, t.searchAt := now, t.logged := false
    if !t.hold {
        if bbPresent && now - t.searchAt > TURN_GIVE_UP_MS {
            TurnOff(t, n, "no hit in " TURN_GIVE_UP_MS // 1000 " s of turning")
            return false
        }
        if bbPresent && now - t.searchAt > 2 * TURN_ROUND_MS
            gStrikes := []                            ; (two whole turns without one: what it takes for a strike may be wrong)
        if !gHeldKeys.Has("Right")
            KeyDown("Right")
    } else if wave >= SKILL_FROM_WAVE && now >= t.skillAt && now - t.hitAt < 1000 && (wave >= SKILL_SPAM_WAVE || bbSum > TURN_SKILL_MIN_BAR)
        TurnSkills(t, n, wave)
    return true
}

TurnSkills(t, n, wave) {   ; every skill that is ready, the stronger one first
    both := ReadSkillsTwice(), ready := [], wait := 99
    for k in both
        if k.dmg < TURN_SKILL_MIN_DMG
            continue
        else if k.left
            wait := Min(wait, k.left)
        else
            ready.Push(k)
    if !both.Length {
        if ++t.unread < 6 {                           ; (bright effects over the labels: look again soon, and go on attacking)
            t.skillAt := A_TickCount + 700
            return
        }
        fired := UseSkill("raid " n ", wave " wave, ["z", "x"])   ; never read (another weapon, another language): both keys, z first
        t.unread := 0, t.skillAt := A_TickCount + (fired ? 10000 : SKILL_RETRY_MS), t.hitAt := A_TickCount, t.quiet := t.hitAt + 500
        return
    }
    t.unread := 0
    if !ready.Length {
        t.skillAt := A_TickCount + Min(wait, 30) * 1000
        return
    }
    if ready.Length = 2 && ready[2].dmg > ready[1].dmg
        ready := [ready[2], ready[1]]
    ReleaseAll()                                      ; (the swing in progress has to end, or the skill does not start)
    Sleep(SKILL_PRE_MS)
    said := ""
    for k in ready {
        TapKey(k.key, 120)
        Sleep(Round(k.cast * 1000))
        said .= (said ? ", then " : "") k.key " (" k.name ")"
    }
    AttackDown()
    wait := 99, missed := ""
    for k in ReadSkillsTwice()
        if k.dmg < TURN_SKILL_MIN_DMG
            continue
        else if k.left
            wait := Min(wait, k.left)
        else
            missed .= " " k.key
    t.skillAt := A_TickCount + (missed || wait = 99 ? SKILL_RETRY_MS : wait * 1000), t.hitAt := A_TickCount, t.quiet := t.hitAt + 500
    Log("raid " n ", wave " wave ": skills " said (missed ? "; no cooldown on" missed ": again soon" : ""))
}

TurnOff(t, n, why) {
    t.off := true
    KeyUp("Right")
    ShiftLock(false)
    BossBarsReset()
    Log("raid " n ": " why ": the old way of aiming for the rest of this raid")
}
