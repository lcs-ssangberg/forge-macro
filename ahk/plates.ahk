#Requires AutoHotkey v2.0
; Where the enemies are: every enemy has a name plate over its head with a thin health line of one colour (about 140,53,51 in the red arena), and the line
; is wider the nearer the enemy is. Not a script of its own: raids.ahk includes it. Sees the whole arena; an enemy right beside us has its plate above the screen.

PLATE_TOP := 0.025, PLATE_BOTTOM := 0.6    ; the part of the game it looks at (fractions of the height; zoomed out the character stands just below it)
PLATE_NAME := 0.05                         ; the part of the name's row that is white text
PLATE_BAND := 150                          ; an enemy in sight: the next look is only this far above and below it (px at 2880), a quarter of the time (a whole look took 90 ms, in which the camera turns 11 degrees)
PLATE_LEVEL := 0.03                        ; and of the row above it that is orange ("[Lvl. 105]"): the golem's glowing rings had white enough (measured: real ones 0.045 and more, 2026-12-29)
PLATE_MIN_W := 20                          ; px at 2880 wide: a hurt enemy's line is shorter than its plate
PLATE_THIN := 53                           ; a plate is about this many times as wide as its line looks thick (measured at 7 distances, 2026-12-29)

gAbyss := false                             ; a boss floor of the Abyss (raids.ahk --abyss-boss): blue and purple all round
gPlateBits := "", gAspect := 1.6, gTwoBars := false   ; (gTwoBars: there is a second boss bar, to be left out)

Plates(y := -1, left := 0) {   ; y: where the one enemy was a moment ago (as in `y` below), -1 = look everywhere. left: how much of its health one boss has, 0 = not known.
                               ; [{x: -0.5..0.5 of the width from the middle, w: the whole line's width as at 2880, run: what is left of it, y}], the nearest (widest) first
    global gAspect
    g := GameRect(), gAspect := g.w / g.h, s := g.w / 2880, top := Round(PLATE_TOP * g.h), end := Round(PLATE_BOTTOM * g.h)
    if y >= 0
        mid := top + Round(y * s), end := Min(end, mid + Round(PLATE_BAND * s)), top := Max(top, mid - Round(PLATE_BAND * s))
    h := end - top
    from := A_TickCount, bmp := OCR.CreateHBitmap(g.x, g.y + top, g.w, h)
    Cost("picture", from), from := A_TickCount, out := PlatesIn(bmp, g.w, h, top, left, y >= 0), Cost("plates", from)
    return out
}

PlateColour(c) => (r := c >> 16 & 255) > 86 && r < 176 && (gr := c >> 8 & 255) > 36 && gr < 82 && Abs(gr - (c & 255)) < 8 && r - gr > 36   ; (the boss bars have more green than blue)

PlatesIn(bmp, w, h, top := -1, left := 0, band := false) {   ; the same from a picture of that strip, whose first row is row `top` of the game
    global gPlateBits
    static odd := 0, nearBefore := false
    s := w / 2880, bits := Buffer(w * h * 4, 0), head := Buffer(40, 0)
    NumPut("uint", 40, "int", w, "int", -h, "ushort", 1, "ushort", 32, head)
    dc := DllCall("GetDC", "ptr", 0, "ptr")
    DllCall("GetDIBits", "ptr", dc, "ptr", bmp, "uint", 0, "uint", h, "ptr", bits, "ptr", head, "uint", 0)
    DllCall("ReleaseDC", "ptr", 0, "ptr", dc)
    if top < 0
        top := PLATE_TOP * w / gAspect
    gPlateBits := {bits: bits, w: w, h: h, s: s, top: top, band: band}
    low := left > 0 && left < 0.3, stepX := Max(1, Round((low ? Max(6, 70 * left) : Max(18, 50 * left)) * s)), out := [], p := bits.Ptr, skip := s > 0.8 ? 2 : 1, y := odd := skip = 2 && !odd   ; (every other row, the others on the next look: a line is 2-3 rows, but 1 on a small screen)
    while y < h {
        row := p + y * w * 4, x := stepX
        while x < w {
            c := NumGet(row + x * 4, "uint")
            if (c & 0xFF0000) > 0x560000 && (c & 0xFF0000) < 0xB00000 && (c & 0xFF00) > 0x2400 && (c & 0xFF00) < 0x5200 && PlateColour(c) {
                x0 := x, x1 := x
                while x0 > 0 && PlateColour(NumGet(row + (x0 - 1) * 4, "uint"))
                    x0--
                while x1 < w - 1 && PlateColour(NumGet(row + (x1 + 1) * 4, "uint"))
                    x1++
                if x1 - x0 >= (low ? Min(PLATE_MIN_W, 70 * left) : PLATE_MIN_W) * s && !PlateHidden(x0, x1, y + top, s)
                    PlateAdd(out, x0, x1, y, p, w, h, s, low ? left : 0)
                x := x1
            }
            x += stepX
        }
        y += skip
    }
    found := [], near := false
    for q in out {
        if q.w > 180 {                               ; (so near the camera: only when the look before had one too. A glowing ring of the golem gave one for a moment, and it turned away from it)
            near := true
            if !nearBefore
                continue
        }
        i := 1
        while i <= found.Length && found[i].w >= q.w
            i++
        found.InsertAt(i, q)
    }
    nearBefore := near
    return found.Length || left > 0.3 ? found : PlateLevels()   ; (no line to see at more than 30% health: it is not there)
}

LevelColour(c) => (r := c >> 16 & 255) > 95 && (gr := c >> 8 & 255) * 100 > 50 * r && gr * 100 < 80 * r && r - (b := c & 255) > 45 && gr - b > 10

PlateLevels() {   ; the same from the orange "[Lvl. 105]" above the name: a nearly dead enemy has no line left to see (16 s of looking for a boss with 4% left, 2026-12-29)
    static odd := 0
    v := gPlateBits, w := v.w, h := v.h, s := v.s, p := v.bits.Ptr, out := [], done := [], tries := 0, top := v.top, stepX := Max(1, Round(8 * s)), stepY := Max(1, Round(8 * s)), odd := !odd, y := odd ? stepY // 2 : 0   ; (the rows between on the next look)
    while y < h && tries < 8 {
        x := 0
        while x < w {
            c := NumGet(p + (y * w + x) * 4, "uint")
            if (c & 0xFF0000) > 0x5F0000 && (c & 0xFF00) > 0x2F00 && LevelColour(c) && !PlateHidden(x, x, y + top, s) && !(x < 620 * s && y + top > 525 * s && y + top < 620 * s) {   ; (nor in the gold QUESTS strip)
                for q in done
                    if x >= q.x0 && x <= q.x1 && y <= q.y1 {   ; (looked at already)
                        x := q.x1 + stepX
                        continue 2
                    }
                x0 := w, x1 := 0, y0 := h, y1 := 0, n := 0, tries++
                for way in [-1, 1] {                  ; (the letters round it: how large is that text? Up and down to the first empty row: a Giant's name below it has the same colour)
                    yy := way < 0 ? y : y + 1
                    while yy >= 0 && yy < h && Abs(yy - y) < 28 * s {
                        was := n
                        Loop Round(220 * s)
                            if (xx := x - Round(110 * s) + A_Index) >= 0 && xx < w && LevelColour(NumGet(p + (yy * w + xx) * 4, "uint"))
                                x0 := Min(x0, xx), x1 := Max(x1, xx), y0 := Min(y0, yy), y1 := Max(y1, yy), n++
                        if n = was
                            break
                        yy += way
                    }
                }
                long := x1 - x0 + 1, high := y1 - y0 + 1, done.Push({x0: Min(x0, x - 60 * s), x1: Round(Max(x1, x + 60 * s)), y1: y1 + 24 * s})
                if n > 25 * s && long > 2.2 * high && long < 7 * high && high >= 6 * s && high < 28 * s && (!PlateOurs(x0, x1, y0 + top, s) || PlateName(x0, x0 + 1.7 * long, y1 + 0.2 * high, y1 + 1.2 * high) >= PLATE_NAME)
                    wide := (3.25 * long + 11.4 * high) / 2, out.Push({x0: x0, x1: x1, y0: y0, y: Round((y0 + top) / s - PLATE_TOP * 2880 / gAspect), x: (x0 + wide / 2) / w - 0.5, w: Round(wide / s), run: 0})
                x += Round(110 * s)
                if tries >= 8
                    break
            }
            x += stepX
        }
        y += stepY
    }
    return out
}

PlateHidden(x0, x1, y, s) {   ; what is no plate, though it has the colours
    return (x1 > 2380 * s && y < 480 * s)                                    ; the player list
        || (x0 < 620 * s && y > 525 * s && y < 552 * s)                      ; the upper edge of the QUESTS strip
        || (x1 > 830 * s && x0 < 2130 * s && y < (gTwoBars ? 314 : 216) * s) ; the boss bars
}

PlateOurs(x0, x1, y, s) => x1 > 1050 * s && x0 < 1750 * s && y > 820 * s   ; where we stand: red when hit, orange sparks round the head (it kept turning away from the wave 8 boss for 15 s), glowing circles on the ground. A plate there has to show its text

PlateText(c) => (c >> 8 & 255) > 80 && (c & 255) > 70
PlateWhite(c) => (r := c >> 16 & 255, gr := c >> 8 & 255, b := c & 255, Min(r, gr, b) > 120 && Max(r, gr, b) - Min(r, gr, b) < 70)

PlateName(x0, x1, y0, y1, colour := PlateWhite) {   ; is there white text in this part of the picture? (the name, above the line and below the level)
    v := gPlateBits, x0 := Max(0, Round(x0)), x1 := Min(v.w - 1, Round(x1)), y0 := Max(0, Round(y0)), y1 := Min(v.h - 1, Round(y1)), n := all := 0
    while y0 <= y1 {
        x := x0
        while x <= x1
            c := NumGet(v.bits, (y0 * v.w + x) * 4, "uint"), n += colour(c), all++, x++
        y0++
    }
    return all ? n / all : 0
}

PlateAdd(out, x0, x1, y, p, w, h, s, left := 0) {   ; left: that much of the line must be left of it (the only boss, under 30%: a short line, and not every one has the orange level: 13 s lost at a purple "Spatial" Asura, 2026-12-30)
    for q in out                                     ; (a line already found, a row further down)
        if x0 < q.x0 + q.w * s && x1 > q.x0 && y - q.y0 < 18 * s
            return
    mid := (x0 + x1) // 2, up := y, down := y
    while up > 0 && y - up < 20 * s && PlateColour(NumGet(p + ((up - 1) * w + mid) * 4, "uint"))
        up--
    while down < h - 1 && down - y < 20 * s && PlateColour(NumGet(p + ((down + 1) * w + mid) * 4, "uint"))
        down++
    thick := down - up + 1
    short := x1 - x0 < Max(PLATE_MIN_W * s, 6 * thick)
    if thick > 16 * s || short && (!left || x1 - x0 < 1.5 * thick)     ; (a body or a trail, not a line)
        return
    fine := 0                                        ; the thickness to a part of a pixel, from the green in it: the arena has none
    for x in [mid - 2, mid, mid + 2] {
        sum := 0, most := 1, rows := down - up + 5
        back := s > 0.8 ? 0 : ((NumGet(p + (Max(0, up - 2) * w + x) * 4, "uint") >> 8 & 255) + (NumGet(p + (Min(h - 1, down + 2) * w + x) * 4, "uint") >> 8 & 255)) / 2   ; (behind it: on a small screen that made full lines look thick, so hurt and twice as near)
        Loop rows
            if (at := up - 3 + A_Index) >= 0 && at < h
                sum += (gr := Max(0, (NumGet(p + (at * w + x) * 4, "uint") >> 8 & 255) - back)), most := Max(most, gr)
        fine += sum / most / 3, clear := s > 0.8 || most > 18
    }
    if !clear
        return
    whole := PLATE_THIN * fine                       ; (a hurt enemy: the line has shrunk from the right, its thickness has not)
    long := left ? (x1 - x0 + 1) / left : 0
    if long > 60 * s && long > 0.55 * whole && long < 1.8 * whole && PlateName(x0 + 0.55 * long, x0 + long, up - 0.09 * long, up - 0.045 * long, PlateText) >= 0.08   ; (the health number above it)
        whole := long
    else if short
        return
    if x1 - x0 > 0.85 * whole
        whole := x1 - x0
    else {                                           ; the health number above it ends where the plate ends
        end := 0, from := Round(x0 + 0.7 * whole)
        for up2 in [0.06, 0.075, 0.09]
            if (at := Round(up - up2 * whole)) >= 0 {
                x := Min(w - 1, Round(x0 + 1.75 * whole))
                while x > from && ((c := NumGet(p + (at * w + x) * 4, "uint")) >> 8 & 255) < 80
                    x--
                if x > from
                    end := Max(end, x)
            }
        if end
            whole := end - x0
    }
    if (whole > 180 * s || PlateOurs(x0, x0 + whole, up + gPlateBits.top, s)) && (PlateName(x0, x0 + whole, up - 0.13 * whole, up - 0.04 * whole) < PLATE_NAME || PlateName(x0, x0 + 0.6 * whole, up - 0.26 * whole, up - 0.12 * whole, LevelColour) < PLATE_LEVEL)
        return
    if whole > 450 * s                               ; (nobody is that near the camera: a sign on the ground)
        return
    out.Push({x0: x0, x1: x1, y0: up, y: Round((up + gPlateBits.top) / s - PLATE_TOP * 2880 / gAspect), x: (x0 + whole / 2) / w - 0.5, w: Round(whole / s), run: Round((x1 - x0) / s)})
}

OursSeen() {   ; is our own blue or cyan armour in sight, where we always stand? In the picture Plates() took last; "" = not known (a flash, "GO!", or only a part of the picture was taken)
    if !IsObject(gPlateBits) || gPlateBits.band
        return ""
    v := gPlateBits, k := v.w / gAspect / 1800, n := light := all := 0, step := Max(2, Round(4 * k)), y := Round(840 * k - v.top), y1 := Min(v.h - 1, Round(1040 * k - v.top))
    while y < y1 {
        x := Round(v.w / 2 - 130 * k)
        while x < v.w / 2 + 70 * k
            c := NumGet(v.bits, (y * v.w + x) * 4, "uint"), r := c >> 16 & 255, g := c >> 8 & 255, b := c & 255, all++, n += Max(g, b) > 35 && Max(g, b) - r > 12, light += r + g + b > 420, x += step   ; (green too: that is what yellow light makes of it)
        y += step
    }
    return !all || n < 0.006 * all && light > 0.12 * all ? "" : n >= 0.006 * all
}

AbyssGlow(c) => (r := c >> 16 & 255, g := c >> 8 & 255, b := c & 255, b > 190 && g > 170 && b >= g && g - r > 25 && b - g < 60 || r > 135 && b > 150 && g > 70 && r - g > 28 && b - g > 45 && b - r < 75 && r - b < 25)   ; the Spirit Golem (our own sparkles are greener); the crystals of the Galaxite Behemoth (as spikes() in abyss.py)

; Where something glows far away, in the picture Plates() took last: -0.5..0.5 of the width from the middle, "" for nothing. The arena is pure red and black, and
; the wave 8 golem stands beyond the reach of its plate (about 45 studs) and throws green and white shots for up to 15 s (2026-12-29).
; body: also the golem itself, grey in an arena without any green or blue: in sight about 2 s into wave 8, 5 s before the first strike, and it ran past it (2026-12-30).
GolemColour(at, body) => (r := (c := NumGet(at, "uint")) >> 16 & 255, g := c >> 8 & 255, gb := Min(g, c & 255), (gb >= 9 && r < 4 * gb + 8) || (body && g >= 20 && r < Min(110, 3.2 * g)))
Glow(body := false, half := 350) {   ; half: that far to each side of the middle it is ourselves (px at 2880): zoomed in our grey wings reach further (it chased its own wing for 20 s, and once to the edge: 8 minutes, 2026-12-30)
    if !IsObject(gPlateBits) || gPlateBits.band
        return ""
    v := gPlateBits, s := v.s, step := Max(2, Round(8 * s)), bins := [], p := v.bits.Ptr, long := Round(64 * s)
    Loop v.w // long + 1
        bins.Push(0)
    y := Round(0.17 * 1800 * s - PLATE_TOP * 1800 * s), y1 := Min(v.h - 1, Round((0.39 - PLATE_TOP) * 1800 * s)), quests := Round((0.24 - PLATE_TOP) * 1800 * s)
    while y < y1 {
        x := y > quests ? Round(0.225 * v.w) : Round(0.02 * v.w)     ; (the QUESTS strip on the left)
        while x < v.w {
            c := NumGet(p + (y * v.w + x) * 4, "uint")
            if gAbyss ? AbyssGlow(c) : (c & 0xFF00) > 0x8200
                bins[x // long + 1] += 1
            x += step
        }
        y += step
    }
    body := body && !gAbyss                           ; (everything there is blue: the sky would count)
    y := body ? Round((560 - PLATE_TOP * 1800) * s) : v.h, y1 := gAbyss ? 0 : Min(v.h - step, Round((1010 - PLATE_TOP * 1800) * s)), side := Round(130 * s), all := 0   ; (the edges of the screen freeze over)
    while y < y1 {
        x := y < (640 - PLATE_TOP * 1800) * s ? Round(0.225 * v.w) : side
        while x < v.w - side {
            at := p + (y * v.w + x) * 4
            if GolemColour(at, body) && GolemColour(at - 4 * step, body) && GolemColour(at + 4 * step, body) && GolemColour(at - 4 * step * v.w, body) && GolemColour(at + 4 * step * v.w, body)   ; (with its neighbours: the speckles of a dark wall drew it 15 s the wrong way, 2026-12-31. Or a gold one, far and dim, without blue: 24 s until the first hit, 2026-12-30. Brighter: the orange blocks of our own skill)
                bins[x // long + 1] += 1, all++
            x += step
            if x > (1400 - half) * s && x < (1400 + half) * s           ; (ourselves, and "GO!")
                x := Round((1400 + half) * s)
        }
        y += step
    }
    if all > 5000                                    ; (a flash over the whole picture)
        return ""
    if body                                           ; its beam runs from us to beyond the edge of the screen: there, not to the bright middle of the beam (14 s of running the wrong way, 2026-12-30)
        for from in [1, -1] {
            i := from > 0 ? Round((1464 + half) * s) // long + 1 : Round((1336 - half) * s) // long + 1, last := (from > 0 ? v.w - side : side) // long + 1, gaps := 0
            Loop Abs(last - i)
                gaps += bins[i] < 2, i += from
            if gaps < 2
                return from * 0.5
        }
    top := 0, at := 0
    for i, n in bins {
        three := n + (i > 1 ? bins[i - 1] : 0) + (i < bins.Length ? bins[i + 1] : 0)
        if three > top
            top := three, at := i
    }
    return top < 8 ? "" : (at - 0.5) * long / v.w - 0.5
}
