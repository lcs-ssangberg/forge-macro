#Requires AutoHotkey v2.0
#SingleInstance Off
#Include ..\ahk\raidlib.ahk
#Include ..\ahk\raiddetect.ahk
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
Play(t, (ms) => [ms < 300 ? 0.9 : 0.86, -1], 8, 700)
Check(t.hold && !gHeldKeys.Has("Right") && InStr(said, "hitting the boss"), "damage: it stops")
Play(t, (ms) => [0.86, -1], 8, 2500)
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
Check(t.off && !gHeldKeys.Has("Right"), "never a hit: the old way")
Loop Read A_ScriptDir "\turn_aim_bars.txt" {               ; a real raid: only sword strikes count, not what is thrown back or burns
    if SubStr(A_LoopReadLine, 1, 1) = "#"
        continue
    p := StrSplit(A_LoopReadLine, "|"), t := TurnState(), t.upAt := -9999, t.health[1] := Number(p[2]), gStrikes := [40000], n := 0
    for r in StrSplit(p[5], " ")
        v := StrSplit(r, ":"), n += Strikes(t, [v[2] / 10000, -1], Number(v[1]))[1]
    Check(n >= p[3] && n <= p[4], p[1] ": " n " strikes, the usual one " Round(Median(gStrikes)))
}
gStrikes := [4000], t := TurnState(), t.upAt := -9999, t.health[1] := 800000
for ms in [0, 40, 80, 120, 160, 500, 540]
    Strikes(t, [ms < 80 ? 0.9 : 0.85, -1], ms)
Check(Median(gStrikes) > 39000, "learned from the wrong thing first: one real strike puts it right")
FileAppend(bad ? bad " WRONG`n" : "all good`n", "*")
ExitApp(bad ? 1 : 0)
