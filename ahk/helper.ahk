#Requires AutoHotkey v2.0
; Client for vision_helper.py (see docs/protocol.md): starts it hidden and talks to it with
; non-blocking reads, so a stuck helper makes Request() time out instead of freezing the script.
;   h := VisionHelper("python", A_ScriptDir "\..\vision_helper.py", A_ScriptDir "\..")
;   h.WaitReady()                       ; true once it is up (imports take a few seconds)
;   reply := h.Request("nearest_rock")  ; the reply line, or "" on timeout / helper gone
;   VisionHelper.Get(reply, "x")        ; one scalar field (first match); arrays/objects: use RegExMatch
;   h.Close()
#Include proc.ahk
class VisionHelper extends ProcPipe {
    id := 0
    OnEvent := ""    ; called with each {"event":"key"|"mouse",...} line (the helper asks us to press / release something)

    __New(python, script, workdir, args := "") {
        super.__New(Format('"{1}" -u "{2}" {3}', python, script, args), workdir)
    }

    NextLine() {  ; the next protocol line (stray lines not starting with "{" are dropped), or ""
        while i := InStr(this.buf, "`n") {
            line := Trim(SubStr(this.buf, 1, i - 1), "`r")
            this.buf := SubStr(this.buf, i + 1)
            if SubStr(line, 1, 1) = "{"
                return line
        }
        return ""
    }

    ; Wait up to `timeout` ms for a line that matches `want` (a regex); other lines are dropped.
    ReadUntil(want, timeout) {
        end := A_TickCount + timeout
        loop {
            this.Poll()
            while (line := this.NextLine()) != "" {
                if VisionHelper.IsInput(line) {
                    if this.OnEvent
                        this.OnEvent.Call(line)
                } else if RegExMatch(line, want)
                    return line
            }
            if A_TickCount > end || !this.Alive()
                return ""
            Sleep 10
        }
    }

    static IsInput(line) => RegExMatch(line, '"event":\s*"(key|mouse)"')

    ; Sleep that still passes the helper's key / mouse events on (the tracker lets go of the keys at the rock
    ; while we are between requests).
    Nap(ms) {
        end := A_TickCount + ms
        loop {
            this.Poll()
            while (line := this.NextLine()) != ""
                if VisionHelper.IsInput(line) && this.OnEvent
                    this.OnEvent.Call(line)
            if A_TickCount >= end
                return
            Sleep 10
        }
    }

    WaitReady(timeout := 120000) => this.ReadUntil('"event":\s*"ready"', timeout) != ""

    Request(cmd, extra := "", timeout := 3000) {  ; extra: more JSON members, e.g. ',"n":3'
        id := ++this.id
        this.Send('{"id":' id ',"cmd":"' cmd '"' extra '}')
        return this.ReadUntil('"id":\s*' id '[,}]', timeout)  ; (an answer that came late for an older request is dropped)
    }

    static Get(line, key) => RegExMatch(line, '"' key '":\s*"?([^",}\]]*)', &m) ? m[1] : ""

    Close() {
        if !this.hProc
            return
        if this.Alive() {
            this.Send('{"id":0,"cmd":"quit"}')
            if !this.WaitExit(1500)
                this.Terminate()
        }
        this.CloseHandles()
    }
}
