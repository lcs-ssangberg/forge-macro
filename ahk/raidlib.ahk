#Requires AutoHotkey v2.0
#Include OCR.ahk
; Screen reading + input helpers for the raids script (raids.ahk) and its offline test (tests/test_raid_detect.ahk).
;
; Reading: the game is read with Windows' OCR and buttons are found by their TEXT (whole words, in a region of the
; game area given as fractions 0..1: [left, top, right, bottom]), so nothing depends on a picture of a button.
;   s := Scan.Screen([0, 0, 1, 1])      ; OCR of (part of) the Roblox window right now
;   s := Scan.File("shot.png")          ; the same on a saved screenshot (tests)
;   hit := s.Find("Retry", [0.12, 0.75, 0.42, 0.90])   ; "" or {x, y, w, h, cx, cy} in game pixels
;   p := s.Pt(hit)                      ; where that is on the screen (for the mouse)
; Input is sent only when gMode is "live" ("dry": logs only, "move": the mouse moves but never clicks).

CoordMode("Pixel", "Screen")
CoordMode("Mouse", "Screen")

ROBLOX := "ahk_exe RobloxPlayerBeta.exe"
gMode := "dry"
gLeftHeld := false
gHeldKeys := Map()

GameRect() {  ; the inside of the Roblox window (no title bar), in screen pixels
    if !WinExist(ROBLOX)
        throw Error("Roblox isn't running")
    WinGetClientPos(&x, &y, &w, &h, ROBLOX)
    return {x: x, y: y, w: w, h: h}
}

Norm(s) => StrLower(RegExReplace(s, "[^A-Za-z0-9]", ""))   ; "Retry (0/1)" -> words "retry", "01"

OcrLang() {   ; an English recognizer when one is installed: the default is the Windows user's own language, and the game's text is English
    static lang := ""
    if lang = "" {
        lang := "FirstFromAvailableLanguages"
        for t in StrSplit(OCR.GetAvailableLanguages(), "`n")
            if InStr(t, "en") = 1 {
                lang := t
                break
            }
    }
    return lang
}

ScanScale(w, h) {   ; how much a scan is enlarged: Windows' OCR misses the small labels of a small game
    static forced := EnvGet("FORGE_SCAN_SCALE")   ; (for trying others with tests/test_raid_detect.ahk)
    if forced != ""
        return Number(forced)
    return w < 1700 ? 2 : 1
}

Gdip() {
    static token := 0
    if !token {
        DllCall("LoadLibrary", "str", "gdiplus")
        NumPut("uint", 1, start := Buffer(24, 0))
        DllCall("gdiplus\GdiplusStartup", "ptr*", &token, "ptr", start, "ptr", 0)
    }
}

ReadEnlarged(pic, w, h, scale, x, y) {   ; the OCR of a GDI+ picture (which this disposes of), enlarged with smooth edges: the library's own hard-edged enlarging reads far worse (1680x1050: 4 labels missed against 0). Positions come back in screen pixels
    scale := Min(scale, OCR.MaxImageDimension / Max(w, h))
    sw := Max(40, Round(w * scale)), sh := Max(40, Round(h * scale))
    DllCall("gdiplus\GdipCreateBitmapFromScan0", "int", sw, "int", sh, "int", 0, "int", 0x26200A, "ptr", 0, "ptr*", &big := 0)
    DllCall("gdiplus\GdipGetImageGraphicsContext", "ptr", big, "ptr*", &g := 0)
    DllCall("gdiplus\GdipSetInterpolationMode", "ptr", g, "int", 7)   ; high quality bicubic: also three times as fast as the plain one
    DllCall("gdiplus\GdipSetPixelOffsetMode", "ptr", g, "int", 2)
    DllCall("gdiplus\GdipDrawImageRectI", "ptr", g, "ptr", pic, "int", 0, "int", 0, "int", Round(w * scale), "int", Round(h * scale))
    DllCall("gdiplus\GdipDeleteGraphics", "ptr", g)
    DllCall("gdiplus\GdipCreateHBITMAPFromBitmap", "ptr", big, "ptr*", &hbm := 0, "uint", 0xFF000000)
    DllCall("gdiplus\GdipDisposeImage", "ptr", big)
    DllCall("gdiplus\GdipDisposeImage", "ptr", pic)
    try
        return OCR.NormalizeCoordinates(OCR.FromBitmap(hbm, {lang: OcrLang()}), scale, x, y)
    finally
        DllCall("DeleteObject", "ptr", hbm)
}

class Scan {
    lines := []   ; per OCR line: an Array of {n (normalised text), x, y, w, h} in game pixels
    ox := 0
    oy := 0
    gw := 0
    gh := 0
    text := ""

    static Screen(box := [0, 0, 1, 1], scale := 1) {
        g := GameRect()
        scale := Max(scale, ScanScale(g.w, g.h))
        x := g.x + Round(box[1] * g.w)
        y := g.y + Round(box[2] * g.h)
        w := Round((box[3] - box[1]) * g.w)
        h := Round((box[4] - box[2]) * g.h)
        if scale = 1
            return Scan(OCR.FromRect(x, y, w, h, {lang: OcrLang()}), g.x, g.y, g.w, g.h)
        Gdip()
        shot := OCR.CreateHBitmap(x, y, w, h)
        DllCall("gdiplus\GdipCreateBitmapFromHBITMAP", "ptr", shot, "ptr", 0, "ptr*", &pic := 0)
        return Scan(ReadEnlarged(pic, w, h, scale, x, y), g.x, g.y, g.w, g.h)
    }

    static Look(box := [0, 0, 1, 1]) {   ; for looking again and again: about 1920 wide, every second look is enlarged. Plain is three times as fast, but some labels are only read enlarged (1920x1200: 13 missed plain, 0 at 2x)
        static n := 0
        w := GameRect().w
        return this.Screen(box, w >= 1700 && w < 2300 && Mod(++n, 2) = 0 ? 2 : 1)
    }

    static File(path, gw := 2880, gh := 1800, scale := 0) {   ; a screenshot, read as a game of this size would be
        scale := scale || ScanScale(gw, gh)
        if scale = 1
            return Scan(OCR.FromFile(path, {lang: OcrLang()}), 0, 0, gw, gh)
        Gdip()
        DllCall("gdiplus\GdipCreateBitmapFromFile", "wstr", path, "ptr*", &pic := 0)
        return Scan(ReadEnlarged(pic, gw, gh, scale, 0, 0), 0, 0, gw, gh)
    }

    __New(res, ox, oy, gw, gh) {
        this.ox := ox, this.oy := oy, this.gw := gw, this.gh := gh
        this.text := res.Text
        for line in res.Lines {
            ws := []
            for wd in line.Words {
                n := Norm(wd.Text)
                if n != ""
                    ws.Push({n: n, r: wd.Text, x: wd.x - ox, y: wd.y - oy, w: wd.w, h: wd.h})
            }
            if ws.Length
                this.lines.Push(ws)
        }
    }

    ; The first place where the words of `phrase` stand in a row (whole words, any case) and whose centre is inside region.
    Find(phrase, region := [0, 0, 1, 1]) {
        toks := []
        for t in StrSplit(phrase, " ")
            toks.Push(Norm(t))
        n := toks.Length
        for ws in this.lines {
            Loop ws.Length - n + 1 {
                i := A_Index
                ok := true
                for j, t in toks {
                    if ws[i + j - 1].n != t {
                        ok := false
                        break
                    }
                }
                if !ok
                    continue
                x1 := ws[i].x, y1 := ws[i].y, x2 := x1, y2 := y1
                Loop n {
                    wd := ws[i + A_Index - 1]
                    x1 := Min(x1, wd.x), y1 := Min(y1, wd.y)
                    x2 := Max(x2, wd.x + wd.w), y2 := Max(y2, wd.y + wd.h)
                }
                cx := (x1 + x2) // 2, cy := (y1 + y2) // 2
                if cx >= region[1] * this.gw && cx <= region[3] * this.gw && cy >= region[2] * this.gh && cy <= region[4] * this.gh
                    return {x: x1, y: y1, w: x2 - x1, h: y2 - y1, cx: cx, cy: cy}
            }
        }
        return ""
    }

    ; The first single word whose raw text matches the regex (e.g. "^\d{1,3}%$" for a health percentage), centre inside region.
    FindRaw(regex, region := [0, 0, 1, 1]) {
        for ws in this.lines {
            for wd in ws {
                if !RegExMatch(wd.r, regex)
                    continue
                cx := wd.x + wd.w // 2, cy := wd.y + wd.h // 2
                if cx >= region[1] * this.gw && cx <= region[3] * this.gw && cy >= region[2] * this.gh && cy <= region[4] * this.gh
                    return {x: wd.x, y: wd.y, w: wd.w, h: wd.h, cx: cx, cy: cy}
            }
        }
        return ""
    }

    Pt(hit) => {x: this.ox + hit.cx, y: this.oy + hit.cy}   ; a hit -> screen pixels
}

; ---------------------------------------------------------------------------------------------- input
; In "dry" / "move" mode nothing is pressed or clicked: the script ends at its first action (see NotLive in raids.ahk).

KeyDown(k) {
    global gHeldKeys
    gHeldKeys[k] := true
    if gMode = "live"
        Send("{" k " down}")
}

KeyUp(k) {
    global gHeldKeys
    if gHeldKeys.Has(k) {
        gHeldKeys.Delete(k)
        if gMode = "live"
            Send("{" k " up}")
    }
}

TapKey(k, ms := 60) {
    KeyDown(k)
    Sleep(ms)
    KeyUp(k)
}

AttackDown() {
    global gLeftHeld
    if !gLeftHeld {
        gLeftHeld := true
        if gMode = "live"
            Click("down")
    }
}

AttackUp() {
    global gLeftHeld
    if gLeftHeld {
        gLeftHeld := false
        if gMode = "live"
            Click("up")
    }
}

ReleaseAll() {  ; always safe to call (pause, quit, error, focus lost)
    AttackUp()
    keys := []
    for k in gHeldKeys
        keys.Push(k)
    for k in keys
        KeyUp(k)
}

CAM_KEY_DEG_PER_S := 120   ; Roblox's own camera turn rate on the Left/Right arrow keys: measured on the compass (250 ms = 30 degrees, 500 ms = 61); the camera sensitivity does not change it (tested 2026-12-16 at 0.2, 0.52 and 1.0)

TurnDeg(deg) {   ; turn the camera `deg` degrees clockwise by holding the Right (Left) arrow
    if gMode != "live"
        return
    k := deg >= 0 ? "Right" : "Left"
    DllCall("winmm\timeBeginPeriod", "uint", 1)   ; Sleep ticks of 1 ms instead of 15 (15 ms = 1.8 degrees)
    try {
        Send("{" k " down}")
        Sleep(Round(Abs(deg) / CAM_KEY_DEG_PER_S * 1000))
    } finally {
        Send("{" k " up}")
        DllCall("winmm\timeEndPeriod", "uint", 1)
    }
}

CompassHeading() {   ; the compass strip at the top: where the camera looks, in compass degrees (falls when the camera turns right), "" if no diagonal label (NE NW SE SW) is readable (the one-letter labels are not read by OCR; the read is flaky: several enlargements are tried). Only logged (boss.ahk TurnCamera): the strip's px per degree (2.97 at 1920 wide) only needs to be about right; two labels in view measure it
    bearing := Map("ne", 45, "nw", -45, "sw", -135, "se", 135)
    pts := []
    for sc in [3, 2, 4, 2.5] {
        s := Scan.Screen([0.30, 0.012, 0.70, 0.075], sc)
        for row in s.lines
            for wd in row
                if bearing.Has(wd.n)
                    pts.Push({b: bearing[wd.n], x: wd.x + wd.w / 2})
        if pts.Length
            break
    }
    if !pts.Length
        return ""
    k := 2.97 * s.gw / 1920
    if pts.Length >= 2 && Abs(pts[1].b - pts[2].b) = 90 && Abs(pts[1].x - pts[2].x) / 90 > 1.5 && Abs(pts[1].x - pts[2].x) / 90 < 8
        k := Abs(pts[1].x - pts[2].x) / 90
    best := pts[1]
    for p in pts
        if Abs(p.x - s.gw / 2) < Abs(best.x - s.gw / 2)
            best := p
    return best.b + (best.x - s.gw / 2) / k
}

RightDragXY(dx, dy) {   ; hold the right mouse button in the middle of the game and move the mouse dx, dy px (down = the camera tilts down)
    dx := Round(dx), dy := Round(dy)   ; (a calibrated px per degree makes these floats, and // below wants integers)
    g := GameRect()
    MouseMove(g.x + g.w // 2, g.y + Round(g.h * 0.42), 0)
    Sleep(50)
    Click("right down")
    Sleep(50)
    try {
        n := Max(1, Max(Abs(dx), Abs(dy)) // 20)
        doneX := 0, doneY := 0
        Loop n {
            tx := Round(dx * A_Index / n), ty := Round(dy * A_Index / n)
            DllCall("mouse_event", "uint", 1, "int", tx - doneX, "int", ty - doneY, "uint", 0, "ptr", 0)   ; a small relative move, as pydirectinput's moveRel
            doneX := tx, doneY := ty
            Sleep(5)
        }
    } finally {
        Sleep(50)
        Click("right up")
    }
}

FindE(region := [0.25, 0.30, 0.75, 0.70]) {   ; the E prompt in a part of the game (the middle; it sits over the door, which can be well left of the character: x 0.35 at 1920x1080 on 2026-12-20, outside the old 0.40-0.60)
    ; AHK's ImageSearch wants EVERY pixel within the tolerance, and the whole prompt (templates/e_prompt.png) never does: its
    ; rounded corners show the scene behind it and the glyph's edges shift by sub-pixels (2% of the pixels differ by up to 117).
    ; So it looks for a 14x18 patch inside the E (white stem + dark box), templates/e_prompt_core.png: cut so that it matches the
    ; three real prompts we have within 40 and nothing on 27 other screenshots (2880x1800: another size needs a new patch).
    ; The UI does not shrink with the width (the prompt box is 75 px at 2880 and 66 px at 1920), so each size has its own patch:
    ; _1080 is cut from a real 1920x1080 fullscreen frame (matches 6 real prompts, nothing on 156 other frames). Another size needs another.
    g := GameRect()
    names := ["e_prompt_core.png", "e_prompt_core_1080.png"]
    if FileExist(A_ScriptDir "\..\templates\e_prompt_core_" g.w ".png")   ; a patch cut for exactly this game width (tools\cut_e_patch.py) goes first
        names.InsertAt(1, "e_prompt_core_" g.w ".png")
    for name in names {
        try {
            if ImageSearch(&x, &y, g.x + Round(region[1] * g.w), g.y + Round(region[2] * g.h), g.x + Round(region[3] * g.w), g.y + Round(region[4] * g.h), "*40 " A_ScriptDir "\..\templates\" name)
                return {x: x, y: y}
        }
    }
    return ""
}

gShiftLock := false            ; is Roblox's shift lock on (-1: not known). Only the raids (turnaim.ahk) ever turn it on

gCost := Map()                 ; ms spent in each part of the fight loop since the boss bar came up (the log says it: a slow look turns past the boss)
Cost(what, since) => gCost[what] := (gCost.Has(what) ? gCost[what] : 0) + A_TickCount - since
CostText(looks) {
    out := ""
    for what, ms in gCost
        out .= " " what " " Round(ms / looks)
    return out
}

ShiftLock(on) {   ; Ctrl switches it. True when it is as asked. While it is on the game holds the mouse in the middle and clicks on menus do nothing
    global gShiftLock
    if on = gShiftLock
        return true
    if gMode != "live" || !WinActive(ROBLOX)
        return false
    ReleaseAll()
    Loop 3 {
        if MouseHeld() = on {
            gShiftLock := on
            return true
        }
        if A_Index < 3 {                             ; (two presses and still not: it is back where it was)
            TapKey("LCtrl", 80)
            Sleep(250)
        }
    }
    gShiftLock := false
    return false
}

MouseHeld() {   ; does the game pull the mouse back to the middle?
    g := GameRect(), cx := g.x + g.w // 2, x := cx + g.w // 8
    MouseMove(x, g.y + g.h // 2, 0)
    Sleep(120)
    MouseGetPos(&now)
    return Abs(now - cx) < Abs(now - x)
}

RealClick(x, y) {  ; as the Python macro's real_click: move on, wiggle so Roblox sees a hover, press and release with a gap
    ShiftLock(false)
    MouseMove(x, y, 0)
    Sleep(50)
    MouseMove(x + 3, y, 0)
    Sleep(30)
    MouseMove(x, y, 0)
    Sleep(60)
    Click("down")
    Sleep(70)
    Click("up")
}
