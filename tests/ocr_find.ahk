#Requires AutoHotkey v2.0
#SingleInstance Off
#Include ..\ahk\OCR.ahk
; Where does the OCR find these words in a screenshot FILE? (no screen, no clicks, nothing sent to Roblox)
;   AutoHotkey64.exe tests\ocr_find.ahk image.png "Retry|FIND MATCH|Reveal All" [scale]
; Prints, for each wanted text, where its centre is (in the image's own pixels) or MISSING, and the time taken.
; (Used to check that buttons can be found by their text instead of by a picture template.)
if A_Args.Length < 2 {
    FileAppend("usage: ocr_find.ahk image.png `"text1|text2`" [scale]`n", "*")
    ExitApp(2)
}
opts := A_Args.Length >= 3 ? {scale: Number(A_Args[3])} : {}
t0 := A_TickCount
try
    r := OCR.FromFile(A_Args[1], opts)
catch as e {
    FileAppend("OCR failed: " e.Message "`n", "*")
    ExitApp(1)
}
ms := A_TickCount - t0
out := ""
for want in StrSplit(A_Args[2], "|") {
    try {
        f := r.FindString(want)
        b := f.BoundingRect
        out .= Format("  {1}: ({2}, {3})  box {4}x{5}`n", want, b.x + b.w // 2, b.y + b.h // 2, b.w, b.h)
    } catch
        out .= "  " want ": MISSING`n"
}
FileAppend(A_Args[1] "  (" ms " ms)`n" out, "*")
