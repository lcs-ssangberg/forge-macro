#Requires AutoHotkey v2.0
#SingleInstance Force
#Include helper.ahk
; The mining loop, run from AutoHotkey (the Python side only looks): walk to the next rock, swing
; at it until it's gone, repeat. F6 starts / pauses, F8 quits.
; Not ported yet: selling (stops when the stash is full), the ore hunt, the break sound, sprinting,
; and the Python macro's watchdog / respawn. Don't run this and forge_topdown.py together.
; Safety is the helper's (boss arena, brick floor, the leash around home). Every key and the
; mouse button are let go when the loop stops, on any error, when Roblox leaves the front, and on exit.

PYTHON := "python"                   ; change if python isn't on PATH
TICK_MS := 30                        ; pause between looks while walking (a look itself takes ~0.3 s)
NO_ROCKS_S := 30                     ; stop after this long with no rock near home

h := VisionHelper(PYTHON, A_ScriptDir "\..\vision_helper.py", A_ScriptDir "\..")
held := Map()                        ; "w" -> true while that key is down
swinging := false                    ; is the left mouse button down?
running := false
busy := false                        ; Run() hasn't finished yet
started := false                     ; has this run been started (home set) yet? Pausing keeps it
OnExit(Quit)
ToolTip "starting the vision helper..."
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
    global running, busy, started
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
            r := h.Request("walk", "", 3000)
            if r = ""
                {
                    Halt("the helper didn't answer")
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
            if state != "inside_rock"
                SetSwing(false)
            if state != "none"
                noRocks := 0
            switch state {
                case "walking":
                    ToolTip("walking to the " VisionHelper.Get(r, "kind") " rock, " VisionHelper.Get(r, "gap") " px")
                    SetKeys(ParseKeys(r))
                    if ms := Integer(VisionHelper.Get(r, "hold_ms") || 0) {  ; close: hold just long enough, then let go and look again
                        Sleep ms
                        SetKeys([])
                    } else
                        Sleep TICK_MS
                case "arrived":
                    Mine()
                case "stuck":  ; couldn't get to that rock: the helper skips that spot for a while
                    ReleaseAll()
                    ToolTip "couldn't reach that rock - skipping it"
                    Sleep 200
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
        Halt("stopped: " e.Message)
    }
    ReleaseAll()
    try h.Request("stop")
    busy := false
}

Mine() {  ; swing at the rock we're at until the helper says it's gone
    ReleaseAll()
    h.Request("mine_start")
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
        if state != "mining"
            break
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

SetKeys(keys) {
    for k in ["w", "a", "s", "d"] {
        want := false
        for x in keys
            want := want || x = k
        if want && !held.Has(k) {
            SendInput "{" k " down}"
            held[k] := true
        } else if !want && held.Has(k) {
            SendInput "{" k " up}"
            held.Delete(k)
        }
    }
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
    SetKeys([])
    SetSwing(false)
}

Halt(why) {
    global running
    running := false
    ReleaseAll()
    Tip(why)
}

Quit(*) {
    global running
    running := false
    ReleaseAll()
    h.Close()
}

Tip(text) {
    ToolTip(text)
    SetTimer(() => ToolTip(), -3000)
}
