#Requires AutoHotkey v2.0
#SingleInstance Off
#Include ..\ahk\raidlib.ahk
#Include ..\ahk\raiddetect.ahk
; Runs every raid detector (ahk/raiddetect.ahk) over the screenshots in research\raids and compares with what is
; really on each one: a detector must fire where its thing is AND stay silent everywhere else.
; Reads files only (no screen, no input). Run from PowerShell:
;   AutoHotkey64.exe tests\test_raid_detect.ahk | Out-String        (or only the screenshots of part 2 of 4: ... test_raid_detect.ahk 2 4 | Out-String, to run the parts beside each other)
; (The shots were OCR'd whole here; the live script OCRs the same words on the real screen - first live run: raids.ahk --check.)

DIR := EnvGet("FORGE_SHOTS") ? EnvGet("FORGE_SHOTS") : A_ScriptDir "\..\research\raids\"   ; (FORGE_SHOTS / FORGE_SHOT_W / FORGE_SHOT_H: the same shots resized, to test another resolution)
SHOT_W := EnvGet("FORGE_SHOT_W") ? Integer(EnvGet("FORGE_SHOT_W")) : 2880
SHOT_H := EnvGet("FORGE_SHOT_H") ? Integer(EnvGet("FORGE_SHOT_H")) : 1800
; shot -> the detectors that must fire. Everything not listed must be silent.
EXPECT := Map(
    "33_mailbox_synth.png", ["Mailbox", "ClaimAll"],
    "40_guild_defeated.jpg", ["GuildDead"], "41_guild_chest.jpg", ["GuildDead"], "42_guild_bar_unread.jpg", [],   ; (42: the boss lives, its bar is not read)
    "01_spawn.png", [], "02_map_open.png", ["MapOpen"],
    "03_travel_spot_on_map.png", ["MapOpen", "TeleportAsk", "TeleportTarget", "Yes"],
    "04_travel_confirm.png", ["MapOpen", "TeleportAsk", "TeleportTarget", "Yes"],
    "05_after_travel.png", [], "06_boss_door_view.png", [],
    "07_boss_setup_default.png", ["BossLobby", "DiffNormal"],
    "08_boss_setup_difficulty_set.png", ["BossLobby", "DiffMythic", "FightMythic"],
    "09_boss_setup_enter_button.png", ["BossLobby", "DiffMythic", "FightMythic"],
    "10_boss_room_inside.png", ["BossBar", "BossHp"],
    "11_boss_alive.png", ["Skip"], "12_boss_skip_button.png", ["Skip"],
    "13_boss_dead.png", ["BossTicket", "TicketCap", "BossBar", "BossHp", "GuildBuff"],
    "15_menu_open.png", ["EventsMenu"],
    "15_menu_open_2.png", ["EventsMenu", "TowerCard"],
    "15_menu_open_3.png", ["EventsMenu", "FindMatch", "SquadLabel"],
    "17_party_size_default.png", ["EventsMenu", "FindMatch", "SquadLabel"],
    "18_party_size_set_to_1.png", ["EventsMenu", "FindMatch", "SquadLabel", "SoloRun"],
    "19_raid_start_button.png", ["EventsMenu", "FindMatch", "SquadLabel", "SoloRun"],
    ; waves 8-10: the boss's name is drawn over "ENEMIES LEFT" and the OCR reads only fragments (no scale fixes it), so
    ; EnemiesLeft only confirms that a raid STARTED (wave 1 reads clean); the fight ends on Victory alone.
    "20_wave_counter.png", ["EnemiesLeft"], "22_wave_8_boss.png", ["BossHp"],
    "23_wave_9_boss.png", ["BossHp"], "24_wave_10_boss.png", ["EnemiesLeft", "BossHp", "GuildBuff"],
    "25_won_screen_before_reveal.png", ["Victory", "RevealAll"],
    "25_won_screen_before_reveal_2.png", ["Victory", "RevealAll"],
    "28_raid_failed.png", ["Failed", "Retry", "GoToIsland"],
    "31_disconnected_synth.png", ["Disconnected"],   ; (templates/disconnected.png pasted into the spawn shot)
    "35_sign_in_code.png", ["SignedOut"], "34_signed_out.png", ["SignedOut"],   ; (live, 2026-12-24)
    "30_no_ticket_panel.png", ["Victory", "NoTicket", "GoToIsland"],   ; (a live frame: the last raid with no ticket left for a Retry)
    "32_daily_reward_over_raid.png", ["EventsMenu", "DailyClaim", "GuildBuff"],   ; (a live frame, 2026-12-21: the window that hid RAID VICTORY)
    ; the stash-full message (templates/stash_full.png) pasted into a menu shot and a wave shot at its own size:
    "29_stash_full_synth_center.png", ["EventsMenu", "FindMatch", "SquadLabel", "SoloRun", "StashFull"],   ; (built on shot 18)
    "29_stash_full_synth_upper.png", ["EnemiesLeft", "StashFull"],   ; (built on shot 20)
    "..\guild\01_guild_tab.png", ["GuildIsland"], "..\guild\08_guild_tab_on_island.png", ["MainWorld"], "..\guild\06_island_spawn.png", [], "..\guild\09_quest_talk.png", ["QuestTalk"],
    "..\guild\asura\20_09515ms.jpg", ["BossHp"], "..\guild\asura\23_11016ms.jpg", ["BossBar", "BossHp", "GuildBuff"], "..\guild\asura\53_26040ms.jpg", ["BossBar", "BossHp", "GuildBuff"],
    "..\guild\02_equipments.png", ["ShopTab", "Loadouts", "LoadoutOn", "Equip"],
    "..\guild\03_loadout2.png", ["ShopTab", "Loadouts", "Equip"], "..\guild\04_loadout3.png", ["ShopTab", "Loadouts", "Equip"],
    "26_reveal_all_button.png", ["Victory", "Retry", "GoToIsland"], "27_won_screen_revealed.png", ["Victory", "Retry", "GoToIsland"],
)

; the banner number: what each shot must read (0 = not read). Wave 8's own banner is overlapped by the boss name, so 0 is allowed there.
WAVES := Map("20_wave_counter.png", [2], "29_stash_full_synth_upper.png", [2], "22_wave_8_boss.png", [0, 8], "23_wave_9_boss.png", [9], "24_wave_10_boss.png", [10])

fails := 0, checks := 0, report := ""
; the skill's cooldown label, as the OCR really wrote it (raids.log)
for text, want in Map("Unstoppable Force (18s) Block", "18", "Unstoppable Force (18sj Emotes", "18", 'Unstoppable Force (18")! Block', "18", "Unstoppable Force (18')", "18", "Force (Ils)", "Il",
    "Miner Totem I x14 X Dash Unstoppable Force Attack", "", "Unstoppable Forcel(.l yjl", "", "(123 / 456)", "") {
    checks += 1
    if CooldownShown(text) != want {
        fails += 1
        report .= "FAIL cooldown label: " text " -> " CooldownShown(text) "`n"
    }
}
for shot, want in EXPECT {
    if A_Args.Length = 2 && Mod(A_Index, A_Args[2]) != A_Args[1] - 1
        continue
    if !FileExist(DIR shot) {
        report .= "skip (no file) " shot "`n"
        continue
    }
    s := Scan.File(DIR shot, SHOT_W, SHOT_H)
    checks += 1
    if RegExMatch(s.text, NO_TICKETS_RE) {   ; the "no tickets" pattern must never fire on a normal screen
        fails += 1
        report .= "FAIL " shot ": the no-tickets pattern fired on a normal screen`n"
    }
    wn := WaveNumber(s), okWave := false
    for w in (WAVES.Has(shot) ? WAVES[shot] : [0])
        if w = wn
            okWave := true
    checks += 1
    if !okWave {
        fails += 1
        report .= "FAIL " shot ": WaveNumber read " wn "`n"
    }
    if (q := HitTeleportAsk(s)) && (y := HitYes(s)) {   ; the fallback click (YES not read) must land on the button
        p := YesByQuestion(q), checks += 1
        if Abs(p.cx - y.cx) > 0.015 * SHOT_W || Abs(p.cy - y.cy) > 0.006 * SHOT_W {
            fails += 1
            report .= Format("FAIL {1}: YesByQuestion ({2},{3}) is not on YES ({4},{5})`n", shot, p.cx, p.cy, y.cx, y.cy)
        }
    }
    for d in DETECTORS {
        name := d[1], hit := d[2](s)
        shouldFire := false
        for w in want
            if w = name
                shouldFire := true
        checks += 1
        if (hit != "") != shouldFire {
            fails += 1
            report .= Format("FAIL {1}: {2} {3}`n", shot, name, shouldFire ? "did not fire" : "fired but should be silent (at " hit.cx "," hit.cy ")")
        }
    }
}
; the teleport question slides in (y of the question per look, 0 = not read): the scan to click on is the first one where it stands still
for c in [[[900, 880, 866, 865], 865], [[0, 900, 865, 865], 865], [[865, 0, 865, 865], 865], [[865, 0], 0]] {
    ys := c[1]
    got := HitTeleportAsk(SettledAsk(() => FakeAsk(ys.Length > 1 ? ys.RemoveAt(1) : ys[1]))), checks += 1
    if (got ? got.cy : 0) != c[2] {
        fails += 1
        report .= "FAIL SettledAsk case " A_Index ": " (got ? got.cy : "no question") ", not " c[2] "`n"
    }
}
; the loadout buttons: only the selected one is gold where LoadoutAt says it is
for n, shot in ["02_equipments.png", "03_loadout2.png", "04_loadout3.png"] {
    if SHOT_W != 2880 || !FileExist(DIR "..\guild\" shot)
        continue
    Gdip()
    DllCall("gdiplus\GdipCreateBitmapFromFile", "wstr", DIR "..\guild\" shot, "ptr*", &pic := 0)
    title := HitLoadouts(Scan.File(DIR "..\guild\" shot))
    Loop 3 {
        at := LoadoutAt(title, A_Index, 2880), checks += 1
        DllCall("gdiplus\GdipBitmapGetPixel", "ptr", pic, "int", at.cx - Round(LOADOUT_EDGE * 2880), "int", at.cy, "uint*", &rgb := 0)
        if LoadoutLit(rgb) != (A_Index = n) {
            fails += 1
            report .= Format("FAIL {1}: loadout {2} reads {3:06X}`n", shot, A_Index, rgb & 0xFFFFFF)
        }
    }
    DllCall("gdiplus\GdipDisposeImage", "ptr", pic)
}
; the victory panel still open because the click on Retry was not taken (2026-12-29)
if SHOT_W = 2880 && FileExist(DIR "retry_missed.png") {
    s := Scan.File(DIR "retry_missed.png"), missed := RetryMissed(s), checks += 1
    s.text := RegExReplace(s.text, "i)(Retry\W{0,3})[0O]\s*/", "${1}1/")
    if !missed || RetryMissed(s) {
        fails += 1
        report .= "FAIL RetryMissed`n"
    }
}
; the guild boss's clock: [times, minutes now, minutes until the next one]
for c in [["2:00,8:00,14:00,20:00", 113, 7], ["2:00,8:00,14:00,20:00", 1435, 125], ["2:00, 8:00", 121, -1], ["2:00, 8:00", 123, 357], ["0:00", 1439, 1], ["0:00", 1, -1], ["25:00, x", 0, 9999], ["", 0, 9999]] {
    got := GuildIn(GuildTimes(c[1]), c[2]), checks += 1
    if got != c[3] {
        fails += 1
        report .= "FAIL GuildIn " c[1] " at " c[2] ": " got ", not " c[3] "`n"
    }
}
for c in [["2:00,8:00", 1, 2], ["2:00,20:00,boss 3,after 4", 3, 4], ["2:00,boss 0,after 0", 0, 0], ["2:00,boss 3,after 0", 0, 0]] {
    got := GuildLoadouts(c[1]), checks += 1
    if got[1] != c[2] || got[2] != c[3] {
        fails += 1
        report .= "FAIL GuildLoadouts " c[1] ": " got[1] " " got[2] "`n"
    }
}
; [the file, UTC, the minute on the file's clock]: Hong Kong 20:00 = 12:00 UTC, also with the PC in Tokyo; west of UTC; over midnight
for c in [["20:00,utc 480", "20261229115500", 1195], ["7:00,boss 1,after 2,utc -300", "20261229020000", 1260], ["9:00,utc 540", "20261229233000", 510], ["2:00", A_NowUTC, A_Hour * 60 + A_Min]] {
    got := GuildNow(c[1], c[2]), checks += 1
    if got != c[3] || GuildTimes(c[1]).Length != 1 {
        fails += 1
        report .= "FAIL GuildNow " c[1] " at " c[2] ": " got ", not " c[3] "`n"
    }
}
if GuildTimes("2:00,20:00,boss 3,after 4").Length != 2
    fails += 1, report .= "FAIL GuildTimes with loadouts`n"
FakeAsk(y) => {Find: (p*) => y ? {cx: 1100, cy: y} : ""}
FileAppend(report . Format("{1} checks, {2} failed`n", checks, fails), "*")
ExitApp(fails ? 1 : 0)
