#Requires AutoHotkey v2.0
#SingleInstance Force
#Include helper.ahk
; EXPERIMENT (2026-12-13) - not the launcher; ahk\main.ahk is. The farming loop run from AutoHotkey with
; vision_helper.py doing the looking: walk to the next rock, swing at it until it's gone, repeat.
; F6 starts / pauses, F8 quits. It reached about a third of the Python macro's speed, so farming stays in
; Python (forge_topdown.py) for now; this is kept for the pieces worth taking over later.
; Not ported yet: selling (stops when the stash is full), the ore hunt, the break sound, sprinting,
; and the Python macro's watchdog / respawn. Don't run this and forge_topdown.py together.
; Safety is the helper's (boss arena, brick floor, the leash around home). Every key and the
; mouse button are let go when the loop stops, on any error, when Roblox leaves the front, and on exit.

PYTHON := "python"                   ; change if python isn't on PATH
DIRECT_KEYS := true                  ; true: the helper presses W/A/S/D itself, like forge_topdown.py (the walking logic is the same either way);
                                     ; false: it asks us to (events) - for comparing the two
TICK_MS := 20                        ; pause between looks while walking (a look itself takes ~0.3 s)
NO_ROCKS_S := 30                     ; stop after this long with no rock near home

h := VisionHelper(PYTHON, A_ScriptDir "\..\vision_helper.py", A_ScriptDir "\..", DIRECT_KEYS ? "--direct-keys" : "")
EVENT_LOG := EnvGet("LOCALAPPDATA") "\ForgeMacro\ahk_events.log"
AHK_LOG := EnvGet("LOCALAPPDATA") "\ForgeMacro\ahk_macro.log"  ; what this script did and why it stopped (the helper's own log is vision_helper.log)
lastState := ""
held := Map()                        ; "w" -> true while that key is down
swinging := false                    ; is the left mouse button down?
running := false
busy := false                        ; Run() hasn't finished yet
started := false                     ; has this run been started (home set) yet? Pausing keeps it
OnExit(Quit)
h.OnEvent := ApplyEvent  ; the helper decides when to hold / let go of keys and the mouse button: we press them
ToolTip "starting the vision helper..."
Log("started, direct keys: " DIRECT_KEYS)
Tip(h.WaitReady() ? "ready - click into Roblox and press F6 to start / pause, F8 to quit" : "the helper didn't start (see %LOCALAPPDATA%\ForgeMacro\vision_helper.log)")

F6:: running ? Halt("paused") : Start()
F8:: ExitApp

Start() {
    global running
    if busy
        return Tip("still stopping - try again in a second")
    running := true
    SetTimer(Run, -1)
}

Run() {
    global running, busy, started, lastState
    busy := true
    try {
        ToolTip "starting in 2 s - click into Roblox now"
        Sleep 2000
        if running && !started {
            h.Request("reset")  ; here is home (a pause and resume keeps it)
            started := true
        }
        noRocks := 0
        while running {
            r := h.Request("walk", "", 6000)  ; (the first look of a run takes 2+ s: tracker, map)
            if r = ""
                {
                    Halt("the helper didn't answer the walk request (6 s)")
                    break
                }
            err := VisionHelper.Get(r, "error")
            if err = "roblox_not_in_front" {
                ReleaseAll()
                ToolTip "waiting for Roblox to be in front..."
                Sleep 300
                continue
            }
            if err
                {
                    Halt("error: " err)
                    break
                }
            state := VisionHelper.Get(r, "state")
            if state != lastState {
                Log("walk state " lastState " -> " state)
                lastState := state
            }
            if state != "inside_rock"
                SetSwing(false)
            if state != "none"
                noRocks := 0
            switch state {
                case "walking":  ; the helper holds / releases the keys (events); we only look again
                    ToolTip("walking to the rock, " VisionHelper.Get(r, "gap") " px")
                    h.Nap(TICK_MS)
                case "lost":  ; lost track of the rock: the helper let go; pick again
                    ReleaseAll()
                    ToolTip "lost the rock - picking another"
                case "arrived":
                    Mine()
                case "stuck":  ; couldn't get to that rock: the helper skips that spot for a while
                    ReleaseAll()
                    ToolTip "couldn't reach that rock - skipping it"
                    h.Nap(200)
                case "none":
                    ReleaseAll()
                    ToolTip("no rock near home (" Round(++noRocks / 2) " s)")
                    if noRocks / 2 > NO_ROCKS_S
                        {
                            Halt("no rock near home for " NO_ROCKS_S " s")
                            break
                        }
                    Sleep 500
                case "inside_rock":  ; a rock spawned on us: swing our way out
                    SetKeys([])
                    SetSwing(true)
                    ToolTip "inside a rock - mining out"
                    Sleep 150
                case "full":
                    {
                        Halt("the stash is full - selling isn't in the AHK macro yet")
                        break
                    }
                default:
                    {
                        Halt("unknown state: " state)
                        break
                    }
            }
        }
    } catch as e {
        Log("ERROR " e.Message " (" e.What ", line " e.Line ")")
        Halt("stopped: " e.Message)
    }
    ReleaseAll()
    try h.Request("stop")
    busy := false
}

Mine() {  ; swing at the rock we're at until the helper says it's gone
    ReleaseAll()
    Log("mine: start " h.Request("mine_start"))
    while running {
        r := h.Request("mine_check", "", 3000)
        if r = ""
            return Halt("the helper didn't answer")
        err := VisionHelper.Get(r, "error")
        if err = "roblox_not_in_front" {
            ReleaseAll()
            ToolTip "waiting for Roblox to be in front..."
            Sleep 300
            continue
        }
        if err
            return Halt("error: " err)
        state := VisionHelper.Get(r, "state")
        SetSwing(VisionHelper.Get(r, "swing") = "true")
        keys := ParseKeys(r)
        ms := Integer(VisionHelper.Get(r, "hold_ms") || 0)
        if keys.Length && ms > 0 {  ; a short step: face the rock / get closer / back off
            SetKeys(keys)
            Sleep ms
            SetKeys([])
        }
        if state = "full"
            return Halt("the stash is full - selling isn't in the AHK macro yet")
        if state != "mining" {
            Log("mine: " state " after " VisionHelper.Get(r, "elapsed") " s")
            break
        }
        ToolTip("mining (" VisionHelper.Get(r, "elapsed") " s)")
        Sleep 120
    }
    ReleaseAll()
}

ParseKeys(reply) {
    keys := []
    if RegExMatch(reply, '"keys":\s*\[([^\]]*)\]', &m) {
        pos := 1
        while pos := RegExMatch(m[1], '"(\w)"', &k, pos) {
            keys.Push(k[1])
            pos += k.Len
        }
    }
    return keys
}

SetKeys(keys) {  ; our own presses (the short steps while mining): exactly these keys down, the others up
    for k in ["w", "a", "s", "d"] {
        want := false
        for x in keys
            want := want || x = k
        SetKey(k, want)
    }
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

ApplyEvent(line) {  ; {"event":"key","key":"d","down":true} / {"event":"mouse","button":"left","down":true}
    ft := 0
    DllCall("GetSystemTimeAsFileTime", "int64*", &ft)
    lag := Round((ft / 10000000 - 11644473600 - Number(VisionHelper.Get(line, "t") || 0)) * 1000)  ; ms from the helper's decision to now
    try FileAppend(FormatTime(, "HH:mm:ss") " " VisionHelper.Get(line, "key") VisionHelper.Get(line, "button") " "
        (VisionHelper.Get(line, "down") = "true" ? "down" : "up") " lag " lag " ms`n", EVENT_LOG)
    down := VisionHelper.Get(line, "down") = "true"
    if VisionHelper.Get(line, "event") = "key"
        SetKey(VisionHelper.Get(line, "key"), down)
    else if VisionHelper.Get(line, "button") = "left"
        SetSwing(down)
}

SetSwing(on) {
    global swinging
    if on && !swinging {
        Click "Down"
        swinging := true
    } else if !on && swinging {
        Click "Up"
        swinging := false
    }
}

ReleaseAll() {
    for k in held.Clone()
        SetKey(k, false)
    SetSwing(false)
}

Halt(why) {
    global running
    Log("halt: " why)
    running := false
    ReleaseAll()
    Tip(why)
}

Quit(*) {
    global running
    Log("exit")
    running := false
    ReleaseAll()
    h.Close()
}

Log(msg) {
    try FileAppend(FormatTime(, "HH:mm:ss") " " msg "`n", AHK_LOG)
}

Tip(text) {
    ToolTip(text)
    SetTimer(() => ToolTip(), -3000)
}
