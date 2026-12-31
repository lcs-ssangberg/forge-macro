#Requires AutoHotkey v2.0
#Warn All, Off
; The "Guild boss only" loop (GuildOnly in ahk\guild.ahk) with the game and the PC faked: no keys, no windows.
; AutoHotkey64.exe /ErrorStdOut tests\test_guild_only.ahk | Out-String
#Include ..\ahk\raiddetect.ahk
#Include ..\ahk\guild.ahk
ROBLOX := "fake", gMode := "live", PULL_IDLE_MS := 120000, STEP_TIMEOUT_MS := 1000, LOGDIR := A_Temp, failStreak := 1
GUILD_DONE := A_Temp "\no such guild done", GUILD_MARK := A_Temp "\no such guild mark", GUILD_LOADOUT := 0, RAID_LOADOUT := 0, gGuildFile := ""
busy := false, front := false, open := true, naps := 0, did := ""
WinActive(*) => front
WinExist(*) => open
WinActivate(*) {
    global front := true, did
    did .= "front "
}
UserBusy() => busy
Alert(title, *) {
    global did .= InStr(did, title) ? "" : title "; "
}
Log(text) {
    global did .= InStr(text, "next boss is in") ? "wait " : ""
}
RejoinGame() {
    global open := true, did .= "rejoin "
}
CloseEvents() => 0
ReleaseAll() => 0
TapKey(*) => 0
Nap(*) => 0
RejoinNap(*) {
    global naps += 1
    if naps > 3
        throw Error("quit")
}
Act(what, key, *) {
    global did .= key " "
}
WaitStable(*) {
    throw Error("no game here")
}
At(mins) => Format("{:02}:{:02}", Mod(A_Hour * 60 + A_Min + mins, 1440) // 60, Mod(Mod(A_Hour * 60 + A_Min + mins, 1440), 60))

fails := 0
walk := ""
for t in [0, 4499, 4500, 5099, 5100, 5700, 6300, 6900]
    walk .= GuildKey(t)
if walk != "ddssawds"
    fails += 1, FileAppend("FAIL the walk to the boss: " walk "`n", "*")
walk := ""
for c in [[2000, 0, 0], [2600, 0.29, 2500], [3100, 0.04, 3000], [3600, -0.18, 3500], [4399, -0.18, 3500], [4400, -0.18, 3500], [5000, -0.18, 3500]]   ; as its name was read on 2026-12-31 15:01: right, straight on, back to the left, then the square
    walk .= GuildKey(c*)
if walk != "ddwaasa"
    fails += 1, FileAppend("FAIL to the boss by its name: " walk "`n", "*")
; name, minutes to the boss, using the PC?, Roblox in front?, Roblox open?, what has to happen
for c in [["far away: hands off", 60, false, false, true, "wait "],
          ["soon, nobody at the PC", 6, false, false, true, "front F4 Guild boss missed; F4 rejoin wait "],
          ["soon, Roblox closed", 6, false, false, false, "rejoin front F4 Guild boss missed; F4 rejoin wait "],
          ["soon, but you use the PC", 6, true, false, true, "Guild boss soon; wait "],
          ["soon, you are in the game", 6, true, true, true, "front F4 Guild boss missed; F4 rejoin wait "],
          ["no times", 9999, false, false, true, "Guild boss: no times; "]] {
    gGuildTimes := c[2] = 9999 ? [] : GuildTimes(At(c[2])), busy := c[3], front := c[4], open := c[5], naps := 0, did := "", guildWent := 0
    try GuildOnly()
    catch as e
        if e.Message != "quit"
            did .= "ERROR " e.Message " line " e.Line
    if did != c[6]
        fails += 1, FileAppend("FAIL " c[1] ": " did ", not " c[6] "`n", "*")
}
gGuildTimes := GuildTimes(At(-1)), guildWent := 0, GUILD_DONE := A_Temp "\guild_done_test.txt", FileOpen(GUILD_DONE, "w").Write("done")   ; a macro started a minute after the boss
if GuildDue(11)
    fails += 1, FileAppend("FAIL it would go again to a boss that is done`n", "*")
FileSetTime(DateAdd(A_Now, -350, "Minutes"), GUILD_DONE)
if !GuildDue(11)
    fails += 1, FileAppend("FAIL it would not go to the next boss`n", "*")
FileDelete(GUILD_DONE)
FileAppend(fails ? fails " failed`n" : "guild only: all right`n", "*")
ExitApp(fails ? 1 : 0)
