#Requires AutoHotkey v2.0
#SingleInstance Force
; Step 1 test: starts vision_helper.py, and on F9 asks it for the nearest rock and shows the
; answer in a ToolTip at that rock. Presses and clicks nothing. See docs/protocol.md.
; Limits (fine for a test): ReadLine blocks, so a hung helper freezes this script; and Exec opens
; a console window for Python.

PYTHON := "python"                   ; change if python isn't on PATH
; DllCall("SetThreadDpiAwarenessContext", "ptr", -4, "ptr")  ; uncomment if the ToolTip is offset (per-monitor DPI, like the helper)

CoordMode "ToolTip", "Screen"
SetWorkingDir A_ScriptDir "\.."
nextId := 0
ToolTip "starting the vision helper..."
proc := ComObject("WScript.Shell").Exec(Format('"{1}" -u "{2}\vision_helper.py"', PYTHON, A_WorkingDir))
OnExit(Cleanup)

ReadMsg() {  ; the next protocol line (anything not starting with "{" is stray output: skipped)
    while !proc.StdOut.AtEndOfStream {
        line := proc.StdOut.ReadLine()
        if SubStr(line, 1, 1) = "{"
            return line
    }
    throw Error("the vision helper stopped (see %LOCALAPPDATA%\ForgeMacro\vision_helper.log)")
}

msg := ReadMsg()
if InStr(msg, '"ready"')
    Tip("helper ready - click into Roblox and press F9")
else {
    Tip("helper failed: " msg)
    return
}

F9:: {
    global nextId
    nextId += 1
    proc.StdIn.WriteLine('{"id":' nextId ',"cmd":"nearest_rock"}')
    msg := ReadMsg()
    if RegExMatch(msg, '"x":\s*(-?\d+),\s*"y":\s*(-?\d+),\s*"kind":\s*"(\w+)",\s*"distance":\s*([\d.]+)', &m)
        Tip(m[3] " rock, " m[4] " px away", m[1], m[2])
    else if RegExMatch(msg, '"error":\s*"(\w+)"', &e)
        Tip("no answer: " e[1])
    else
        Tip("no rock seen (" msg ")")
}

Tip(text, x?, y?) {
    ToolTip(text, x?, y?)
    SetTimer(() => ToolTip(), -3000)
}

Cleanup(*) {
    try proc.StdIn.WriteLine('{"id":0,"cmd":"quit"}')
    Sleep 300
    try if proc.Status = 0
        proc.Terminate()
}
