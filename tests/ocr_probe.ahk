#Requires AutoHotkey v2.0
#SingleInstance Off
#Include ..\ahk\OCR.ahk
; Reads an image FILE with Windows' built-in OCR (no screen, no window, nothing is sent to Roblox):
;   AutoHotkey64.exe tests\ocr_probe.ahk image.png [scale]
; Prints the languages available, the time per read and the text, to stdout. Used to see whether
; the OCR reads the game's numbers (tickets, wave N/10) before building anything on it.
if A_Args.Length < 1 {
    FileAppend("usage: ocr_probe.ahk image.png [scale]`n", "*")
    ExitApp(2)
}
langs := ""
try langs := Trim(StrReplace(OCR.GetAvailableLanguages(), "`n", " "))
FileAppend("languages: " (langs || "(none found)") "`n", "*")
opts := {}
if A_Args.Length >= 2
    opts := {scale: Number(A_Args[2])}
t0 := A_TickCount
try {
    r := OCR.FromFile(A_Args[1], opts)
    ms := A_TickCount - t0
    FileAppend("first read " ms " ms`n" r.Text "`n", "*")
    t0 := A_TickCount
    Loop 5
        OCR.FromFile(A_Args[1], opts)
    FileAppend("5 more reads: " (A_TickCount - t0) // 5 " ms each (includes loading the file)`n", "*")
} catch as e {
    FileAppend("OCR failed: " e.Message "`n", "*")
    ExitApp(1)
}
