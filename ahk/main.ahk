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
CONFIG := EnvGet("FORGE_CONFIG") || ROOT "\config.json"   ; (FORGE_CONFIG: only for testing against a scratch copy)

MODES := [
    ["Mining: ore hunt", "--ore-hunt", "MINING. Yellow rocks are mined to half health and finished only when a wanted ore shows on them. Grey rocks are mined as usual. Press Start, then Run / Pause."],
    ["Mining: everything", "--all", "MINING. Mines every rock, yellow Eclipse rocks first, and sells when full. Press Start, then Run / Pause."],
    ["Mining: moon rocks only", "--moon-only", "MINING. Mines only the grey Moon rocks and leaves the yellow ones for you. Press Start, then Run / Pause."],
    ["Mining: record ores", "--all --record-ores", "MINING. Mines everything and saves close-ups of every yellow rock (for checking the ore colours). Press Start, then Run / Pause."],
    ["Raids: boss + 4 raids + sell", "(raids)", "RAIDS. Kills the boss, plays 4 raids, sells, and does it again. Turn on Shift Lock Switch in Roblox's own settings: it aims with it. Before you press Start: be in the game on the island with Roblox in FULLSCREEN (F11). Then leave the mouse and keyboard alone. It starts by itself: Stop (or F8) ends it."],
    ["Raids, new: wait for the crowd", "(raids-gather)", "RAIDS as above, still being tested: in waves 1 to 7 it waits until the enemies are around you, then hits them all at once. For a weapon with Fireatacckite (Supernova)."],
    ["Raids with the old aiming", "(raids-old)", "RAIDS as above, with the way of aiming from before: it faces one side after the other, without shift lock, and uses one skill."],
]

; (name, what to run, what it does, brings Roblox forward) - as launcher.pyw's tools
TOOLS := [
    ["Test selling", "forge_topdown.py --test-sell", "One selling trip from where you stand, the way the settings say (gamepass or walking).", true],
    ["Test selling at Greedy Cey", "forge_topdown.py --test-sell --walk", "One selling trip walking to Greedy Cey, even if you have the gamepass.", true],
    ["Test what it sees", "forge_topdown.py --test", "Only watches (no keys or clicks) and saves topdown_debug.png every second. Stop when done.", true],
    ["Teach the break sound", "forge_topdown.py --learn-break", "Records while you mine a rock until it breaks, to learn the sound of a rock breaking.", true],
    ["Set up phone messages", "forge_topdown.py --setup-phone", "Makes a private ntfy topic and sends a test message. Follow what it prints.", false],
]

; (section.key, what it is, kind, default): the same list as launcher.pyw's Settings tab. The values are read and
; written by launcher.pyw (--get-config / --set-config): this script never edits config.json itself.
SETTINGS := [
    ["topdown_sell.method", "How to sell", "method", "walk"],
    ["topdown_sell.stash_fallback_walk", "If selling through the stash fails, walk to Greedy Cey instead", "bool", "true"],
    ["topdown.hunt_aidaite", "Ore hunt: finish rocks with Aidaite", "bool", "true"],
    ["topdown.hunt_fireatackkite", "Ore hunt: finish rocks with Fireatackkite", "bool", "true"],
    ["topdown.hunt_ghost", "Ore hunt: finish rocks with Ewalkerite (zooms in on white ores to check)", "bool", "true"],
    ["topdown.hunt_other", "Ore hunt: finish rocks with any other violet/pink ore (Invertite...)", "bool", "true"],
    ["topdown.notify_kept", "Phone message when the ore hunt keeps a rock (needs phone messages set up)", "bool", "true"],
    ["topdown.use_map", "Use the rock-spot map (ignore things that aren't where rocks grow)", "bool", "true"],
    ["topdown.sprint", "Sprint (hold Shift) on long walks", "bool", "false"],
    ["topdown.stats_every_min", "Print the stats every ... minutes (1-240)", "int", "10"],
    ["hotkeys.toggle", "Run / pause key", "key", "f6"],
    ["hotkeys.quit", "Quit key", "key", "f8"],
]

proc := ""                           ; the ProcPipe while the macro (or a tool) runs
job := ""                            ; macro | tool | logs | update
jobLabel := ""
zipPath := ""
jobButtons := []                     ; the buttons (in the Tools window) that start a job: off while one runs
toolsGui := ""
settingsGui := ""
state := "stopped"                   ; stopped | paused | running | stopping | tool
stopDeadline := 0
closing := false

keyToggle := HotkeyName("toggle", "F6")
keyQuit := HotkeyName("quit", "F8")

g := Gui(, "Forge macro")
g.SetFont("s10")
g.AddText(, "What to run")
modeBox := g.AddDropDownList("w260 Choose1", ModeNames())   ; Choose1 = Ore hunt: the main mode
hint := g.AddText("w640 h40", MODES[1][3])
modeBox.OnEvent("Change", (*) => hint.Text := MODES[modeBox.Value][3])
bStart := g.AddButton("w110 Section", "Start")
bPause := g.AddButton("x+8 w170", "Run / Pause  (" keyToggle ")")
bStop := g.AddButton("x+8 w110", "Stop  (" keyQuit ")")
bRoblox := g.AddButton("x+8 w130", "Roblox to front")
bLogs := g.AddButton("x+8 w110", "Open logs")
bTools := g.AddButton("xm w110", "Tools...")
bSettings := g.AddButton("x+8 w110", "Settings...")
status := g.AddText("xm w640 h40", "")
g.SetFont("s9", "Consolas")
out := g.AddEdit("xm w640 r18 ReadOnly -Wrap +VScroll")
bStart.OnEvent("Click", (*) => Start())
bPause.OnEvent("Click", (*) => Toggle())
bStop.OnEvent("Click", (*) => Stop())
bRoblox.OnEvent("Click", (*) => RobloxToFront())
bLogs.OnEvent("Click", (*) => Run('"' EnvGet("LOCALAPPDATA") '\ForgeMacro\logs"'))
bTools.OnEvent("Click", (*) => ShowTools())
bSettings.OnEvent("Click", (*) => ShowSettings())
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
        if RegExMatch(FileRead(CONFIG), '"' which '"\s*:\s*"(\w+)"', &m)
            return StrUpper(m[1])
    }
    return default
}

Start() {
    mode := MODES[modeBox.Value]
    if InStr(mode[2], "(raids") = 1
        return StartRaids(mode[1], mode[2] = "(raids-old)" ? " --old-aim" : mode[2] = "(raids-gather)" ? " --gather" : "")
    Launch("macro", "forge_topdown.py " mode[2], true, "paused", mode[1])  ; it starts paused: Run / Pause (or the key in Roblox) sets it going
}

Launch(what, args, controllable, newState, label) {  ; one job at a time, on the single `proc`
    global proc, job, jobLabel, zipPath
    if proc
        return
    EnvSet("PYTHONIOENCODING", "utf-8")
    EnvSet("PYTHONUNBUFFERED", "1")
    cmd := Format('"{1}" -u {2}{3}', PYTHON, args, controllable ? " --launcher" : "")
    Say("[launcher] " label "  (" FormatTime(, "HH:mm:ss") ")")
    try
        proc := ProcPipe(cmd, ROOT)
    catch as e {
        Say("[launcher] couldn't start it: " e.Message)
        return
    }
    job := what
    jobLabel := label
    zipPath := ""
    SetState(newState)
}

RAIDS_QUIT_MSG := 0x5555             ; raids.ahk quits through its own Quit() when it gets this message (the same as its F8)
RAIDS_GRACE_MS := 40000
raidsLogAt := 0

StartRaids(label, extra := "") {  ; the watchdog (ahk\watchdog.ahk) runs raids.ahk and starts it again if it dies; it ends when raids.ahk says "finished"
    global proc, job, jobLabel, zipPath, raidsLogAt
    if proc
        return
    Say("[launcher] " label "  (" FormatTime(, "HH:mm:ss") ")")
    try
        proc := ProcPipe(Format('"{1}" "{2}\watchdog.ahk" --live --cycles 0 --max-hours 8{3}', A_AhkPath, A_ScriptDir, extra), ROOT)
    catch as e {
        Say("[launcher] couldn't start it: " e.Message)
        return
    }
    job := "raids"
    jobLabel := label
    zipPath := ""
    raidsLogAt := 0
    try raidsLogAt := FileGetSize(EnvGet("LOCALAPPDATA") "\ForgeMacro\raids.log")   ; (only what it writes from now on is shown)
    SetState("running")
    SetTimer(RobloxToFront, -1500)     ; (it waits at "Roblox isn't in front" otherwise)
}

RaidsWindow() {  ; raids.ahk's hidden main window, or 0
    DetectHiddenWindows(true)
    SetTitleMatchMode(2)
    return WinExist("raids.ahk ahk_class AutoHotkey")
}

StopRaids() {  ; ask raids.ahk to quit itself (it lets go of every key and logs "finished": the watchdog then ends too). Never kill it: the watchdog would start it again and a kill leaves keys held down
    global stopDeadline
    hw := RaidsWindow()
    if hw {
        PostMessage(RAIDS_QUIT_MSG, 0, 0, , "ahk_id " hw)
        Say("[launcher] asked the raids macro to stop: it lets go of the keys first")
    } else {
        Say("[launcher] the raids macro isn't running: ending the watchdog")
        proc.Terminate()
    }
    stopDeadline := A_TickCount + RAIDS_GRACE_MS
    SetState("stopping")
}

EndRaidsHard() {  ; only when it ignored the request for RAIDS_GRACE_MS: end both and let go of the keys ourselves
    proc.Terminate()
    if hw := RaidsWindow()
        try ProcessClose(WinGetPID("ahk_id " hw))
    for k in ["w", "a", "s", "d", "x", "z", "1", "2"]
        Send("{" k " up}")
    Click("up")
    Click("right up")
}

RaidsLogLines() {  ; show the main lines of raids.log in the output box (shared read: the macro keeps writing)
    global raidsLogAt
    try {
        f := FileOpen(EnvGet("LOCALAPPDATA") "\ForgeMacro\raids.log", "r", "UTF-8")
        if f.Length < raidsLogAt
            raidsLogAt := 0
        f.Seek(raidsLogAt)
        text := f.Read()
        raidsLogAt := f.Pos
        f.Close()
        for line in StrSplit(text, "`n", "`r") {
            if RegExMatch(line, "^\d{4}-\d\d-\d\d (\d\d:\d\d:\d\d)  (.*)$", &m) && RegExMatch(m[2], "i)raid \d|boss:|guild:|cycle|ERROR|STOPPED|sale says|rejoin|ALERT|totals|finished|calibration")
                Say(m[1] "  " m[2])
        }
    }
}

Toggle() {
    if proc && job = "macro" && (state = "paused" || state = "running") {
        proc.Send("toggle")
        if state = "paused"
            SetTimer(RobloxToFront, -150)
    }
}

Stop() {
    global stopDeadline
    if proc && job = "raids" && state != "stopping"
        return StopRaids()
    if proc && state != "stopping" {
        if job = "logs" || job = "update"  ; (not listening for "quit")
            return proc.Terminate()
        proc.Send("quit")
        stopDeadline := A_TickCount + GRACE_MS
        SetState("stopping")
    }
}

Tick() {  ; read what the macro prints (always: a full pipe would freeze it mid-walk) and follow its state
    global proc, job, zipPath
    if !proc
        return
    proc.Poll()
    if job = "raids"
        RaidsLogLines()
    for line in proc.Lines() {
        Say(line)
        if job = "macro" {
            if InStr(line, "[macro] RUNNING")
                SetState("running")
            else if InStr(line, "[macro] PAUSED")
                SetState("paused")
            else if InStr(line, "[macro] quitting")
                SetState("stopping")
        }
        if job = "logs" && RegExMatch(Trim(line), "i)\.zip$")
            zipPath := Trim(line)
    }
    if state = "stopping" && A_TickCount > stopDeadline && proc.Alive() {
        if job = "raids" {
            Say("[launcher] it didn't stop in " RAIDS_GRACE_MS // 1000 " s - ending it")
            EndRaidsHard()
        } else {
            Say("[launcher] it didn't stop in " GRACE_MS // 1000 " s - ending it")
            proc.Terminate()
        }
    }
    if !proc.Alive() {
        proc.Poll()
        for line in proc.Lines() {
            Say(line)
            if job = "logs" && RegExMatch(Trim(line), "i)\.zip$")
                zipPath := Trim(line)
        }
        code := proc.ExitCode()
        Say("[launcher] finished" (code = 0 ? "" : " (exit code " code ")"))
        proc.CloseHandles()
        proc := ""
        finished := job
        job := ""
        SetState("stopped")
        if finished = "logs" && zipPath && FileExist(zipPath)
            Run('explorer /select,"' zipPath '"')
        else if finished = "update" && code = 0
            MsgBox("Updated. Close this window and open it again to use the new version of the launcher too.", "Forge macro")
        if closing
            ExitApp
    }
}

SetState(s) {
    global state
    state := s
    titles := Map(
        "stopped", "Not running. Pick what to run, read the line above, then press Start.",
        "paused", "Paused. Press Run / Pause (or " keyToggle " in Roblox) to go. Roblox is brought to the front for you.",
        "running", "Running. Keep Roblox in front. " keyToggle " pauses, " keyQuit " quits.",
        "stopping", "Stopping... letting go of the keys and saving the stats.",
        "tool", jobLabel ". Stop ends it.")
    if job = "raids" {
        titles["running"] := "Raids running: boss, 4 raids, sell, again. Keep Roblox in front and leave the mouse and keyboard alone. Stop (or F8) ends it."
        titles["stopping"] := "Stopping... the raids macro is letting go of the keys."
    }
    status.Text := titles[s]
    busy := s != "stopped"
    bStart.Enabled := !busy
    modeBox.Enabled := !busy
    bPause.Enabled := job = "macro" && (s = "paused" || s = "running")
    bStop.Enabled := busy && s != "stopping"
    for b in jobButtons
        b.Enabled := !busy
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
    if job = "raids" {
        if proc.Alive() {
            if hw := RaidsWindow()
                PostMessage(RAIDS_QUIT_MSG, 0, 0, , "ahk_id " hw)
            end := A_TickCount + RAIDS_GRACE_MS
            while proc.Alive() && A_TickCount < end
                Sleep 100
            if proc.Alive()
                EndRaidsHard()
        }
        proc.CloseHandles()
        proc := ""
        return
    }
    if proc.Alive() && (job = "logs" || job = "update")
        proc.Terminate()  ; (these don't listen for "quit")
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

; ----------------------------------------------------------------------------- Tools window
ShowTools() {
    global toolsGui, jobButtons
    if toolsGui {
        toolsGui.Show()
        return
    }
    toolsGui := Gui(, "Forge macro - tools")
    toolsGui.SetFont("s10")
    jobButtons := []
    for t in TOOLS {
        b := toolsGui.AddButton("xm w230", t[1])
        b.OnEvent("Click", RunTool.Bind(t))
        jobButtons.Push(b)
        toolsGui.AddText("x+12 w520", t[3])
    }
    toolsGui.AddText("xm w770 h8 0x10")  ; a line
    AddRow(toolsGui, "Send logs: raids", (*) => SendLogs("raids"), "The raids macro's logs and screenshots (only the important lines), sent straight to the macro maker's Discord channel. Asks for your name and what went wrong first.", true)
    AddRow(toolsGui, "Send logs: mining", (*) => SendLogs("mining"), "The same for the mining (Eclipse) macro: its logs and problem screenshots, sent to the macro maker's Discord channel.", true)
    AddRow(toolsGui, "Export logs: raids", (*) => ExportLogs("raids"), "Puts the raids logs in one zip on your Desktop, to send by hand.", true)
    AddRow(toolsGui, "Export logs: mining", (*) => ExportLogs("mining"), "Puts the mining (Eclipse) logs and problem screenshots in one zip on your Desktop, to send by hand.", true)
    AddRow(toolsGui, "Open logs folder", (*) => OpenFolder("logs"), "Every run's text log.", false)
    AddRow(toolsGui, "Open problem screenshots", (*) => OpenFolder("problems"), "Screenshots from around each problem the macro had.", false)
    AddRow(toolsGui, "Update", (*) => Update("main"), "Downloads the newest version (main). Your settings and files are kept.", true)
    AddRow(toolsGui, "Update to the test version", (*) => Update("dev"), "The newest changes that are still being tested (dev).", true)
    AddRow(toolsGui, "Open config.json", (*) => Run('notepad.exe "' CONFIG '"'), "Every setting, in Notepad (the common ones are in Settings...). Changes are used the next time you Start.", false)
    AddRow(toolsGui, "Make a desktop shortcut", MakeShortcut, 'A "Forge Macro (AHK)" icon on your Desktop that opens this window.', false)
    toolsGui.AddText("xm w770", "Discord messages are still set up in launcher.pyw (Tools tab): that needs notify.json, which this window never opens.")
    toolsGui.OnEvent("Close", (*) => toolsGui.Hide())
    SetState(state)  ; (the job buttons follow what is running)
    toolsGui.Show()
}

AddRow(win, name, fn, desc, isJob) {
    global jobButtons
    b := win.AddButton("xm w230", name)
    b.OnEvent("Click", fn)
    if isJob
        jobButtons.Push(b)
    win.AddText("x+12 w520", desc)
}

RunTool(t, *) {
    Launch("tool", t[2], true, "tool", t[1])
    if proc && t[4]  ; these wait for Roblox to be in front
        SetTimer(RobloxToFront, -600)
}

ExportLogs(kind) {   ; kind: "raids" or "mining" (the raids macro's files, or the mining / Eclipse macro's)
    Launch("logs", "collect_logs.py --kind " kind, false, "tool", "Export logs: " kind)
}

SendLogs(kind) {
    r := InputBox("Sends the " kind " logs and screenshots to the macro maker's Discord.`nYour name (Discord) and what went wrong:", "Send logs: " kind, "w520 h160")
    if r.Result != "OK"
        return
    Launch("logs", "collect_logs.py --kind " kind ' --send "' StrReplace(Trim(r.Value), '"', "'") '"', false, "tool", "Send logs: " kind)
}

Update(branch) {
    which := branch = "dev" ? "test (dev) version" : "version"
    warn := DirExist(ROOT "\.git") ? "`n`nThis folder is a git checkout. Update replaces the files here with GitHub's version of the branch, which can be OLDER than your local commits (the old files are saved in backups\, and git still has your commits). Use git here instead." : ""
    if MsgBox("Download the newest " which " now? config.json, notify.json, sell_spots.json and runs.csv are kept; every other file that differs is replaced (the old one is saved in backups\)." warn, "Forge macro", "YesNo Icon? Default2") != "Yes"
        return
    Launch("update", "update.py" (branch = "dev" ? " dev" : ""), false, "tool", "Update" (branch = "dev" ? " to the test version" : ""))
}

OpenFolder(name) {
    dir := EnvGet("LOCALAPPDATA") "\ForgeMacro\" name
    DirCreate(dir)
    Run('"' dir '"')
}

MakeShortcut(*) {
    link := A_Desktop "\Forge Macro (AHK).lnk"
    try {
        FileCreateShortcut(A_AhkPath, link, ROOT, '"' A_ScriptFullPath '"', "Forge macro launcher")
        Say("[launcher] desktop shortcut made: " link)
    } catch as e
        Say("[launcher] couldn't make the shortcut: " e.Message)
}

; ----------------------------------------------------------------------------- Settings window
; launcher.pyw reads and writes config.json (--get-config / --set-config): it keeps the file's layout and
; checks the result reads back as intended. This window only shows the values and passes the changes on.
RunPy(args) {  ; run launcher.pyw with args, wait for it (a few seconds at most), return what it printed
    p := ProcPipe(Format('"{1}" -u launcher.pyw {2}', PYTHON, args), ROOT)
    end := A_TickCount + 15000
    text := ""
    while A_TickCount < end {
        p.Poll()
        for l in p.Lines()
            text .= l "`n"
        if !p.Alive()
            break
        Sleep 30
    }
    p.Poll()
    for l in p.Lines()
        text .= l "`n"
    p.Terminate()
    p.CloseHandles()
    return Trim(text, "`r`n ")
}

ShowSettings() {
    global settingsGui
    if settingsGui {
        settingsGui.Destroy()
        settingsGui := ""
    }
    cur := RunPy('--get-config "' CONFIG '"')
    if !InStr(cur, "{") {
        MsgBox("config.json can't be read:`n" cur, "Forge macro")
        return
    }
    settingsGui := Gui(, "Forge macro - settings")
    settingsGui.SetFont("s10")
    controls := Map()
    keys := ["f1", "f2", "f3", "f4", "f5", "f6", "f7", "f8", "f9", "f10", "f11", "f12"]
    for st in SETTINGS {
        name := st[1], kind := st[3]
        v := RegExMatch(cur, '"' StrReplace(name, ".", "\.") '":\s*("[^"]*"|true|false|\d+)', &m) ? Trim(m[1], '"') : st[4]
        if kind = "bool" {
            c := settingsGui.AddCheckbox("xm", st[2])
            c.Value := v = "true"
        } else if kind = "method" {
            settingsGui.AddText("xm w470", st[2])
            c := settingsGui.AddDropDownList("x+8 w250", ["walk", "stash"])
            c.Text := v
            settingsGui.AddText("x+8", "(walk = Greedy Cey; stash = gamepass, T menu)")
        } else if kind = "int" {
            settingsGui.AddText("xm w470", st[2])
            c := settingsGui.AddEdit("x+8 w60 Number", v)
        } else {
            settingsGui.AddText("xm w470", st[2])
            c := settingsGui.AddDropDownList("x+8 w80", keys)
            c.Text := StrLower(v)
        }
        controls[name] := [c, kind]
    }
    note := settingsGui.AddText("xm w760 h40", "Changes are used the next time you press Start. Everything else is in config.json.")
    sv := settingsGui.AddButton("xm w100", "Save")
    sv.OnEvent("Click", (*) => SaveSettings(controls, note))
    settingsGui.AddButton("x+8 w120", "Undo changes").OnEvent("Click", (*) => ShowSettings())
    settingsGui.OnEvent("Close", (*) => settingsGui.Hide())
    settingsGui.Show()
}

RefreshKeyLabels() {  ; the Run / Pause and Stop buttons and the texts name the keys: follow a saved change
    global keyToggle, keyQuit
    keyToggle := HotkeyName("toggle", "F6")
    keyQuit := HotkeyName("quit", "F8")
    bPause.Text := "Run / Pause  (" keyToggle ")"
    bStop.Text := "Stop  (" keyQuit ")"
    SetState(state)
}

SaveSettings(controls, note) {
    pairs := ""
    for name, cc in controls {
        c := cc[1], kind := cc[2]
        val := kind = "bool" ? (c.Value ? "true" : "false") : kind = "int" ? c.Value : c.Text
        pairs .= ' "' name "=" val '"'
    }
    res := RunPy('--set-config "' CONFIG '"' pairs)
    if res = "saved" {
        RefreshKeyLabels()
        note.Text := job = "macro" ? "Saved. The macro that's running now keeps the old settings until you Start it again." : "Saved."
    } else if res = "unchanged"
        note.Text := "Nothing to change."
    else
        note.Text := "Couldn't save: " res
}
