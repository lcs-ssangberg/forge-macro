#Requires AutoHotkey v2.0
#SingleInstance Off
#Include ..\ahk\raidlib.ahk
#Include ..\ahk\plates.ahk
; The name plate finder (ahk/plates.ahk) on pictures it draws itself, at five screen sizes. AutoHotkey64.exe /ErrorStdOut tests\test_plates.ahk | Out-String
bad := 0, gBand := 0, gLeft := 0   ; (gBand: the look is only 300 px high, from this row on)
Check(ok, what) {
    global bad += !ok
    FileAppend((ok ? "ok    " : "WRONG ") what "`n", "*")
}
Look(w, h, lines*) {   ; what it finds in a black game of that size with these lines ([left, top, how much is left of it, the plate's width], in px of a 2880 wide game)
    global gAspect := w / h
    s := w / 2880, first := gBand ? Round(gBand * s) : PLATE_TOP * h, high := gBand ? Round(300 * s) : Round((PLATE_BOTTOM - PLATE_TOP) * h), bits := Buffer(w * high * 4, 0), head := Buffer(40, 0)
    for l in lines {
        for row in l.Length > 5 ? [[0.085, 0xC89687, 0.65]] : l.Length > 4 ? [[0.085, 0xE0E0E0, 0.1], [0.19, 0xB4783C, 0.1]] : []      ; ([.., .., .., .., 1]: with a bit of white and orange text above the line; 1, 1: only its health number)
            Loop Round(0.03 * l[4] * s) {
                y := Round((l[2] - row[1] * l[4]) * s - first) + A_Index
                Loop Round(0.3 * l[4] * s)
                    NumPut("uint", row[2], bits, (y * w + Round((l[1] + row[3] * l[4]) * s) + A_Index) * 4)
            }
        Loop Ceil(thin := l[4] / PLATE_THIN * s) {
            y := Round(l[2] * s - first) + A_Index - 1, part := thin < 1 ? 1 : Min(1, thin - A_Index + 1)   ; (the last row is only partly covered: darker)
            Loop Round(l[3] * l[4] * s)
                NumPut("uint", Round(0x78 * part) << 16 | Round(0x32 * part) << 8 | Round(0x30 * part), bits, (y * w + Round(l[1] * s) + A_Index - 1) * 4)
        }
    }
    NumPut("uint", 40, "int", w, "int", -high, "ushort", 1, "ushort", 32, head)
    dc := DllCall("GetDC", "ptr", 0, "ptr")
    bmp := DllCall("CreateDIBitmap", "ptr", dc, "ptr", head, "uint", 4, "ptr", bits, "ptr", head, "uint", 0, "ptr")
    DllCall("ReleaseDC", "ptr", 0, "ptr", dc)
    found := PlatesIn(bmp, w, high, gBand ? first : -1, gBand ? 1 : gLeft, gBand > 0)
    if (second := PlatesIn(bmp, w, high, gBand ? first : -1, gBand ? 1 : gLeft, gBand > 0)).Length > found.Length   ; (it looks at every other row: a line of one pixel shows on one of two looks)
        found := second
    DllCall("DeleteObject", "ptr", bmp)
    return found
}
for size in [[2880, 1800], [2560, 1440], [1920, 1080], [1600, 900], [1366, 768]] {
    n := size[1] "x" size[2] ": ", f := Look(size[1], size[2], [2000, 500, 1, 170])
    Check(f.Length = 1 && Abs(f[1].w - 170) < 8 && Abs(f[1].x - (2085 / 2880 - 0.5)) < 0.003, n "a plate of 170 px: " (f.Length ? f[1].w " px at " Round(f[1].x, 3) : "not found"))
    f := Look(size[1], size[2], [900, 450, 1, 120], [1800, 600, 1, 90])
    Check(f.Length = 2 && f[1].w > f[2].w, n "two plates, the nearer one first: " f.Length)
    f := Look(size[1], size[2], [1500, 620, 1, 110]), gBand := 480, b := Look(size[1], size[2], [1500, 620, 1, 110]), gBand := 0
    Check(f.Length = 1 && b.Length = 1 && Abs(f[1].y - b[1].y) < 4 && Abs(f[1].x - b[1].x) < 0.002, n "a look at the strip round a known enemy: the same place")
    f := Look(size[1], size[2], [2100, 700, 1, 300, 1])
    Check(f.Length = 1 && Abs(f[1].w - 300) < 12, n "somebody near the camera, with a name and a level: " f.Length)
    f := Look(size[1], size[2], [2100, 700, 0.13, 135, 1, 1]), gLeft := 0.13, b := Look(size[1], size[2], [2100, 700, 0.13, 135, 1, 1]), c := Look(size[1], size[2], [2100, 700, 0.13, 135]), gLeft := 0
    Check(!f.Length && b.Length = 1 && Abs(b[1].w - 130) < 16 && !c.Length, n "the last boss with 13% left and no orange level: seen when its bar says 13% (" (b.Length ? b[1].w " px" : "not found") "), a short line without a number is nothing")
    f := Look(size[1], size[2], [2500, 200, 1, 200], [1300, 150, 1, 200], [200, 535, 1, 200], [1300, 880, 1, 170], [2100, 700, 1, 300])
    Check(!f.Length, n "the player list, the boss bars, the edge of QUESTS our own character and a near line without a name are no plates: " f.Length)
}
f := Look(2880, 1800, [1000, 260, 1, 150])
gTwoBars := true
Check(f.Length = 1 && !Look(2880, 1800, [1000, 260, 1, 150]).Length, "a second boss bar: nothing there is a plate then")
Lit(s, boxes*) => LitZoom(s, 350, boxes*)
LitZoom(s, half, boxes*) {   ; a red arena with grey things in it, each [x, y, w, h, colour] in px at 2880: where Glow() sees the wave 8 boss
    global gPlateBits
    w := Round(2880 * s), h := Round((PLATE_BOTTOM - PLATE_TOP) * 1800 * s), bits := Buffer(w * h * 4, 0)
    for q in boxes
        Loop Round(q[4] * s) {
            y := Round((q[2] - PLATE_TOP * 1800) * s) + A_Index - 1, x := Round(q[1] * s)
            Loop Round(q[3] * s)
                NumPut("uint", q.Length > 4 ? q[5] : 0x3C2723, bits, (y * w + x + A_Index - 1) * 4)
        }
    gPlateBits := {bits: bits, w: w, h: h, s: s, top: 0, band: false}
    return Glow(true, half)
}
for s in [1, 1920 / 2880, 1366 / 2880] {
    f := Lit(s, [2240, 790, 90, 150])
    Check(f != "" && Abs(f - (2285 / 2880 - 0.5)) < 0.03, "the grey wave 8 boss far off at width " Round(2880 * s) ": " (f = "" ? "not seen" : Round(f, 3)))
    Check(Abs(Lit(s, [2240, 790, 90, 150, 0x502B00]) - f) < 0.03 && Lit(s, [2240, 790, 90, 150, 0xA85500]) = "", "a gold one far off is seen, the orange blocks of our own skill are not")
    Check(LitZoom(s, 600, [930, 740, 700, 230]) = "" && Abs(LitZoom(s, 600, [930, 740, 700, 230], [2240, 790, 90, 150]) - f) < 0.03, "zoomed in, our own wide wings: not followed, the boss still is")
    Check(Lit(s, [1700, 800, 1180, 40]) = 0.5 && Lit(s, [0, 800, 1100, 40]) = -0.5, "its beam leaves the picture: beyond that edge")
    Check(Lit(s) = "" && Lit(s, [0, 560, 100, 450], [1200, 800, 400, 200]) = "", "an empty arena, the frozen edge and ourselves: nothing")
}
shots := 0, Gdip()
Loop Files A_ScriptDir "\..\research\raids\cover\*.jpg" {   ; real boss fights, 2027-01-02 (only on the maker's PC)
    DllCall("gdiplus\GdipCreateBitmapFromFile", "wstr", A_LoopFileFullPath, "ptr*", &pic := 0), shots++
    from := Round(PLATE_TOP * 900), high := Round(PLATE_BOTTOM * 900) - from, gAspect := 1.6
    DllCall("gdiplus\GdipCloneBitmapAreaI", "int", 0, "int", from, "int", 1440, "int", high, "int", 0x26200A, "ptr", pic, "ptr*", &cut := 0)
    DllCall("gdiplus\GdipCreateHBITMAPFromBitmap", "ptr", cut, "ptr*", &bmp := 0, "uint", 0xFF000000)
    PlatesIn(bmp, 1440, high, from), at := A_TickCount
    Loop 20
        ours := OursSeen()
    took := (A_TickCount - at) / 20
    DllCall("DeleteObject", "ptr", bmp), DllCall("gdiplus\GdipDisposeImage", "ptr", cut), DllCall("gdiplus\GdipDisposeImage", "ptr", pic)
    Check(ours !== "" && ours = (InStr(A_LoopFileName, "visible") = 1), A_LoopFileName ": our colour " (ours = "" ? "not known" : ours ? "in sight" : "covered") ", " Round(took, 1) " ms")
}
FileAppend("      " shots " pictures of our own colour`n", "*")
FileAppend(bad ? bad " WRONG`n" : "all good`n", "*")
ExitApp(bad ? 1 : 0)
