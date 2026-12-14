#Requires AutoHotkey v2.0
; Phase 0 of the raids work: take the screenshots by hand, one per step, named by step.
; Run it, switch to Roblox, play one manual cycle. Reads the screen only (no keys, no clicks sent).
;   F9   save a screenshot named after the NEXT step in the list, then move on to the one after
;   F10  save another shot of the SAME step again (a second angle, a later wave...)
;   F11  skip the next step (nothing saved)
;   F12  go back one step (the next F9 overwrites that step's shot)
;   Ctrl+F12  quit
; Shots go to research\raids\ in the macro folder as NN_name.png (more of one step: NN_name_2.png).
; Not #SingleInstance Force: it is its own script and must never replace the launcher's main.ahk.
#SingleInstance Off

ROOT := A_ScriptDir "\.."
OUTDIR := ROOT "\research\raids"
PYTHON := "python"

STEPS := [
    "spawn", "map_open", "travel_spot_on_map", "travel_confirm", "after_travel", "boss_door_view", "boss_setup_default", "boss_setup_difficulty_set", "boss_setup_enter_button", "boss_room_inside",
    "boss_alive", "boss_skip_button", "boss_dead", "ticket_count", "menu_open", "raid_menu", "party_size_default", "party_size_set_to_1", "raid_start_button",
    "wave_counter", "wave_1", "wave_8_boss", "wave_9_boss", "wave_10_boss", "won_screen_before_reveal", "reveal_all_button", "won_screen_revealed", "next_wave_button",
    "stash_full_message", "sell_menu", "death_screen", "out_of_tickets",
]
idx := 1
extra := Map()

ShowNext("ready")

F9:: {
    global idx
    if idx > STEPS.Length {
        Tip("all steps done (F12 = back, Ctrl+F12 = quit)")
        return
    }
    Save(idx, STEPS[idx], "")
    idx += 1
    ShowNext("saved")
}

F10:: {
    n := Max(1, idx - 1)
    extra[n] := extra.Has(n) ? extra[n] + 1 : 2
    Save(n, STEPS[n], "_" extra[n])
}

F11:: {
    global idx
    if idx <= STEPS.Length
        idx += 1
    ShowNext("skipped")
}

F12:: {
    global idx
    if idx > 1
        idx -= 1
    ShowNext("back")
}

; F7: a burst of 16 shots, 250 ms apart (~4 s), into research\raids\burst_HHmmss\: press it a moment BEFORE
; something animates (the won panel appearing, the Reveal All click...) to see the animation and how long it takes
F7:: {
    folder := OUTDIR "\burst_" FormatTime(, "HHmmss")
    ClearTip()
    try {
        RunWait(Format('"{1}" "{2}\capture_shot.py" "{3}" 16 250', PYTHON, ROOT, folder), ROOT, "Hide")
        Tip("burst saved: " folder)
    } catch as e {
        Tip("burst failed: " e.Message)
    }
}

^F12::ExitApp

Save(i, name, suffix) {
    file := OUTDIR "\" Format("{:02}", i) "_" name suffix ".png"
    DirCreate(OUTDIR)
    cmd := Format('"{1}" "{2}\capture_shot.py" "{3}"', PYTHON, ROOT, file)
    ClearTip()   ; the last tooltip must not be in the picture
    try {
        RunWait(cmd, ROOT, "Hide")
        Tip("saved " Format("{:02}", i) "_" name suffix)
    } catch as e {
        Tip("could not save: " e.Message)
    }
}

ShowNext(what) {
    Tip(what ".  next (F9): " (idx <= STEPS.Length ? Format("{:02}", idx) "_" STEPS[idx] : "none left"))
}

Tip(text) {
    ToolTip(text, 20, 20)   ; a tooltip is not a window that takes Roblox's focus
    SetTimer(ClearTip, -1500)
}

ClearTip() {   ; (a tooltip is drawn on top of the game, so it would show up in the screenshot)
    ToolTip()
    Sleep(150)   ; let the screen repaint before the picture is taken
}
