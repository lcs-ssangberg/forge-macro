; Asks a running raids.ahk to quit the way F8 does (it lets go of every key and logs "finished"; the watchdog then ends too).
; Never kill raids.ahk: the watchdog starts it again and a kill leaves keys held.
#Requires AutoHotkey v2.0
DetectHiddenWindows(true)
SetTitleMatchMode(2)
hw := WinExist("\raids.ahk ahk_class AutoHotkey")   ; (with the backslash: "quit_raids.ahk" itself contains "raids.ahk")
if hw {
    PostMessage(0x5555, 0, 0, , "ahk_id " hw)
    try FileAppend("sent quit`n", "*")   ; (started without a console there is no "*": the error box kept this script alive)
} else
    try FileAppend("raids.ahk not running`n", "*")
