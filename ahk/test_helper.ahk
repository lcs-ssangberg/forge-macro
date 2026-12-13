#Requires AutoHotkey v2.0
#SingleInstance Force
#Include helper.ahk
; Starts vision_helper.py (hidden). F9: the nearest rock, in a ToolTip at that rock. Ctrl+F9: the
; character's spot, the 5 nearest rocks and how far the boss arena / brick floor are.
; Presses and clicks nothing. See docs/protocol.md.

PYTHON := "python"                   ; change if python isn't on PATH
; DllCall("SetThreadDpiAwarenessContext", "ptr", -4, "ptr")  ; uncomment if the ToolTip is offset (per-monitor DPI, like the helper)

CoordMode "ToolTip", "Screen"
ToolTip "starting the vision helper..."
h := VisionHelper(PYTHON, A_ScriptDir "\..\vision_helper.py", A_ScriptDir "\..")
OnExit((*) => h.Close())
Tip(h.WaitReady() ? "helper ready - click into Roblox and press F9" : "the helper didn't start (see %LOCALAPPDATA%\ForgeMacro\vision_helper.log)")

F9:: {
    msg := h.Request("nearest_rock")
    if msg = ""
        Tip("no answer from the helper")
    else if err := VisionHelper.Get(msg, "error")
        Tip("no answer: " err)
    else if (x := VisionHelper.Get(msg, "x")) != ""
        Tip(VisionHelper.Get(msg, "kind") " rock, " VisionHelper.Get(msg, "distance") " px away", x, VisionHelper.Get(msg, "y"))
    else
        Tip("no rock seen" (VisionHelper.Get(msg, "field") = "false" ? " (not on the rock field)" : ""))
}

^F9:: {
    me := h.Request("player"), list := h.Request("rocks", ',"n":5')
    if me = "" || list = ""
        return Tip("no answer from the helper")
    if err := VisionHelper.Get(me, "error")
        return Tip("no answer: " err)
    text := "character at " VisionHelper.Get(me, "x") "," VisionHelper.Get(me, "y") " (touching = " VisionHelper.Get(me, "touch_px") " px)`n"
    pos := 1
    while pos := RegExMatch(list, '"x":\s*(-?\d+),\s*"y":\s*(-?\d+),\s*"kind":\s*"(\w+)",\s*"distance":\s*([\d.]+)', &m, pos) {
        text .= m[3] " rock at " m[1] "," m[2] ", " m[4] " px`n"
        pos += m.Len
    }
    text .= "boss arena: " Dist(VisionHelper.Get(list, "arena")) ", brick floor: " Dist(VisionHelper.Get(list, "brick"))
    Tip(text)
}

Dist(v) => v = "null" ? "not in view" : v " px"

Tip(text, x?, y?) {
    ToolTip(text, x?, y?)
    SetTimer(() => ToolTip(), -4000)
}
