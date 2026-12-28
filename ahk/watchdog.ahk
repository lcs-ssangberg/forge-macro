#Requires AutoHotkey v2.0
#SingleInstance Force
; Keeps raids.ahk alive during a long unattended run. Start THIS instead of raids.ahk, with the same options:
;   AutoHotkey64.exe ahk\watchdog.ahk --live --cycles 0 --max-hours 5 --capture-waves
; It starts raids.ahk (with --autostart: no F6 needed) and every 15 s looks at it:
;   - the process is gone and the log doesn't end with "finished": it crashed -> started again
;   - the log (raids.log) hasn't changed for STALE_S seconds: it hung -> killed (keys and mouse let go) and started again
;   - the log ends with "finished" (F8, a disconnect, the time limit, too many errors): that was meant -> this script ends too
; Not "stale": a macro that is paused (F6) or waiting for Roblox to come to the front (its last log line says so).
; More than MAX_RESTARTS restarts in an hour: it gives up and sends an alert (through forge_topdown.py --notify).
; Its own notes: %LOCALAPPDATA%\ForgeMacro\watchdog.log. F8 here does nothing: quit raids.ahk with F8 and this ends with it.

STALE_S := 300
MAX_RESTARTS := 6
CHECK_MS := 15000

LOGDIR := EnvGet("LOCALAPPDATA") "\ForgeMacro"
RAIDLOG := LOGDIR "\raids.log"
WLOG := LOGDIR "\watchdog.log"
ROOT := A_ScriptDir "\.."
args := ""
for a in A_Args
    args .= " " a
restarts := []
pid := 0
startTick := A_TickCount
dogStart := A_TickCount

Note("watchdog started, options:" args)
Start()
args := StrReplace(args, " --force-boss", "")     ; (only the first start is forced: a restart finds out from the screen where the game is)
SetTimer(Check, CHECK_MS)
Persistent

Start() {
    global pid, startTick
    Release()
    Run(Format('"{1}" "{2}\raids.ahk"{3} --autostart', A_AhkPath, A_ScriptDir, HoursLeft(args)), ROOT, , &pid)
    startTick := A_TickCount
    Note("raids.ahk started (process " pid ")")
}

HoursLeft(args) {   ; --max-hours counts from the watchdog's start: a restart after 7 of 8 hours has 1 hour left, not 8 again
    if RegExMatch(args, "--max-hours ([\d.]+)", &m) && Number(m[1]) > 0
        return StrReplace(args, m[0], "--max-hours " Round(Max(0.01, Number(m[1]) - (A_TickCount - dogStart) / 3600000), 2))
    return args
}

Check() {
    global pid, restarts, startTick
    last := LastLine()
    quietFor := 0
    try quietFor := DateDiff(A_Now, FileGetTime(RAIDLOG, "M"), "Seconds")
    quietFor := Min(quietFor, (A_TickCount - startTick) // 1000)   ; a fresh start isn't "quiet" because of the OLD log (2026-12-15: that restarted it every 15 s)
    if !ProcessExist(pid) {
        if InStr(last, "finished") && quietFor < 600 {
            Note("raids.ahk ended on its own (the log says finished): the watchdog ends too")
            ExitApp()
        }
        Restart("the macro's process is gone")
        return
    }
    if InStr(last, "paused (F6")
        return                                   ; (somebody paused it: never start it again by ourselves while they use the PC)
    if (InStr(last, "paused") || InStr(last, "isn't in front")) && quietFor < 3 * 3600
        return                                   ; (Roblox isn't in front: it alerts about that itself)
    if quietFor > STALE_S
        Restart("the log has been quiet for " quietFor " s: the macro hung")
}

Restart(why) {
    global pid, restarts
    Note("restarting: " why)
    if ProcessExist(pid)
        ProcessClose(pid)
    now := A_TickCount
    restarts.Push(now)
    while restarts.Length && now - restarts[1] > 3600000
        restarts.RemoveAt(1)
    if restarts.Length > MAX_RESTARTS {
        Note("more than " MAX_RESTARTS " restarts in an hour: giving up")
        Alert("Raid macro watchdog GAVE UP", restarts.Length " restarts in an hour. The last reason: " why)
        ExitApp()
    }
    Alert("Raid macro restarted", why)
    Sleep(3000)
    Start()
}

Release() {   ; a killed macro may have left keys or the mouse button down
    for k in ["w", "a", "s", "d", "x", "z", "1", "2", "Left", "Right", "LShift"]
        Send("{" k " up}")
    Click("up")
    Click("right up")
}

LastLine() {   ; the log's last line, read in a way that lets the macro keep writing (a plain FileRead locked it out once and froze the macro)
    try {
        f := FileOpen(RAIDLOG, "r", "UTF-8")       ; (no -rwd flag: the file stays open to everyone else, the macro included)
        f.Seek(Max(0, f.Length - 3000))
        tail := f.Read()
        f.Close()
        lines := StrSplit(RTrim(tail, "`r`n"), "`n")
        return lines.Length ? lines[lines.Length] : ""
    }
    return ""
}

Alert(title, msg) {
    try Run(Format('"{1}" /c ""python" -W ignore "{2}\forge_topdown.py" --notify "{3}" "{4}" high"', A_ComSpec, ROOT, title, StrReplace(msg, '"', "'")), ROOT, "Hide")
}

Note(msg) {
    DirCreate(LOGDIR)
    FileAppend(FormatTime(, "yyyy-MM-dd HH:mm:ss") "  " msg "`n", WLOG, "UTF-8")
}
