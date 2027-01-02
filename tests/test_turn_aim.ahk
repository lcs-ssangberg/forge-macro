#Requires AutoHotkey v2.0
#SingleInstance Off
#Include ..\ahk\raidlib.ahk
#Include ..\ahk\raiddetect.ahk
#Include ..\ahk\plates.ahk
#Include ..\ahk\turnaim.ahk
; The new aiming (ahk/turnaim.ahk) without the game: its bar reader against boss_bars.py on saved pictures, the names and skill labels, and what it
; does when a bar falls. No screen, no keys. AutoHotkey64.exe /ErrorStdOut tests\test_turn_aim.ahk | Out-String
BOSS_WAVE_FROM := 8, SKILL_FROM_WAVE := 8, SKILL_SPAM_WAVE := 10, SKILL_PRE_MS := 0, SKILL_RETRY_MS := 3000
bbSeen := false, bbPresent := false, bbSum := -1, said := "", bad := 0
Log(m) {
    global said .= m "`n"
}
UseSkill(p*) => 0
BossBarsReset() => 0
Check(ok, what) {
    global bad += !ok
    FileAppend((ok ? "ok    " : "WRONG ") what "`n", "*")
}

Gdip()
DIR := A_ScriptDir "\..\research\raids\", took := 0, looked := 0, worst := 0
for pat in ["22_wave_8_boss.png", "23_wave_9_boss.png", "24_wave_10_boss.png", "20_wave_counter.png", "burst_w8b_20261214121037\*.jpg", "burst_w9_late_20261214120013\*.jpg", "burst_w10_late_20261214120111\*.jpg"]
    Loop Files DIR pat {
        if A_Index > 3
            break
        DllCall("gdiplus\GdipCreateBitmapFromFile", "wstr", A_LoopFileFullPath, "ptr*", &pic := 0)
        DllCall("gdiplus\GdipGetImageWidth", "ptr", pic, "uint*", &W := 0), DllCall("gdiplus\GdipGetImageHeight", "ptr", pic, "uint*", &H := 0)
        s := W / 2880, bw := Round(1181 * s), bh := Round(132 * s)
        DllCall("gdiplus\GdipCloneBitmapAreaI", "int", Round(851 * s), "int", Round(166 * s), "int", bw, "int", bh, "int", 0x26200A, "ptr", pic, "ptr*", &cut := 0)
        DllCall("gdiplus\GdipCreateHBITMAPFromBitmap", "ptr", cut, "ptr*", &bmp := 0, "uint", 0xFF000000)
        at := A_TickCount, f := BarsIn(bmp, bw, bh, s), took += A_TickCount - at, looked += 1
        DllCall("DeleteObject", "ptr", bmp), DllCall("gdiplus\GdipDisposeImage", "ptr", cut), DllCall("gdiplus\GdipDisposeImage", "ptr", pic)
        out := A_Temp "\turn_aim_bars.txt"
        RunWait(Format('"{1}" /c "python -W ignore "{2}\..\boss_bars.py" "{3}" > "{4}""', A_ComSpec, A_ScriptDir, A_LoopFileFullPath, out), , "Hide")
        p := StrSplit(Trim(FileRead(out), " `r`n"), " ")
        Check(Abs(p[1] - f[1]) < 0.006 && Abs(p[2] - f[2]) < 0.006, A_LoopFileName " " W "x" H ": bars " Round(f[1], 3) " " Round(f[2], 3) ", boss_bars.py " p[1] " " p[2])
        if InStr(pat, "w10") || InStr(pat, "wave_") {
            pg := Scan.File(A_LoopFileFullPath, W, H), line := ""
            for k in SkillLabels(pg)
                line .= " " k.key "=" k.name "(" k.left ")"
            FileAppend("      Asura's bar " AsuraBar(pg) ", skills" (line ? line : " not read") "`n", "*")
            if pat = "24_wave_10_boss.png"
                Check(AsuraBar(pg) = 2 && line = " z=Earthbreaker(0) x=Unstoppable Force(11)", "wave 10: the names and labels")
        }
    }
FileAppend("      a bar reading takes " Round(took / looked) " ms`n", "*")
Check(SkillTable().Count > 28 && SkillTable()["Dragon Kick"].dmg = 6.1, "the skill table from calc.js: " SkillTable().Count " skills")

gShiftLock := true                                     ; (as if the game had it on; gMode is dry: no key is sent)
Play(t, bars, wave, ms) {   ; bars(time in ms) -> the two fills
    at := A_TickCount
    while A_TickCount - at < ms
        TurnAim(t, 1, wave, bars(A_TickCount - at)), Sleep(20)
}
New() {
    global said := ""
    t := TurnState(), t.namesAt := t.skillAt := A_TickCount + 9000000
    return t
}
t := New(), Play(t, (ms) => [0.9, -1], 8, 1500)
Check(!t.hold && gHeldKeys.Has("Right"), "a boss, no damage: it turns")
Play(t, (ms) => [ms < 300 ? 0.9 : 0.84, -1], 8, 700)
Check(t.hold && !gHeldKeys.Has("Right") && InStr(said, "hitting the boss"), "damage: it stops")
Play(t, (ms) => [0.84, -1], 8, 2500)
Check(!t.hold && gHeldKeys.Has("Right"), "no damage any more: it turns again")
t := New(), t.asura := 2, Play(t, (ms) => [0.9, 0.9], 10, 1200)
Play(t, (ms) => [ms < 200 ? 0.9 : 0.86, 0.9], 10, 900)
Check(!t.hold && t.sideAt >= 0, "wave 10, only the other boss is hit: it looks on for Asura")
Play(t, (ms) => [0.86, ms < 200 ? 0.9 : 0.86], 10, 500)
Check(t.hold && InStr(said, "hitting Asura"), "... and stops at Asura")
t := New(), t.asura := 2, Play(t, (ms) => [0.9, 0.9], 10, 1200)
Play(t, (ms) => [0.9 - 0.03 * (ms // 500), 0.9], 10, 4000)
Check(t.hold && t.sideOk, "a whole turn without Asura: it takes the other boss")
Play(t, (ms) => [-1, -1], 10, 200)
Check(!t.hold, "no bars: it turns")
TURN_GIVE_UP_MS := 1500
t := New(), Play(t, (ms) => [0.9, -1], 8, 2000)
Check(t.offWave = 8 && !t.off && !gHeldKeys.Has("Right"), "never a hit: the old way")
Check(!TurnAim(t, 1, 8, [0.9, -1]), "... for the rest of the wave")
Check(TurnAim(t, 1, 9, [0.9, -1]) && !t.offWave && A_TickCount - t.searchAt < 500, "... and in the next wave a fresh search")
Check(SmallZoom(8, 9000) = ZOOM_SMALL[8] && SmallZoom(8, 11000) = ZOOM_OUT && SmallZoom(8, 21000) = ZOOM_SMALL[8], "a small boss not found in 10 s: zoomed out, then in again")
Look(t, wave, enemies*) {   ; what one look at these enemies ([studs ahead, studs to the right, health left 0..1]) makes it hold: "Right", "Left", "w", "LShift" (sprint)
    held := "", list := []
    StopTurn(), KeyUp("w")
    for e in enemies
        depth := e[1] + CAM_BACK, w := CAM_PLATE / depth, full := e.Length > 2 ? e[3] : 1
        , list.Push({x: (e[2] - CAM_SIDE) / depth / (2 * Tan(35 * 0.0174533) * gAspect), w: Max(w * full, 0.8 * w), run: w * full})   ; (from its thickness the length is only roughly known)
    TurnHunt(t, wave, list)
    Approach(t, 1, wave, A_TickCount)
    for k in ["Left", "Right", "w", "LShift"]
        held .= gHeldKeys.Has(k) ? k " " : ""
    return Trim(held)
}
bbSum := 1, t := New()
Look(t, 5, [20, 20])
Check(Abs(t.seenDeg - 45) < 1 && Abs(t.away - 28.3) < 0.5, "an enemy 20 studs ahead and 20 to the right: " Round(t.seenDeg) " degrees, " Round(t.away) " studs")
Look(t, 5, [-10, 0.1])
Check(Abs(t.seenDeg) > 170 && Abs(t.away - 10) < 0.5, "... behind the character, before the camera: " Round(t.seenDeg) " degrees, " Round(t.away) " studs")
Check(Look(t, 5, [20, 30]) = "Right", "an enemy far right: turn right, do not walk yet")
Check(Look(t, 5, [20, -30]) = "Left", "... far left: turn left")
Check(Look(t, 5, [35, 0]) = "w LShift", "... straight ahead and far: sprint to it")
Check(Look(t, 5, [10, 0]) = "w", "... nearly there: walk and swing")
Check(Look(t, 5, [4, 0]) = "", "an enemy at the sword: stand still")
Check(Look(t, 5, [30, 0], [3, -5]) = "Left", "a far one ahead and a near one on the left: the near one")
Check(Look(t, 5) = "", "its plate is gone for a moment: wait")
f := New(), Look(f, 5, [15, 26])
Check(Look(f, 5) = "", "an enemy seen at the side, then its plate is gone: go on turning there (" Round(f.facedAt - A_TickCount) " ms)")
Sleep(420)
Check(Look(f, 5) = "w LShift", "... facing it: run to where it was")
Sleep(1200)
Check(Look(f, 5) = "Right", "... nobody there: look round")
Look(t, 5, [30, 0], [3, -5]), t.goTill := 0
Sleep(600)
Check(Look(t, 5) = "Left", "... for longer: turn on, the same way round")
bbSum := 0.4, t.one := true
Check(Look(t, 8, [6, 0, 0.4]) = "" && Abs(t.away - 6) < 0.5, "a boss at 40%: its line is that much shorter, so it is near all the same")
t.seenAt := t.hitAt := 0, bbSum := 1
Check(!BossClose(t, A_TickCount), "no boss in sight and no strike: no skills")
Look(t, 9, [30, 0])
Check(!BossClose(t, A_TickCount), "... in sight but far: no skills")
Look(t, 9, [6, -8])
Check(!BossClose(t, A_TickCount), "... close but at our side: no skills yet")
Look(t, 9, [9, 0])
Check(!BossClose(t, A_TickCount), "... near, but no strike yet: no skills")
t.hitAt := t.struckAt := A_TickCount
Check(BossClose(t, A_TickCount), "... a strike landed: skills")
t := New(), Look(t, 8, [7, 0])
Check(!BossClose(t, A_TickCount), "wave 8: at the boss, no strike yet: no skill")
t.struckAt := A_TickCount
Check(BossClose(t, A_TickCount), "... a strike landed: skill")
t.struckAt := 0
Look(t, 8, [12, 0])
Check(!BossClose(t, A_TickCount), "... not there yet: no skill")
Look(t, 8, [2, 0])
Check(!BossClose(t, A_TickCount), "... on top of it: it may be behind us, a strike first")
t := New(), Look(t, 9, [2, 0])
Check(!InFront(t, A_TickCount), "a boss on top of us, no strike: keep the skill")
t.hitAt := t.struckAt := A_TickCount
Check(InFront(t, A_TickCount), "... a strike landed: press it")
t.struckAt := 0, t.hold := true
Check(!InFront(t, A_TickCount) && !BossClose(t, A_TickCount), "... x dashed through it since: z waits for the next strike")
t.seenAt := 0
Check(!InFront(t, A_TickCount) && !BossClose(t, A_TickCount), "... also when its plate is not seen")
t := New(), Look(t, 9, [7, 0])
Check(!InFront(t, A_TickCount), "the boss in front and near, no strike: keep the skill")
t.struckAt := A_TickCount
Check(InFront(t, A_TickCount), "... a strike landed: press the skill")
Look(t, 9, [20, 0])
Check(!InFront(t, A_TickCount), "... it ran off: keep the skill")
Look(t, 9, [5, 9])
Check(!InFront(t, A_TickCount), "... at our side: turn first")
t := New(), Look(t, 9, [30, 0])
Check(t.dashAt && t.dashFrom > 25, "a boss far off, straight ahead: dash")
t.dashAt := 0
Check(!DashDue(t, 5, A_TickCount) && DashDue(t, 9, A_TickCount), "... not in waves 1 to 7")
t.dashAt := A_TickCount - 500
Check(!DashDue(t, 9, A_TickCount), "... not again before it is ready")
t := New(), held := Look(t, 9, [12, 0])
Check(held = "w LShift" && !t.dashAt, "a boss 12 studs away: sprint, no dash past it: " held)
t := New(), Look(t, 9, [30, 20])
Check(!t.dashAt, "a boss far off at the side: turn first, no dash")
t := New(), t.hold := true, Look(t, 9, [30, 0])
Check(!t.dashAt, "we are hitting one: no dash")
t := New(), t.upAt := 0, t.wave := 9, gStrikes := [], n9 := A_TickCount
for k, f9 in [0.90, 0.90, 0.90, 0.88, 0.88]
    far9 := Strikes(t, [f9, -1], n9 + 100 * k)[1] || k > 1 && far9
Check(!far9, "a fall of 2% with no boss in sight: thrown-back damage")
t := New(), t.upAt := 0, t.wave := 9, Look(t, 9, [6, 0]), n9 := A_TickCount - 500
for k, f9 in [0.90, 0.90, 0.90, 0.88, 0.88]
    near9 := Strikes(t, [f9, -1], n9 + 100 * k)[1] || k > 1 && near9
Check(near9, "... with the boss right in front of us: a strike")
t := New(), t.searchAt := A_TickCount - 2000, t.seenAt := 0
Check(Look(t, 9) = "Right", "no boss in sight: turn")
t.searchAt := A_TickCount - 3600
Check(Look(t, 9) = "w LShift", "... nor in a whole turn: run a stretch")
t.searchAt := A_TickCount - 5000
Check(Look(t, 9) = "Right", "... and turn again")
t := New(), t.seenAt := A_TickCount - 7500, StopTurn(), KeyUp("w"), TurnHunt(t, 5, [])
Check(gHeldKeys.Has("w"), "nobody seen for 7.5 s in a small wave: run a stretch")
t.seenAt := A_TickCount - 5000, StopTurn(), KeyUp("w"), TurnHunt(t, 5, [])
Check(!gHeldKeys.Has("w"), "... for 5 s (the pause between two waves): turn")
slime := [{x: -0.01, w: 132, run: 40, y: 725}], t := New(), TurnHunt(t, 2, slime), t.sameAt -= 4000, StopTurn(), TurnHunt(t, 2, slime)
Check(!t.blindTill && t.sameAt, "waves 1-7: an enemy in the same place for 4 s: go on hitting it")
t.sameAt -= 1500, TurnHunt(t, 2, slime)
Check(t.blindTill > A_TickCount && (gHeldKeys.Has("Left") || gHeldKeys.Has("Right")), "... for over 5 s: it is behind us, turn round")
t := New(), TurnHunt(t, 2, slime), t.sameAt -= 9000, t.seenAt -= 9000, StopTurn(), TurnHunt(t, 2, slime)
Check(!t.blindTill, "... and another one there a while later is not the same one")
t := New(), two := [{x: 0, w: 100, run: 0, y: 720}, {x: 0.3, w: 110, run: 0, y: 400}], t.upAt := -9999, t.hitAt := 0, TurnHunt(t, 10, two)
Check(Abs(t.seenDeg) < 10, "after the first strike: Asura right ahead, the golem at the side: Asura")
t.probeAt := A_TickCount - 1250, TurnHunt(t, 10, two), TurnHunt(t, 10, two)
Check(t.seenDeg > 50, "... no strike lands for 1.2 s (it floats): the golem (" Round(t.seenDeg) " degrees)")
t := New(), alone := [{x: 0, w: 100, run: 0, y: 690}], t.upAt := A_TickCount - 5000, t.hitAt := 0, TurnHunt(t, 10, alone), t.probeAt := A_TickCount - 1250, StopTurn(), TurnHunt(t, 10, alone), TurnHunt(t, 10, alone)
Check((gHeldKeys.Has("Left") || gHeldKeys.Has("Right")) && !t.seenAt, "... and nobody else in sight: turn round for the golem")
TurnHunt(t, 10, [alone[1], {x: 0.3, w: 110, run: 0, y: 400}])
Check(t.seenDeg > 50, "... there it is")
gZoom := ZOOM_SMALL[9], t := New(), t.plate := PLATE_SMALL, StopTurn(), TurnHunt(t, 9, [{x: 0, w: CAM_PLATE * PLATE_SMALL / (ZOOM_SMALL[9] * 5.14 + 5), run: 0}]), gZoom := ZOOM_OUT
Check(Abs(t.away - 5) < 1 && Abs(t.seenDeg) < 20, "a small boss 5 studs ahead, zoomed in: " Round(t.away) " studs, " Round(t.seenDeg) " degrees")
Check(BossPlate(8, 194105) = PLATE_SMALL && BossPlate(8, 541941) = 1 && BossPlate(8, 761658) = PLATE_GIANT && BossPlate(9, 330701) = PLATE_SMALL && BossPlate(9, 804272) = 1 && BossPlate(9, 1346536) = PLATE_GIANT, "small, usual and giant bosses by their health")
z := {key: "z", name: "Earthbreaker", dmg: 5}, x := {key: "x", name: "Unstoppable Force", dmg: 6}
Check(SkillOk({key: "z", name: "Mightfall", dmg: 3.68}, 8, false) && SkillOk({key: "x", name: "Windcaller", dmg: 5.2}, 8, false), "wave 8 with the Greataxe: both skills")
Check(SkillOk(z, 8, false) && !SkillOk(x, 8, false) && SkillOk(x, 9, false) && SkillOk(x, 10, false) && SkillOk(x, 5, false) && !SkillOk({key: "z", name: "War Cry", dmg: 1}, 8, false), "wave 8: only z")
Check(SkillKeys(8, false).Length = 1 && SkillKeys(8, false)[1] = "z" && SkillKeys(9, false).Length = 2, "... also when the labels are not read")
Check(ZMissed(8, 0.9, 0.83) && !ZMissed(8, 0.9, 0.4) && !ZMissed(8, 0.9, -1) && !ZMissed(9, 0.9, 0.9), "... z missed: the bar hardly fell")
Check(SkillOk(x, 8, true) && SkillKeys(8, true).Length = 2, "... then x too")
t := TurnState(), now := A_TickCount
Check(SkillDue(t, 9, now), "the cooldown tracker: nothing read yet, look")
TrackSkills(t, [{key: "z", name: "Earthbreaker", dmg: 5.6, cast: 1.4, left: 12}, {key: "x", name: "Unstoppable Force", dmg: 9, cast: 2, left: 0}])
Check(!SkillDue(t, 8, now + 1000) && SkillDue(t, 9, now + 1000), "... z on cooldown, x ready: nothing in wave 8, x at once in wave 9")
Check(!SkillDue(t, 5, now + 1000, true) && SkillDue(t, 5, now + 12500, true) && SkillDue(t, 8, now + 12500), "... the crowd and wave 8 wait for z")
t.xToo := true
Check(SkillDue(t, 8, now + 1000), "... z missed in wave 8: x")
t.skillAt := now + 3000
Check(!SkillDue(t, 9, now + 1000), "... a press that failed: not for 3 s")
m := {key: "z", name: "Mightfall", dmg: 3.68, cast: 1.55, left: 9}, w := {key: "x", name: "Windcaller", dmg: 5.2, cast: 1.786, left: 0}
Check(CrowdSkill(m, w) && CrowdSkill(w, m) && !CrowdSkill({name: "Unstoppable Force", cast: 2}, m), "the crowd gets both skills of the Greataxe, never the dash")
t := TurnState(), TrackSkills(t, [m, w])
Check(SkillDue(t, 5, A_TickCount + 1000, true), "... Mightfall on cooldown, Windcaller ready: at once")
f := FromMemory([{at: 5000}, {at: 900}], 1000)
Check(f[1].left = 4 && f[2].left = 0, "labels not read: the cooldowns it knows")
t := TurnState(), t.near := 0, t.gMost := 9, t.gEnd := 1000
Check(CrowdNear(t, 3000) = 9 && CrowdNear(t, 6000) = 0, "effects cover the plates after the wait: the crowd is still there")
Check(!CrowdWave(2) && !CrowdWave(7), "no skills in waves 1 to 7 by default")
CROWD_WAVES := "2-7"
Check(!CrowdWave(1) && CrowdWave(2) && CrowdWave(7) && !CrowdWave(8), "the crowd skill: waves 2 to 7")
t := New(), Look(t, 5, [4, 0], [6, 3], [5, -4], [30, 0])
Check(t.near = 3, "... three at the sword, a fourth far away: " t.near)
t := New(), t.hitAt := 0
Check(Look(t, 9, [6, 0]) = "", "a boss that should be in reach: stand and swing")
t.probeAt -= 1500
Check(Look(t, 9, [6, 0]) = "w", "... 1.5 s without a strike: a step forward")
t.probeAt -= 1600
Check(InStr("Left Right", Look(t, 9, [6, 0])) && t.blindTill > A_TickCount, "... 3 s without one: turn round")
Check(Look(t, 9, [-6, 0]) = "" || t.blindTill > A_TickCount, "... and do not look while turning")
t := New(), StopTurn(), Look(t, 9, [-6, 0.5])
Check(Abs(t.seenDeg) > 150 && gHeldKeys.Has("Right"), "a boss that jumped 6 studs behind us is behind us, not ahead: turn")
TurnHunt(t, 9, [{x: (-3 - CAM_SIDE) / (CAM_BACK - 6) / (2 * Tan(35 * 0.0174533) * gAspect), w: CAM_PLATE / (CAM_BACK - 6), run: 0}])
Check(gHeldKeys.Has("Right"), "... and go on turning the same way when it is seen a bit to the other side")
StopTurn(), t := New(), Look(t, 9, [-2, 0])
Check(Abs(t.seenDeg) < 30, "... 2 studs behind may as well be ahead")
Hit10(blue) {   ; we hit a boss whose plate has been out of sight for 3 s
    StopTurn(), KeyUp("w"), t := New(), t.wave := 10, Look(t, 10, [7, 0]), t.hold := true, t.upAt -= 9000, t.seenAt -= 3000, t.plateAt -= 3000, t.goTill := 0, t.hitAt := t.struckAt := A_TickCount
    t.oursAll := 200, t.oursSeen := blue ? 190 : 60
    return t
}
t := Hit10(true)
Check(Look(t, 10) = "" && InFront(t, A_TickCount), "our colour in sight: the boss is not behind us, though its plate is gone")
t.coverAt := A_TickCount - 500
Check(Look(t, 10) = "" && InFront(t, A_TickCount), "... covered for a moment only: stay, and press")
t.coverAt := A_TickCount - 1200
Check(!InFront(t, A_TickCount) && !BossClose(t, A_TickCount), "... covered for over a second: the boss stands between us and the camera, no skill")
Check(InStr("Left Right", Look(t, 10)) && t.blindTill > A_TickCount && !InFront(t, A_TickCount), "... turn round, no skill while it turns")
t.flipAt -= 1600, t.blindTill := 0, t.coverAt := A_TickCount - 1200, StopTurn()
Check(Look(t, 10) = "" && InFront(t, A_TickCount), "... still covered right after it: no turning to and fro")
t := Hit10(false), t.coverAt := A_TickCount - 9000
Check(Look(t, 10) = "" && InFront(t, A_TickCount), "another armour colour: being covered says nothing")
t.missAt := A_TickCount
Check(!InFront(t, A_TickCount) && InStr("Left Right", Look(t, 10)) && t.blindTill > A_TickCount, "... a skill missed: turn round")
t.flipAt -= 3100, t.missAt -= 3200, t.blindTill := 0, t.hitAt := t.struckAt := A_TickCount, StopTurn()
Check(Look(t, 10) = "" && InFront(t, A_TickCount), "... once for that miss")
StopTurn(), KeyUp("w"), KeyUp("LShift")
Loop Read A_ScriptDir "\turn_aim_bars.txt" {               ; a real raid: only sword strikes count, not what is thrown back or burns
    if SubStr(A_LoopReadLine, 1, 1) = "#"
        continue
    p := StrSplit(A_LoopReadLine, "|"), t := TurnState(), t.upAt := -9999, t.health[1] := Number(p[2]), gStrikes := [40000], n := 0
    for r in StrSplit(p[5], " ")
        v := StrSplit(r, ":"), n += Strikes(t, [v[2] / 10000, -1], Number(v[1]))[1]
    Check(n >= p[3] && n <= p[4], p[1] ": " n " strikes, the usual one " Round(Median(gStrikes)))
}
Check(IsTall(330 - 45, 36) && IsTall(450 - 45, 46) && IsTall(460 - 45, 57) && !IsTall(735 - 45, 46) && !IsTall(805 - 45, 22) && !IsTall(613 - 45, 45), "the golem's plate from Asura's by its height")
t := New(), t.one := false, t.upAt := A_TickCount - 1000, t.hitAt := 0, t.searchAt := t.upAt
TurnHunt(t, 10, [{x: 0.05, w: 100, run: 100, y: 690}, {x: -0.35, w: 95, run: 95, y: 370}])
Check(t.seenDeg < 0, "wave 10, no strike yet: to the golem, though Asura is nearer (" Round(t.seenDeg) ")")
t.hitAt := A_TickCount, TurnHunt(t, 10, [{x: 0.05, w: 100, run: 100, y: 690}, {x: -0.35, w: 95, run: 95, y: 370}])
Check(t.seenDeg > 0, "... after a strike: to the nearer one (" Round(t.seenDeg) ")")
StopTurn(), KeyUp("w")
t := New(), t.upAt := -9999, t.wave := 9, gStrikes := [], slow := 0
for k, v in [0.90, 0.90, 0.90, 0.86, 0.86, 0.86, 0.82, 0.82]
    slow += Strikes(t, [v, -1], 450 * k)[1]
Check(slow = 2, "a slow PC, 450 ms a look: both strikes seen (" slow ")")
Bar(txt) => {gw: 2880, lines: [[{r: txt, y: 170, h: 20}]]}
g2 := [0, 0], h2 := BarHealth(Bar("964,175 / "), [0.738, -1], [0, 0], g2), first2 := h2[1], h2 := BarHealth(Bar("963,609 / "), [0.738, -1], h2, g2)
Check(!first2 && Abs(h2[1] / 1294434 - 1) < 0.02, "a giant's health from the left number alone, read twice (" h2[1] ")")
g2 := [0, 0], h2 := BarHealth(Bar("64,175 / "), [0.738, -1], [0, 0], g2), h2 := BarHealth(Bar("963,609 / "), [0.738, -1], h2, g2)
Check(!h2[1], "... a dropped digit: not believed")
Check(BarHealth(Bar("363,609 / 823,483"), [0.44, -1], [0, 0], [0, 0])[1] = 823483, "... both numbers: the right one")
t := New(), t.upAt := -9999, t.wave := 9, t.health[1] := 1294434, gStrikes := [250000, 250000, 250000], big := 0
for k, v in [0.90, 0.90, 0.90, 0.87, 0.87, 0.87]
    big += Strikes(t, [v, -1], 150 * k)[1]
Check(big = 1, "a strike of 3% on a giant boss counts, whatever was learned from the skills")
gStrikes := [4000], t := TurnState(), t.upAt := -9999, t.health[1] := 800000
for ms in [0, 40, 80, 120, 160, 500, 540]
    Strikes(t, [ms < 80 ? 0.9 : 0.85, -1], ms)
Check(Median(gStrikes) > 39000, "learned from the wrong thing first: one real strike puts it right")
Wait(t, wave, looks) {   ; looks: [ms, enemies near, any in sight]... -> the ms at which it starts to hit, -1 = it still waits
    for q in looks {
        t.near := q[2], t.sawIt := q[3]
        if !Gathering(t, 1, wave, 1000000 + q[1])
            return q[1]
    }
    return -1
}
t := New()
Check(Wait(t, 3, [[0, 0, 0], [3000, 0, 0], [4000, 0, 1], [5000, 2, 1], [6000, 4, 1], [6900, 5, 1], [7900, 5, 1], [8200, 5, 1]]) = 8200, "--gather: it waits while more and more enemies come, and hits when no more join")
Check(!Gathering(t, 1, 3, 1009000), "... and goes on hitting for the rest of the wave")
Check(Gathering(t, 1, 4, 1010000), "... and waits again in the next wave")
Check(Wait(New(), 3, [[0, 0, 0], [3000, 0, 1], [7900, 1, 1], [8100, 1, 1]]) = 8100, "... only one comes near: 5 s after the first one showed")
Check(Wait(New(), 3, [[0, 0, 0], [11900, 0, 0], [12100, 0, 0]]) = 12100, "... nobody seen at all: 12 s after the wave began")
Check(Wait(New(), 7, [[0, 0, 1], [2900, 1, 1], [3100, 1, 1]]) = 3100 && Wait(New(), 5, [[0, 0, 1], [3900, 1, 1], [4100, 1, 1]]) = 4100, "... waves 6 and 7: 3 s, wave 5: 4 s")
Check(!Gathering(New(), 1, 8, 1000000) && !Gathering(New(), 1, 0, 1000000), "... never on a boss wave, nor before the first wave is read")
t := New(), t.wait := true
Check(Look(t, 5, [35, 0]) = "" && Look(t, 5, [20, 30]) = "Right", "... while it waits it turns to them but does not walk")
t.wait := false
Check(Look(t, 5, [35, 0]) = "w LShift", "... and afterwards it goes to them again")
FileAppend(bad ? bad " WRONG`n" : "all good`n", "*")
ExitApp(bad ? 1 : 0)
