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

class Scan {
    lines := []   ; per OCR line: an Array of {n (normalised text), x, y, w, h} in game pixels
    ox := 0
    oy := 0
    gw := 0
    gh := 0
    text := ""

    static Screen(box := [0, 0, 1, 1], scale := 1) {
        g := GameRect()
        x := g.x + Round(box[1] * g.w)
        y := g.y + Round(box[2] * g.h)
        w := Round((box[3] - box[1]) * g.w)
        h := Round((box[4] - box[2]) * g.h)
        return Scan(OCR.FromRect(x, y, w, h, {scale: scale}), g.x, g.y, g.w, g.h)
    }

    static File(path, gw := 2880, gh := 1800, scale := 1) => Scan(OCR.FromFile(path, {scale: scale}), 0, 0, gw, gh)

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

CAM_KEY_DEG_PER_S := 120   ; Roblox's own camera turn rate on the Left/Right arrow keys: measured on the compass 2026-12-15 (250 ms = 30 degrees, 500 ms = 61), the same for every mouse sensitivity, DPI and screen size

TurnDeg(deg) {   ; turn the camera `deg` degrees clockwise (negative: counter-clockwise) by holding the Right (Left) arrow
    k := deg >= 0 ? "Right" : "Left"
    DllCall("winmm\timeBeginPeriod", "uint", 1)   ; Sleep ticks of 1 ms instead of 15: a 15 ms error is 1.8 degrees
    try {
        Send("{" k " down}")
        Sleep(Round(Abs(deg) / CAM_KEY_DEG_PER_S * 1000))
    } finally {
        Send("{" k " up}")
        DllCall("winmm\timeEndPeriod", "uint", 1)
    }
}

COMPASS_K := 2.97   ; compass strip px per degree at 1920 wide (the labels 45 degrees apart are 134 px apart); the strip does NOT scale with the width, so two labels in view re-measure it

CompassHeading() {   ; the compass strip at the top: where the camera looks, in degrees (a number that FALLS when the camera turns right, rises when it turns left), or "" if no diagonal label (NE NW SE SW) is readable. The one-letter labels (N E S W) are not read by OCR, even enlarged
    bearing := Map("ne", 45, "nw", -45, "sw", -135, "se", 135)
    pts := []
    for sc in [3, 2, 4, 2.5] {   ; (the OCR reads a label at one enlargement and misses it at another: take the first scale that finds one)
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
    k := COMPASS_K * s.gw / 1920
    if pts.Length >= 2 && Abs(pts[1].b - pts[2].b) = 90 && Abs(pts[1].x - pts[2].x) / 90 > 1.5 && Abs(pts[1].x - pts[2].x) / 90 < 8
        k := Abs(pts[1].x - pts[2].x) / 90
    best := pts[1]
    for p in pts
        if Abs(p.x - s.gw / 2) < Abs(best.x - s.gw / 2)
            best := p
    return best.b + (best.x - s.gw / 2) / k
}

TurnToHeading(target, tol := 1.5) {   ; turn the camera until the compass reads `target` degrees (a few tries, each reads, turns the missing angle by the arrow keys, reads again). false when the compass can't be read
    misses := 0, turned := false
    Loop 6 {
        h := CompassHeading()
        if h = "" {
            if ++misses >= 2
                return turned   ; (never read: false, the caller turns by a fixed amount. Read once and turned, then unreadable: trust the turn, a second fixed turn on top of it would double it)
            Sleep(300)
            continue
        }
        misses := 0
        d := Mod(h - target + 540, 360) - 180   ; > 0: the camera is too far left: turn right by d
        Log("camera heading " Round(h, 1) ", target " target ": " (Abs(d) <= tol ? "there" : "turning " Round(d, 1) " degrees right"))
        if Abs(d) <= tol
            return true
        TurnDeg(d), turned := true
        Sleep(400)
    }
    return true
}

RightDrag(dx) => RightDragXY(dx, 0)   ; sideways: turns the camera (dx > 0 = clockwise from above)

RightDragXY(dx, dy) {   ; hold the right mouse button in the middle of the game and move the mouse dx, dy px (down = the camera tilts down)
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

FindE(region := [0.40, 0.30, 0.60, 0.55]) {   ; the E prompt in a part of the game (the middle, over the character)
    ; AHK's ImageSearch wants EVERY pixel within the tolerance, and the whole prompt (templates/e_prompt.png) never does: its
    ; rounded corners show the scene behind it and the glyph's edges shift by sub-pixels (2% of the pixels differ by up to 117).
    ; So it looks for a 14x18 patch inside the E (white stem + dark box), templates/e_prompt_core.png: cut so that it matches the
    ; three real prompts we have within 40 and nothing on 27 other screenshots (2880x1800: another size needs a new patch).
    ; The UI does not shrink with the width (the prompt box is 75 px at 2880 and 66 px at 1920), so each size has its own patch:
    ; _1080 is cut from a real 1920x1080 fullscreen frame (matches 6 real prompts, nothing on 156 other frames). Another size needs another.
    g := GameRect()
    for name in ["e_prompt_core.png", "e_prompt_core_1080.png"] {
        try {
            if ImageSearch(&x, &y, g.x + Round(region[1] * g.w), g.y + Round(region[2] * g.h), g.x + Round(region[3] * g.w), g.y + Round(region[4] * g.h), "*40 " A_ScriptDir "\..\templates\" name)
                return {x: x, y: y}
        }
    }
    return ""
}

RealClick(x, y) {  ; as the Python macro's real_click: move on, wiggle so Roblox sees a hover, press and release with a gap
    MouseMove(x, y, 0)
    Sleep(50)
    MouseMove(x + 3, y, 0)
    Sleep(30)
    MouseMove(x, y, 0)
    Sleep(120)
    Click("down")
    Sleep(70)
    Click("up")
}
