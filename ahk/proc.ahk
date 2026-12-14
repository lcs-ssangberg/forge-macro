#Requires AutoHotkey v2.0
; A hidden child process with its stdin / stdout (stderr too) as pipes, read WITHOUT blocking.
;   p := ProcPipe('"python" -u script.py', workdir)
;   p.Send("text")                       ; one line to its stdin
;   p.Poll() then p.Lines()              ; what it printed since the last call, line by line
;   p.Alive()                            ; still running?
;   p.WaitExit(ms) / p.Terminate()       ; Terminate is a hard kill: ask nicely first
;   p.CloseHandles()                     ; closing stdin is also how a child learns we are gone
class ProcPipe {
    hProc := 0
    hIn := 0
    hOut := 0
    buf := ""

    __New(cmdline, workdir) {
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
        ok := DllCall("CreateProcessW", "ptr", 0, "str", cmdline,
            "ptr", 0, "ptr", 0, "int", 1, "uint", 0x08000000, "ptr", 0, "str", workdir, "ptr", si, "ptr", pi)  ; no console window
        DllCall("CloseHandle", "ptr", inR)
        DllCall("CloseHandle", "ptr", outW)
        if !ok {
            DllCall("CloseHandle", "ptr", inW)
            DllCall("CloseHandle", "ptr", outR)
            throw OSError("couldn't start " cmdline)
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

    ExitCode() {
        code := 0
        DllCall("GetExitCodeProcess", "ptr", this.hProc, "uint*", &code)
        return code
    }

    Send(text) {
        n := StrPut(text "`n", "UTF-8") - 1
        b := Buffer(n + 1)
        StrPut(text "`n", b, "UTF-8")
        written := 0
        DllCall("WriteFile", "ptr", this.hIn, "ptr", b, "uint", n, "uint*", &written, "ptr", 0)
    }

    Poll() {  ; move whatever the child has printed into the buffer (never blocks)
        avail := got := 0
        while DllCall("PeekNamedPipe", "ptr", this.hOut, "ptr", 0, "uint", 0, "ptr", 0, "uint*", &avail, "ptr", 0) && avail {
            b := Buffer(avail)
            DllCall("ReadFile", "ptr", this.hOut, "ptr", b, "uint", avail, "uint*", &got, "ptr", 0)
            this.buf .= StrGet(b, got, "UTF-8")
        }
    }

    Lines() {  ; every complete line read so far (any text), oldest first
        out := []
        while i := InStr(this.buf, "`n") {
            out.Push(Trim(SubStr(this.buf, 1, i - 1), "`r"))
            this.buf := SubStr(this.buf, i + 1)
        }
        return out
    }

    WaitExit(ms) => !this.hProc || DllCall("WaitForSingleObject", "ptr", this.hProc, "uint", ms) = 0

    Terminate() {
        if this.Alive()
            DllCall("TerminateProcess", "ptr", this.hProc, "uint", 1)
    }

    CloseHandles() {
        if !this.hProc
            return
        for h in [this.hProc, this.hIn, this.hOut]
            DllCall("CloseHandle", "ptr", h)
        this.hProc := 0
    }
}
