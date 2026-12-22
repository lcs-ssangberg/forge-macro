#Requires AutoHotkey v2.0
#SingleInstance Off
#NoTrayIcon
#Include raidlib.ahk
; Reads saved pictures for the app's loot tracker (forge_app.py): loot_ocr.ahk OUT SCALE PICTURE [PICTURE...]
; Writes one line per word to OUT: picture number, x, y, w, h, text (tab separated). Never looks at the screen or presses anything.

try {
    out := FileOpen(A_Args[1], "w", "UTF-8-RAW")
    Loop A_Args.Length - 2 {
        i := A_Index
        for line in Scan.File(A_Args[i + 2], , , Number(A_Args[2])).lines
            for w in line
                out.Write(i "`t" w.x "`t" w.y "`t" w.w "`t" w.h "`t" w.r "`n")
    }
    out.Close()
} catch as e {
    FileAppend("loot_ocr: " e.Message "`n", "*")
    ExitApp(1)
}
ExitApp(0)
