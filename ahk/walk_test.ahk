#Requires AutoHotkey v2.0
#SingleInstance Force
#Include helper.ahk
; F10: walk to the nearest rock, then stop. F10 again or F8 stops at once. Holds W/A/S/D only;
; no mining, no clicking. The helper picks the keys with the macro's own boss-arena / brick-floor
; safety (see "step" in docs/protocol.md). Every key is let go when the walk ends, on any error
; or timeout, and when this script exits.
; Try it first standing a short way from a rock, far from the boss arena.

PYTHON := "python"                   ; change if python isn't on PATH
MAX_MS := 20000                      ; give up after this long
TICK_MS := 120                       ; how often the keys are re-decided

h := VisionHelper(PYTHON, A_ScriptDir "\..\vision_helper.py", A_ScriptDir "\..")
held := Map()                        ; "w" -> true while that key is down
walking := false
startTick := 0
OnExit(Quit)
ToolTip "starting the vision helper..."
Tip(h.WaitReady() ? "helper ready - in Roblox, press F10 to walk to the nearest rock" : "the helper didn't start (see %LOCALAPPDATA%\ForgeMacro\vision_helper.log)")

F10:: walking ? StopWalk("stopped") : StartWalk()
F8:: StopWalk("stopped")

StartWalk() {
    global walking, startTick
    walking := true
    startTick := A_TickCount
    SetTimer(Tick, TICK_MS)
    Tick()
}

Tick() {
    if A_TickCount - startTick > MAX_MS
        return StopWalk("gave up after " MAX_MS // 1000 " s")
    msg := h.Request("step", "", 2000)
    if msg = ""
        return StopWalk("the helper didn't answer")
    if err := VisionHelper.Get(msg, "error")
        return StopWalk(err = "roblox_not_in_front" ? "Roblox isn't in front" : "error: " err)
    if VisionHelper.Get(msg, "arrived") = "true"
        return StopWalk("arrived")
    want := ""
    if RegExMatch(msg, '"keys":\s*\[([^\]]*)\]', &m)
        want := m[1]
    if want = "" && VisionHelper.Get(msg, "x") = ""
        return StopWalk("no rock in view")
    for k in ["w", "a", "s", "d"]
        SetKey(k, InStr(want, '"' k '"') > 0)
    ToolTip("walking: " (want = "" ? "(held back by the safety)" : StrReplace(StrReplace(want, '"'), ",", " ")))
}

SetKey(k, down) {
    if down && !held.Has(k) {
        SendInput "{" k " down}"
        held[k] := true
    } else if !down && held.Has(k) {
        SendInput "{" k " up}"
        held.Delete(k)
    }
}

StopWalk(why) {
    global walking
    SetTimer(Tick, 0)
    for k in ["w", "a", "s", "d"]
        SetKey(k, false)
    if walking
        Tip(why)
    walking := false
}

Quit(*) {
    StopWalk("")
    h.Close()
}

Tip(text) {
    ToolTip(text)
    SetTimer(() => ToolTip(), -3000)
}
