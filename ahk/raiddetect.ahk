#Requires AutoHotkey v2.0
; What the raids script looks for on screen. One function per thing: each takes a Scan (raidlib.ahk) and returns the
; hit ({x, y, w, h, cx, cy}) or "". Regions are fractions of the game area [left, top, right, bottom], tuned on 2880x1800.
; Every region is kept tight on purpose: a short word like "Skip" or "NO" searched over the whole screen finds other
; text (it found the capture tooltip). tests/test_raid_detect.ahk checks every detector on every screenshot, wrong screens too.

HitEventsMenu(s) => s.Find("Dungeons", [0.18, 0.33, 0.32, 0.52])         ; the F3 menu's left list (y 0.45 at 2880x1800, 0.37 at 1920x1080: the list does not follow the centred-panel rule)
HitDailyClaim(s) => s.Find("CLAIM", [0.25, 0.50, 0.55, 0.75])          ; the Daily Rewards page's CLAIM button (gone once claimed)
HitMailbox(s) => s.Find("Mailbox", [0.20, 0.20, 0.40, 0.34])               ; the Mailbox window's title: it opens by itself on joining while there is an unclaimed gift, and hides the HUD
HitClaimAll(s) => s.Find("Claim All", [0.52, 0.20, 0.72, 0.34])          ; the Mailbox window's own button (left of its X)
HitAnyMenu(s) => HitEventsMenu(s) ? HitEventsMenu(s) : (HitTowerCard(s) ? HitTowerCard(s) : HitFindMatch(s))   ; the F3 window is open, whichever page it shows (its left list can be missed while it opens)
HitTowerCard(s) => s.Find("Tower of Hell", [0.40, 0.58, 0.74, 0.70])     ; the Dungeons page's card (3rd of 4 cards since the Frostbound Workshop dungeon, 12-19; it was 2nd of 3 before: 0.60 cut its text)
HitFindMatch(s) => s.Find("FIND MATCH", [0.62, 0.64, 0.82, 0.74])        ; the Tower of Hell page
HitSoloRun(s) => s.Find("SOLO RUN", [0.62, 0.68, 0.82, 0.76])            ; under FIND MATCH once the squad is 1
HitSquadLabel(s) => s.Find("SQUAD", [0.30, 0.64, 0.46, 0.74]) ? s.Find("SQUAD", [0.30, 0.64, 0.46, 0.74]) : s.FindRaw("i)^s[oq0]u[a4][do0]$", [0.30, 0.64, 0.46, 0.74])   ; the squad arrows sit just under it. At 1280x720 the OCR misreads the tiny label as SOUAD / SOUAO
HitEnemiesLeft(s) => s.FindRaw("i)^(e?ne-?m|emies)", [0.30, 0.02, 0.70, 0.12])    ; a raid has STARTED (unreadable on boss waves 8-10: a boss name covers it). The OCR read it as "NE-MIES LEFT" for 80 s on 2026-12-17 13:28 and the macro never attacked; as "ENEMIES EFT", "ENEM LEFT" 7 to 17 s in one start of ten (2026-12-30)
HitVictory(s) => s.Find("RAID VICTORY", [0.15, 0.10, 0.60, 0.25])        ; the won panel
HitBossHp(s) => s.FindRaw("\d{1,3},\d{3}", [0.28, 0.03, 0.74, 0.20])        ; a boss health bar is up (its "709,323 / 773,039"): raid waves 8-10, and the real boss
HitDisconnected(s) => s.Find("Disconnected", [0.25, 0.15, 0.75, 0.65])        ; Roblox's "Disconnected" message (templates/disconnected.png is the same word)
HitSignedOut(s) {   ; Roblox's own pages when nobody is signed in: the first one, the sign-in form and the one-time code (live, 2026-12-24)
    for words in ["Create Account", "Quick Sign", "Other sign", "Forgot Password", "One-Time Code"]
        if hit := s.Find(words, [0.3, 0.3, 0.7, 0.9])
            return hit
    return ""
}
HitFailed(s) => s.Find("RAID FAILED", [0.15, 0.10, 0.60, 0.25])          ; the lost panel (died: rewards already revealed, Retry + Go To Island)
HitRevealAll(s) => s.Find("Reveal All", [0.35, 0.75, 0.65, 0.90])
HitNoTicket(s) => s.Find("No Ticket", [0.12, 0.75, 0.42, 0.90])             ; the Retry button's place, once the last ticket is spent: "No Ticket"
HitNext(s) => HitRetry(s) ? HitRetry(s) : HitNoTicket(s)                      ; what the revealed panel shows there: Retry, or No Ticket
HitRetry(s) => s.Find("Retry", [0.12, 0.75, 0.42, 0.90])                 ; only there once everything is revealed
RetryMissed(s) => HitRetry(s) && !RegExMatch(s.text, "i)Retry\W{0,3}[1-9Il]\s*/")   ; Retry still shows and does not say (1/1): our click did not count (a second click on a counted one would take it back)
HitStashFull(s) => s.Find("filled all the available slots", [0, 0, 1, 1]) || s.Find("stash is full", [0, 0, 1, 1]) ; "You have filled all the available slots for Stash!"

HitGoToIsland(s) => s.Find("Island", [0.60, 0.75, 0.85, 0.90])           ; "Go To Island": leaves the raid (the OCR sometimes drops "Go To")

; ---- the camera's way to north (boss.ahk FaceNorth): T, the Shop tab, "Go to Race Menu", then Close. The shop has Robux buttons and the race menu has Reroll: only these
HitShopTab(s) => s.Find("Shop", [0.58, 0.69, 0.72, 0.77])                 ; the inventory's bottom tab bar (not the panel's title)
HitRaceMenuBtn(s) => s.Find("Race Menu", [0.20, 0.50, 0.40, 0.57])        ; "Go to Race Menu" in the shop
HitRaceOpen(s) => s.Find("Current Race", [0.38, 0.07, 0.62, 0.15])
HitRaceClose(s) => s.Find("Close", [0.84, 0.05, 0.99, 0.14])
; the quest NPC by the temple door has an E prompt too: his "Daily Quest / Kage" label is above it (the door's has a countdown). ex, ey: the E, as fractions
HitQuestNpc(s, ex, ey) => s.Find("Quest", [ex - 0.08, ey - 0.22, ex + 0.08, ey - 0.02]) ? true : (s.Find("Kage", [ex - 0.08, ey - 0.22, ex + 0.08, ey - 0.02]) ? true : false)
HitQuestTalk(s) => s.FindRaw("i)^this\W*$", [0.72, 0.63, 0.82, 0.69])      ; talking to that NPC: the end of his answer 3, "I have no part in this." (read as "no.part"; 1 and 2 go on to the quest)

; ---- the boss half
HitMapOpen(s) => s.FindRaw("i)^m[il1]n[il1]m[aeo]p$", [0.25, 0.18, 0.40, 0.28]) ? s.FindRaw("i)^m[il1]n[il1]m[aeo]p$", [0.25, 0.18, 0.40, 0.28]) : s.Find("waypoints to teleport", [0.55, 0.22, 0.82, 0.34])   ; the map window: its title (the world chat can run into it and merge with the word), else its "Click waypoints to teleport!" line (found at 1920x1080, 1280x720)
HitTeleportAsk(s) => s.Find("Do you want to teleport", [0.30, 0.45, 0.48, 0.54])   ; the question after clicking a waypoint
HitTeleportTarget(s) => s.Find("Asura's Temple", [0.30, 0.46, 0.50, 0.54])         ; ... naming where it would go
HitYes(s) => s.Find("YES", [0.30, 0.52, 0.40, 0.57])
; Where YES is when its letters aren't read: at a fixed place under the question, in units of the question's width (the same at 1920x1080 and 2880x1800)
YesByQuestion(q) => {cx: q.cx - Round(0.38 * q.w), cy: q.cy + Round(0.355 * q.w)}

; The scan once the question stands still ("look" makes a new scan). It slides in: read on the way, YES was up to 36 px below where it stops, and the click missed
SettledAsk(look, tries := 8) {
    prev := ""
    Loop tries {
        s := look(), q := HitTeleportAsk(s)
        if q && prev && Abs(q.cx - prev.cx) <= 3 && Abs(q.cy - prev.cy) <= 3
            break
        prev := q
    }
    return s
}

HitBossLobby(s) => s.Find("Lobby", [0.28, 0.21, 0.40, 0.31])                       ; the "Boss Lobby" window after E at the door ("Boss" alone is sometimes split off)
DIFF_REGION := [0.28, 0.49, 0.36, 0.55]                                            ; the big difficulty name (not the tiny tier labels)
HitDiffNormal(s) => s.Find("NORMAL", DIFF_REGION)
HitDiffMythic(s) => s.Find("MYTHIC", DIFF_REGION)
HitFightMythic(s) => s.Find("FIGHT MYTHIC", [0.62, 0.70, 0.78, 0.78])              ; "FIGHT · MYTHIC": only ever click this one
HitSkip(s) => s.Find("Skip", [0.40, 0.86, 0.60, 0.97])                              ; the cutscene's Skip button (bottom centre)
HitBossTicket(s) => s.Find("Raid Ticket", [0.0, 0.65, 0.25, 0.95])                 ; the loot toast that appears when the boss dies
HitTicketCap(s) => s.Find("Raid Tickets reached", [0.0, 0.65, 0.25, 0.95])         ; "Max Raid Tickets reached (7/7)": the other toast
HitBossBar(s) => s.Find("Incarnate", [0.30, 0.02, 0.70, 0.10])                     ; the boss's name over its health bar (gone once it is dead and you are back at spawn)

; the difficulty name now showing, as a hit ("" if unreadable): arrows sit DIFF_ARROW_DX (of the game width) either side of it
DiffLabel(s) {
    for name in ["NORMAL", "EPIC", "LEGENDARY", "MYTHIC"] {
        hit := s.Find(name, DIFF_REGION)
        if hit
            return {name: name, cx: hit.cx, cy: hit.cy}
    }
    return ""
}

CooldownShown(text) {   ; the seconds on a used skill's label, "" if none is read: "(18s)" also comes out as (18sj, (18" and (18' (270 of the 676 "misses" from 12-19 to 12-24 had fired)
    return RegExMatch(text, "\(([\dIlOo]{1,2})(?!\d)", &m) ? m[1] : ""
}

WaveNumber(s) {   ; the banner at the top centre ("CURRENT WAVE: 9"): the number, or 0 if this frame doesn't read it (one in five didn't: a boss name overlapped it)
    for ws in s.lines {
        for i, wd in ws {
            if wd.n = "wave" && i < ws.Length && wd.y < 0.09 * s.gh && wd.x > 0.35 * s.gw && wd.x < 0.65 * s.gw {
                if RegExMatch(ws[i + 1].r, "^\d{1,2}$") {
                    n := Integer(ws[i + 1].r)
                    if n >= 1 && n <= 10
                        return n
                }
            }
        }
    }
    return 0
}

; the guild boss (guild.ahk)
HitGuildIsland(s) => s.Find("Guild Island", [0.25, 0.64, 0.50, 0.78])          ; "Go to Guild Island" on the guild tab (F4)
HitMainWorld(s) => s.Find("Main World", [0.25, 0.64, 0.50, 0.78])              ; "Return to Main World" in its place: we are on the guild island
HitTravelBack(s) => s.Find("Return", [0.37, 0.53, 0.51, 0.62])                 ; "Travel back from Guild Island?" Return / Cancel, after "Return to Main World"
HitEquipments(s) => s.Find("Equipments", [0.28, 0.69, 0.42, 0.77])             ; the inventory's bottom tab bar
HitLoadouts(s) => s.Find("LOADOUTS", [0.76, 0.60, 0.90, 0.72])                 ; the title over the loadout buttons
HitLoadoutOn(s) => s.Find("EQUIPPED", [0.80, 0.69, 0.88, 0.78])                ; beside the race of the selected loadout, when it is on
HitEquip(s) => s.Find("Equip", [0.85, 0.69, 0.91, 0.77])
HitHudLevel(s) => s.Find("Level", [0.0, 0.88, 0.08, 0.97])                     ; "Level 350", bottom left: not on a loading screen
HitGuildBuff(s) => s.FindRaw("i)prismatic|^polar", [0, 0.65, 0.22, 0.92])   ; bottom left, from the first hit on: "Prismatic Shift: Blast Chip for 10s!" (purple), "Polar Shift: +10% Attack Speed for 10s!" (blue: Frost Star)
HitGuildTag(s) => s.FindRaw("i)fallen|guardi", [0.02, 0.2, 0.98, 0.6])   ; the name over the guild boss itself, not the one on its bar (read plain in 5 pictures of the fight of 2026-12-31 15:01)
HitGuildDead(s) => s.FindRaw("i)defeated|mailbox|got mail", [0, 0.65, 0.30, 0.95])   ; bottom left: "[EVIL] EVILS defeated the Fallen Guardian!", then "Guardian's Chest sent to your mailbox!" (live, 2026-12-28)
LoadoutAt(title, n, gw) => {cx: title.cx + Round((-0.0110 + 0.0255 * (n - 1)) * gw), cy: title.cy + Round(0.0193 * gw)}   ; button n, from the title
LOADOUT_EDGE := 18 / 2880      ; this far left of its middle a loadout button shows only its colour, not its number
LoadoutLit(rgb) => ((rgb >> 16) & 255) - (rgb & 255) > 15                      ; the selected button is gold, the others grey
GUILD_LATE_MIN := 2            ; still go this long after the time
GuildTimes(text) {   ; "2:00, 14:30" -> [120, 870], minutes of the day
    times := []
    for part in StrSplit(text, ",", " `t`r`n")
        if RegExMatch(part, "^(\d{1,2}):(\d\d)$", &m) && m[1] < 24 && m[2] < 60
            times.Push(m[1] * 60 + m[2])
    return times
}

GuildLoadouts(text) {   ; "2:00,boss 1,after 2" -> [1, 2]; 0 = leave the gear alone. A file from before this setting has only times: 1 and 2, as it was
    boss := RegExMatch(text, "i)\bboss (\d)", &m) ? Integer(m[1]) : 1
    after := RegExMatch(text, "i)\bafter (\d)", &m) ? Integer(m[1]) : 2
    return boss && after ? [boss, after] : [0, 0]
}

GuildNow(text, utc := A_NowUTC) {   ; the minute of the day on the clock the times were written in: "utc 540" = 540 minutes ahead of UTC (the user travels, 2026-12-29). A file without it: this PC's clock
    if RegExMatch(text, "i)\butc (-?\d+)", &m)
        return Mod(SubStr(utc, 9, 2) * 60 + SubStr(utc, 11, 2) + m[1] + 1440, 1440)
    return A_Hour * 60 + A_Min
}

GuildIn(times, now) {   ; minutes until the next boss (below 0: it was due just now), 9999 without times
    best := 9999
    for t in times
        best := Min(best, Mod(t - now + GUILD_LATE_MIN + 1440, 1440) - GUILD_LATE_MIN)
    return best
}

; "not enough raid tickets": a GUESS at the wording (the first time it happens, raids.log shows the real text and no_tickets.png the frame).
; Whole words only, and the test checks it stays silent on every screenshot (the loot toast "Raid Ticket x1" must not trigger it).
NO_TICKETS_RE := "i)\b(not enough|insufficient|don't have|do not have|no)\b[^|]{0,40}\braid tickets?\b|\braid tickets?\b[^|]{0,30}\b(required|needed)\b"

SQUAD_ARROW_DY := 44 / 2880   ; the squad "<" arrow: this far (of the game WIDTH: the UI scales with width) under the word SQUAD
DIFF_ARROW_DX := 181 / 2880   ; the difficulty ">" arrow: this far (of the game width) to the right of its name
MAILBOX_X_DX := 657 / 1440    ; the Mailbox window's X: this far (of the game width) to the right of its title
MAP_ICON := [1118 / 2880, 800 / 1800]   ; Asura's Temple on the open map (the map window always opens in the same place)

DETECTORS := [
    ["Mailbox", HitMailbox], ["ClaimAll", HitClaimAll], ["EventsMenu", HitEventsMenu], ["DailyClaim", HitDailyClaim], ["TowerCard", HitTowerCard], ["FindMatch", HitFindMatch],
    ["SoloRun", HitSoloRun], ["SquadLabel", HitSquadLabel], ["EnemiesLeft", HitEnemiesLeft],
    ["Victory", HitVictory], ["Failed", HitFailed], ["Disconnected", HitDisconnected], ["SignedOut", HitSignedOut], ["BossHp", HitBossHp], ["RevealAll", HitRevealAll], ["Retry", HitRetry], ["NoTicket", HitNoTicket], ["StashFull", HitStashFull],
    ["GoToIsland", HitGoToIsland], ["MapOpen", HitMapOpen], ["QuestTalk", HitQuestTalk], ["TeleportAsk", HitTeleportAsk],
    ["TeleportTarget", HitTeleportTarget], ["Yes", HitYes], ["BossLobby", HitBossLobby],
    ["ShopTab", HitShopTab], ["RaceMenuBtn", HitRaceMenuBtn], ["RaceOpen", HitRaceOpen], ["RaceClose", HitRaceClose],
    ["DiffNormal", HitDiffNormal], ["DiffMythic", HitDiffMythic], ["FightMythic", HitFightMythic],
    ["Skip", HitSkip], ["BossTicket", HitBossTicket], ["TicketCap", HitTicketCap], ["BossBar", HitBossBar],
    ["GuildIsland", HitGuildIsland], ["MainWorld", HitMainWorld], ["Loadouts", HitLoadouts], ["LoadoutOn", HitLoadoutOn], ["Equip", HitEquip], ["GuildBuff", HitGuildBuff], ["GuildDead", HitGuildDead],
]
