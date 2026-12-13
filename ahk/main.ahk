#Requires AutoHotkey v2.0
#SingleInstance Force
#Include proc.ahk
; The launcher. Farming (walking, mining, the ore hunt) is the Python macro, forge_topdown.py, exactly as
; it runs from a terminal; this window starts it with --launcher and talks to it the way launcher.pyw does:
; a line "toggle" = the run/pause key, "quit" = the quit key. What it prints is shown here.
;
; No F6 / F8 hotkeys in this script: the Python macro binds them itself (they work in Roblox as always), and
; a second binding here would toggle twice. Quitting is polite (lets go of every key, saves the stats): "quit",
; then up to 20 s of waiting, and only then a hard end. Closing this window while it runs asks first.

PYTHON := "python"                   ; change if python isn't on PATH
GRACE_MS := 20000                    ; how long a quit may take before it is ended (as launcher.pyw)
ROOT := A_ScriptDir "\.."

MODES := [
    ["Ore hunt", "--ore-hunt", "Yellow rocks are mined to half health and finished only when a wanted ore shows on them. Grey rocks are mined as usual."],
    ["Mine everything", "--all", "Mines every rock, yellow Eclipse rocks first, and sells when full."],
    ["Moon rocks only", "--moon-only", "Mines only the grey Moon rocks and leaves the yellow ones for you."],
    ["Mine + record ores", "--all --record-ores", "Mines everything and saves close-ups of every yellow rock (for checking the ore colours)."],
]

proc := ""                           ; the ProcPipe while the macro runs
state := "stopped"                   ; stopped | paused | running | stopping
stopDeadline := 0
closing := false

keyToggle := HotkeyName("toggle", "F6")
keyQuit := HotkeyName("quit", "F8")

g := Gui(, "Forge macro")
g.SetFont("s10")
g.AddText(, "Mode")
modeBox := g.AddDropDownList("w260 Choose1", ModeNames())   ; Choose1 = Ore hunt: the main mode
hint := g.AddText("w640 h40", MODES[1][3])
modeBox.OnEvent("Change", (*) => hint.Text := MODES[modeBox.Value][3])
bStart := g.AddButton("w110 Section", "Start")
bPause := g.AddButton("x+8 w170", "Run / Pause  (" keyToggle ")")
bStop := g.AddButton("x+8 w110", "Stop  (" keyQuit ")")
bRoblox := g.AddButton("x+8 w130", "Roblox to front")
bLogs := g.AddButton("x+8 w110", "Open logs")
status := g.AddText("xm w640 h40", "")
g.SetFont("s9", "Consolas")
out := g.AddEdit("xm w640 r18 ReadOnly -Wrap +VScroll")
bStart.OnEvent("Click", (*) => Start())
bPause.OnEvent("Click", (*) => Toggle())
bStop.OnEvent("Click", (*) => Stop())
bRoblox.OnEvent("Click", (*) => RobloxToFront())
bLogs.OnEvent("Click", (*) => Run('"' EnvGet("LOCALAPPDATA") '\ForgeMacro"'))
g.OnEvent("Close", OnClose)
OnExit(Quit)
SetState("stopped")
g.Show()
SetTimer(Tick, 100)

ModeNames() {
    names := []
    for m in MODES
        names.Push(m[1])
    return names
}

HotkeyName(which, default) {  ; the key names in config.json (hotkeys section), only for the button labels
    try {
        if RegExMatch(FileRead(ROOT "\config.json"), '"' which '"\s*:\s*"(\w+)"', &m)
            return StrUpper(m[1])
    }
    return default
}

Start() {
    global proc
    if proc
        return
    mode := MODES[modeBox.Value]
    EnvSet("PYTHONIOENCODING", "utf-8")
    EnvSet("PYTHONUNBUFFERED", "1")
    cmd := Format('"{1}" -u forge_topdown.py {2} --launcher', PYTHON, mode[2])
    Say("[launcher] " mode[1] "  (" FormatTime(, "HH:mm:ss") ")")
    try
        proc := ProcPipe(cmd, ROOT)
    catch as e {
        Say("[launcher] couldn't start it: " e.Message)
        return
    }
    SetState("paused")  ; it starts paused: Run / Pause (or the key in Roblox) sets it going
}

Toggle() {
    if proc && (state = "paused" || state = "running") {
        proc.Send("toggle")
        if state = "paused"
            SetTimer(RobloxToFront, -150)
    }
}

Stop() {
    global stopDeadline
    if proc && state != "stopping" {
        proc.Send("quit")
        stopDeadline := A_TickCount + GRACE_MS
        SetState("stopping")
    }
}

Tick() {  ; read what the macro prints (always: a full pipe would freeze it mid-walk) and follow its state
    global proc
    if !proc
        return
    proc.Poll()
    for line in proc.Lines() {
        Say(line)
        if InStr(line, "[macro] RUNNING")
            SetState("running")
        else if InStr(line, "[macro] PAUSED")
            SetState("paused")
        else if InStr(line, "[macro] quitting")
            SetState("stopping")
    }
    if state = "stopping" && A_TickCount > stopDeadline && proc.Alive() {
        Say("[launcher] it didn't stop in " GRACE_MS // 1000 " s - ending it")
        proc.Terminate()
    }
    if !proc.Alive() {
        proc.Poll()
        for line in proc.Lines()
            Say(line)
        Say("[launcher] finished")
        proc.CloseHandles()
        proc := ""
        SetState("stopped")
        if closing
            ExitApp
    }
}

SetState(s) {
    global state
    state := s
    titles := Map(
        "stopped", "Not running. Pick a mode and press Start. It starts paused: then press Run / Pause (or " keyToggle " in Roblox). Roblox must stay in front while it runs.",
        "paused", "Paused. Press Run / Pause (or " keyToggle " in Roblox) to go. Roblox is brought to the front for you.",
        "running", "Running. Keep Roblox in front. " keyToggle " pauses, " keyQuit " quits.",
        "stopping", "Stopping... letting go of the keys and saving the stats.")
    status.Text := titles[s]
    busy := s != "stopped"
    bStart.Enabled := !busy
    modeBox.Enabled := !busy
    bPause.Enabled := s = "paused" || s = "running"
    bStop.Enabled := busy && s != "stopping"
}

Say(text) {  ; append a line to the output box, keeping it from growing without end
    if SendMessage(0xE, 0, 0, out) > 25000                ; WM_GETTEXTLENGTH
        out.Value := ""
    SendMessage(0xB1, -1, -1, out)                        ; EM_SETSEL: the end
    line := text "`r`n"
    SendMessage(0xC2, 0, StrPtr(line), out)               ; EM_REPLACESEL
    SendMessage(0x115, 7, 0, out)                         ; WM_VSCROLL, SB_BOTTOM
}

RobloxToFront() {
    if WinExist("ahk_exe RobloxPlayerBeta.exe")
        WinActivate
}

OnClose(*) {
    global closing
    if !proc
        ExitApp
    if MsgBox("Something is still running. Stop it and close?", "Forge macro", "YesNo Icon?") != "Yes"
        return true  ; stay open
    closing := true
    Stop()
    return true     ; ...and close when it has stopped (Tick)
}

Quit(*) {  ; however this script ends: ask the macro to stop, wait, and only then end it
    global proc
    if !proc
        return
    if proc.Alive() {
        proc.Send("quit")
        end := A_TickCount + GRACE_MS
        while proc.Alive() && A_TickCount < end {
            proc.Poll()  ; (keep its output flowing while it stops)
            proc.Lines()
            Sleep 50
        }
        proc.Terminate()
    }
    proc.CloseHandles()
    proc := ""
}
