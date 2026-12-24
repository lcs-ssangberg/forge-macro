#Requires AutoHotkey v2.0
; A second way of aiming in the raids: --turn-aim (off by default; asked for by a tester, 2026-12-24). Not a script of its own: raids.ahk includes it.
; Shift lock on (Ctrl: the character then looks where the camera looks) and the camera turns with the Right arrow, so the character never walks out
; of the middle. The boss bars are read many times a second in here (boss_bars.py takes 1.4 s): the turn stops the moment damage lands.
; Wave 10: Asura first; an angle that only hits the other boss is kept only when a whole turn finds nothing better.
; Both skills, on any weapon, as soon as their labels say they are ready: the stronger one first (it takes the whole Ewalkerite build-up), the other
; right behind it. Every menu click turns shift lock off first (RealClick, raidlib.ahk). When this finds no boss, the raid goes on with the old way.

TURN_AIM := false
TURN_HIT := 0.01               ; a bar that falls this much within TURN_HIT_MS was hit (measured on 278 readings: a hit takes 2.5 % and more, everything else is under 1 %)
TURN_HIT_MS := 400
TURN_BACK_DEG := 25            ; the damage shows ~0.2 s after the swing that did it: turn back this much (not tried in the game yet)
TURN_LOST_MS := 1800           ; standing still without damage for this long: look for the boss again
TURN_ROUND_MS := 3000          ; a whole turn (CAM_KEY_DEG_PER_S)
TURN_GIVE_UP_MS := 20000       ; no hit in this long with a boss there: the old way for the rest of this raid
TURN_SKILL_MIN_BAR := 0.25     ; waves 8 and 9: a boss this low is finished with swings, the skills are kept for the next one
TURN_SKILL_MIN_DMG := 3        ; skills under this many swings of damage are buffs (War Cry, Giant Slayer, Tauntcry): not used

BarFills() {   ; how full the two boss bars are, 0..1, -1 for no bar: boss_bars.py's rows and colours
    g := GameRect(), s := g.w / 2880, w := Round(1181 * s), h := Round(132 * s)
    return BarsIn(OCR.CreateHBitmap(g.x + Round(851 * s), g.y + Round(166 * s), w, h), w, h, s)
}

BarsIn(bmp, w, h, s) {   ; the same from a picture of that strip
    bits := Buffer(w * h * 4, 0), head := Buffer(40, 0)
    NumPut("uint", 40, "int", w, "int", -h, "ushort", 1, "ushort", 32, head)
    dc := DllCall("GetDC", "ptr", 0, "ptr")
    DllCall("GetDIBits", "ptr", dc, "ptr", bmp, "uint", 0, "uint", h, "ptr", bits, "ptr", head, "uint", 0)
    DllCall("ReleaseDC", "ptr", 0, "ptr", dc)
    out := []
    for top in [0, 98] {
        ends := []
        Loop 5 {                                      ; five rows: the middle one of their ends counts
            row := Round((top + 4 + A_Index * 4) * s) * w * 4, n := 0, end := -1, x := w
            while --x >= 0 {
                c := NumGet(bits, row + x * 4, "uint"), r := c >> 16 & 255, gr := c >> 8 & 255
                if r > 140 && gr > 45 && gr < 135 && (c & 255) < 115 && r - gr > 70 {
                    if end < 0
                        end := x
                    if ++n > 12 * s {
                        ends.Push(end)
                        break
                    }
                }
            }
        }
        if ends.Length < 3 {
            out.Push(-1)
            continue
        }
        Loop ends.Length - 1                          ; (sort: there are five at most)
            Loop ends.Length - 1
                if ends[A_Index] > ends[A_Index + 1]
                    v := ends[A_Index], ends[A_Index] := ends[A_Index + 1], ends[A_Index + 1] := v
        out.Push(Min(1, Max(0, (ends[ends.Length // 2 + 1] - 40 * s) / (1101 * s))))
    }
    return out
}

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

TurnState() => {off: false, hold: false, hist: [[], []], upAt: A_TickCount, hitAt: 0, searchAt: A_TickCount, sideAt: -1, sideOk: false, turned: 0, last: 0, asura: 0, namesAt: 0, skillAt: 0, logged: false}

TurnAim(t, n, wave, f := "") {   ; one look and what follows from it, every pass of the fight loop. False when this raid goes the old way
    global bbSeen, bbPresent, bbSum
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
    hit := [false, false]
    for i, h in t.hist {
        if h.Length && (f[i] < 0 || f[i] > h[h.Length].f + 0.02)
            h.Length := 0                             ; (no bar, or another boss's)
        if f[i] >= 0
            h.Push({t: now, f: f[i]})
        while h.Length > 2 && h[1].t < now - TURN_HIT_MS
            h.RemoveAt(1)
        hit[i] := h.Length > 1 && now - t.upAt > 1000 && h[1].f - f[i] >= TURN_HIT
    }
    two := bbPresent && f[2] >= 0
    if two && now >= t.namesAt
        t.asura := AsuraBar(Scan.Screen([0.25, 0.04, 0.75, 0.2])), t.namesAt := A_TickCount + 3000
    any := hit[1] || hit[2], main := two && t.asura ? hit[t.asura] : any
    if any && !main && !t.hold && t.sideAt < 0
        t.sideAt := t.turned
    if !t.hold && (main || (any && t.sideAt >= 0 && t.turned - t.sideAt >= TURN_ROUND_MS)) {
        KeyUp("Right")
        TurnDeg(-TURN_BACK_DEG)
        t.hold := true, t.hitAt := A_TickCount, t.sideOk := !main, t.sideAt := -1
        if !t.logged
            Log("raid " n ", wave " wave ": hitting " (two ? (hit[1] && hit[2] ? "both bosses" : (main && t.asura ? "Asura" : "one of the bosses")) : "the boss") " " Round((now - t.searchAt) / 1000, 1) " s after looking for it began")
        t.logged := true
    } else if t.hold && (main || (any && t.sideOk))
        t.hitAt := now
    if t.hold && now - t.hitAt > TURN_LOST_MS
        t.hold := false, t.sideOk := false, t.searchAt := now, t.logged := false
    if !t.hold {
        if bbPresent && now - t.searchAt > TURN_GIVE_UP_MS {
            TurnOff(t, n, "no hit in " TURN_GIVE_UP_MS // 1000 " s of turning")
            return false
        }
        if !gHeldKeys.Has("Right")
            KeyDown("Right")
    } else if wave >= SKILL_FROM_WAVE && now >= t.skillAt && now - t.hitAt < 1000 && (wave >= SKILL_SPAM_WAVE || bbSum > TURN_SKILL_MIN_BAR)
        TurnSkills(t, n, wave)
    return true
}

TurnSkills(t, n, wave) {   ; every skill that is ready, the stronger one first
    both := ReadSkills(), ready := [], wait := 99
    for k in both
        if k.dmg < TURN_SKILL_MIN_DMG
            continue
        else if k.left
            wait := Min(wait, k.left)
        else
            ready.Push(k)
    if !both.Length {                                 ; (labels not read: both keys, z first)
        fired := UseSkill("raid " n ", wave " wave, ["z", "x"])
        t.skillAt := A_TickCount + (fired ? 10000 : SKILL_RETRY_MS), t.hitAt := A_TickCount
        return
    }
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
    for k in ReadSkills()
        if k.dmg < TURN_SKILL_MIN_DMG
            continue
        else if k.left
            wait := Min(wait, k.left)
        else
            missed .= " " k.key
    t.skillAt := A_TickCount + (missed || wait = 99 ? SKILL_RETRY_MS : wait * 1000), t.hitAt := A_TickCount
    Log("raid " n ", wave " wave ": skills " said (missed ? "; no cooldown on" missed ": again soon" : ""))
}

TurnOff(t, n, why) {
    t.off := true
    KeyUp("Right")
    ShiftLock(false)
    BossBarsReset()
    Log("raid " n ": " why ": the old way of aiming for the rest of this raid")
}
