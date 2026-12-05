# Forge mining macro (Roblox "The Forge")

A screen-reading macro for the Eclipse Temple rock field. It looks at screenshots and presses keys and the mouse the way you would. It doesn't touch the Roblox client.

**What it does:**
- Mines the nearest rock, yellow Eclipse rocks first.
- Stays on the rock field and keeps away from the boss arena (left) and the brick floor (right).
- When the stash is full, walks to **Greedy Cey's** stall, sells everything and goes back to mining.

**What's new:** see the [update log](CHANGELOG.md).

> **Use at your own risk.** Roblox's rules don't allow automation, so running this can get your account banned.

## 1. Install (once)

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/). Tick **"Add Python to PATH"** during setup.
2. Open PowerShell in this folder (Shift + right-click the folder > *Open in Terminal*), then run:

```powershell
pip install -r requirements.txt
```

## 2. Set up the game

- Stand **on the Eclipse Temple rock field**, near Greedy Cey's stall (the pink roof). The spot where you press F6 becomes "home", and the macro stays near it.
- **Shift lock OFF.**
- Camera **looking straight down** and zoomed out, so your character is small in the middle of the screen and you can see the rocks around you.
- **Pickaxe in hotbar slot 1** and equipped (another slot: change `mining.equip_key` in `config.json`).
- Roblox **full screen** on your main monitor.

Your screen should look like this (`example_view.jpg` in this folder):

![The game set up for the macro: camera straight down over the rock field, character in the middle](example_view.jpg)

## 3. Check what it sees (no keys pressed)

```powershell
python forge_topdown.py --test
```

It updates `topdown_debug.png` every second until you press F8. Open it. It should show:
- a **red circle** on the nearest rock;
- **green circles** on the other rocks;
- a **cyan circle** on your character.

If rocks are missed or the circles are on the wrong things, the zoom is probably different from `example_view.jpg`.

## 4. Run

Double-click **`Start.bat`** in this folder, or run:

```powershell
python forge_topdown.py
```

Other double-click files: `Test what it sees.bat`, `Test selling.bat` and `Update.bat`.

- **F6** starts or pauses (you then have 2 s to click into Roblox).
- **F8** quits.
- Emergency stop: slam the mouse into the **top-left corner** of the screen.

It prints what it's doing (`[walk]`, `[mine]`, `[sell]` …). If a sale fails 3 times in a row, it pauses so you can sell by hand. Press F6 to carry on.

## 5. Optional: the rock-break sound

The macro notices broken rocks by sight. If it also knows the sound a rock makes when it breaks, it moves on sooner:

```powershell
python forge_topdown.py --learn-break
```

Then mine one rock by hand until it breaks and press F7. Turn the game sound on and the music down.

## Updating

Quit the macro (F8), then double-click **`Update.bat`** (or run `python update.py`). It downloads the newest version from GitHub.
- Your own files stay as they are: `config.json`, `sell_spots.json`, `runs.csv` and your learned sounds.
- New settings are added to your `config.json`, and your own values are kept.
- Any file it replaces that you had changed (for example a picture you retook) is copied to `backups/<date time>/` first.

To get the version that's still being worked on, run `python update.py dev`.

## Other screen sizes

This was made on a **2880×1800** screen, and it adjusts to other screens by itself:
- Finding and mining rocks scales to your screen.
- Selling looks for pictures of the game's menus. On another screen it also tries those pictures resized to your screen. The first time it finds one, it prints `[screen] the game's menus are 0.60x the size...` and uses that size from then on.
- The sell-menu click spots are saved as fractions of the screen, so they carry over.

**Do a test first:** run `python forge_topdown.py --test-sell` once from the rock field and watch it sell. If it sells, you're done.

**Only if selling still fails on your screen**, redo the pictures and spots:

**1. Retake the pictures.** Get each thing on screen in the game, run its command, switch to Roblox within 3 seconds, drag a tight box around it and press Enter.

| What | Command |
|---|---|
| The "Greedy Cey" name tag above the seller | `python capture_template.py templates/seller_name.png` |
| The **E** prompt when you stand at the seller | `python capture_template.py templates/e_prompt.png` |
| The "stash full" notification | `python capture_template.py templates/stash_full.png` |
| The **1. ["Yes."]** option after pressing E | `python capture_template.py templates/sell/1_yes.png` |
| The **1. ["Deal."]** option | `python capture_template.py templates/sell/4_deal.png` |
| The potion stand's "Purchase Prompt" (sometimes opens by mistake) | `python capture_template.py templates/potion_prompt.png` |

**2. Save the sell-menu buttons.** Open the sell menu by hand (talk to Greedy Cey, click Yes), then run the command below. Hover over each button it names and press F7.

```powershell
python forge_topdown.py --set-sell-spots
```

**3. Test one selling trip** again from the rock field (it stops afterwards):

```powershell
python forge_topdown.py --test-sell
```

The potion prompt's **No** button is a fixed spot on the screen, `topdown_sell.potion_prompt.no_spot` in `config.json` (fractions of the screen width and height). Check it if a potion prompt ever stays open.

## Settings (`config.json`)

Most settings don't need changing. Useful ones:

| Setting | What it does |
|---|---|
| `mining.equip_key` | The pickaxe's hotbar key (default `1`). |
| `mining.max_mine_s` | Gives up on a rock after this many seconds (default 45). |
| `topdown.rock_box` / `walk_box` | Where the rock field is, measured from the stall. Only change these if it wanders off the field or skips part of it. |
| `topdown.press_max_s` | How long it may spend walking into a rock before mining (default 1.5 s). |
| `topdown_sell.zoom_more_steps` | Extra zoom-in steps before walking up to the seller (default 3; 0 turns it off). |
| `topdown_sell.sell_retries` | How many times a failed sale is retried before pausing (default 2). |

## Files

| File | What |
|---|---|
| `forge_topdown.py` | The macro: run this one. |
| `forge_macro.py` | Shared helpers (keys, screenshots, sound). It also has an older third-person mode, which is no longer maintained. |
| `config.json` | Settings. |
| `sell_spots.json` | Where the sell-menu buttons are on the screen. |
| `templates/` | The pictures it looks for. |
| `capture_template.py` | Takes a new picture for `templates/`. |
| `example_view.jpg` | What your game screen should look like. |
| `*.bat` | Double-click files to start, test and update. |
| `update.py` | Downloads the newest version (`Update.bat`). |
| `backups/` | Files the updater replaced (made when you update). |

While running, it keeps the last 40 screenshots (about 350 MB) to help find problems. They go in `%LOCALAPPDATA%\ForgeMacro\td_frames` on your PC, outside this folder, so OneDrive or another sync app doesn't try to upload them nonstop. The macro prints the exact folder when it starts. You can delete that folder at any time.
