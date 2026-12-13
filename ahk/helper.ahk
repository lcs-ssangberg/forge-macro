#Requires AutoHotkey v2.0
; Client for vision_helper.py (see docs/protocol.md): starts it hidden and talks to it with
; non-blocking reads, so a stuck helper makes Request() time out instead of freezing the script.
;   h := VisionHelper("python", A_ScriptDir "\..\vision_helper.py", A_ScriptDir "\..")
;   h.WaitReady()                       ; true once it is up (imports take a few seconds)
;   reply := h.Request("nearest_rock")  ; the reply line, or "" on timeout / helper gone
;   VisionHelper.Get(reply, "x")        ; one scalar field (first match); arrays/objects: use RegExMatch
;   h.Close()
class VisionHelper {
    hProc := 0
    hIn := 0
    hOut := 0
    buf := ""
    id := 0
    OnEvent := ""    ; called with each {"event":"key"|"mouse",...} line (the helper asks us to press / release something)

    __New(python, script, workdir, args := "") {
        p := A_PtrSize
        sa := Buffer(p * 3, 0)                       ; SECURITY_ATTRIBUTES (inheritable handles)
        NumPut("uint", sa.Size, sa, 0)
        NumPut("int", 1, sa, p * 2)
        inR := inW := outR := outW := 0
        DllCall("CreatePipe", "ptr*", &inR, "ptr*", &inW, "ptr", sa, "uint", 0)
        DllCall("CreatePipe", "ptr*", &outR, "ptr*", &outW, "ptr", sa, "uint", 0)
        DllCall("SetHandleInformation", "ptr", inW, "uint", 1, "uint", 0)   ; our ends are not inherited
        DllCall("SetHandleInformation", "ptr", outR, "uint", 1, "uint", 0)
        si := Buffer(p = 8 ? 104 : 68, 0)            ; STARTUPINFOW
        NumPut("uint", si.Size, si, 0)
        NumPut("uint", 0x100, si, p = 8 ? 60 : 44)   ; STARTF_USESTDHANDLES
        NumPut("ptr", inR, si, p = 8 ? 80 : 56)
        NumPut("ptr", outW, si, p = 8 ? 88 : 60)
        NumPut("ptr", outW, si, p = 8 ? 96 : 64)
        pi := Buffer(p * 2 + 8, 0)                   ; PROCESS_INFORMATION
        ok := DllCall("CreateProcessW", "ptr", 0, "str", Format('"{1}" -u "{2}" {3}', python, script, args),
            "ptr", 0, "ptr", 0, "int", 1, "uint", 0x08000000, "ptr", 0, "str", workdir, "ptr", si, "ptr", pi)  ; no console window
        DllCall("CloseHandle", "ptr", inR)
        DllCall("CloseHandle", "ptr", outW)
        if !ok {
            DllCall("CloseHandle", "ptr", inW)
            DllCall("CloseHandle", "ptr", outR)
            throw OSError("couldn't start " python)
        }
        DllCall("CloseHandle", "ptr", NumGet(pi, p, "ptr"))   ; the thread handle
        this.hProc := NumGet(pi, 0, "ptr")
        this.hIn := inW
        this.hOut := outR
    }

    Alive() {
        code := 0
        return this.hProc && DllCall("GetExitCodeProcess", "ptr", this.hProc, "uint*", &code) && code = 259
    }

    Send(text) {
        n := StrPut(text "`n", "UTF-8") - 1
        b := Buffer(n + 1)
        StrPut(text "`n", b, "UTF-8")
        written := 0
        DllCall("WriteFile", "ptr", this.hIn, "ptr", b, "uint", n, "uint*", &written, "ptr", 0)
    }

    Poll() {
        avail := got := 0
        while DllCall("PeekNamedPipe", "ptr", this.hOut, "ptr", 0, "uint", 0, "ptr", 0, "uint*", &avail, "ptr", 0) && avail {
            b := Buffer(avail)
            DllCall("ReadFile", "ptr", this.hOut, "ptr", b, "uint", avail, "uint*", &got, "ptr", 0)
            this.buf .= StrGet(b, got, "UTF-8")
        }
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
            if DllCall("WaitForSingleObject", "ptr", this.hProc, "uint", 1500) != 0
                DllCall("TerminateProcess", "ptr", this.hProc, "uint", 1)
        }
        for h in [this.hProc, this.hIn, this.hOut]
            DllCall("CloseHandle", "ptr", h)
        this.hProc := 0
    }
}
