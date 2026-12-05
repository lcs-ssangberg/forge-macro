# Forge mining macro (Roblox "The Forge")

A screen-reading macro for the Eclipse Temple rock field. It looks at screenshots and presses keys and the mouse the way you would. It doesn't touch the Roblox client.

**What it does:**
- Mines the nearest rock, yellow Eclipse rocks first.
- Stays on the rock field and keeps away from the boss arena (left) and the brick floor (right).
- When the stash is full, walks to **Greedy Cey's** stall, sells everything and goes back to mining. With the **sell-anywhere gamepass**, it can sell from the inventory right where it stands instead (see below).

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

```powershell
python forge_topdown.py
```

- **F6** starts or pauses (you then have 2 s to click into Roblox).
- **F8** quits.
- Emergency stop: slam the mouse into the **top-left corner** of the screen.

It prints what it's doing (`[walk]`, `[mine]`, `[sell]` …).

**Selling with the sell-anywhere gamepass** (not tested in the game yet): by default the macro walks to Greedy Cey. If you have the gamepass, set `"method": "stash"` in the `topdown_sell` section of `config.json`. Then it presses **T**, clicks the **Stash** tab, then **SELL**, **Select matching**, **Sell** and **YES**, and presses **T** again to close the inventory. Favourited items can't be sold, so they're safe. If selling from the inventory fails, it walks to Greedy Cey anyway.

It never stops by itself, so it can run overnight. If a sale fails, it walks away from the stall and tries again. If 3 tries in a row fail, it resets: it walks back to the rock field, waits 15 s and goes back to mining. The next full stash starts a fresh selling trip. Each reset in a row waits 15 s longer, up to 2 minutes.

**Moon-only mode:** to mine only the grey Moon rocks and leave every yellow Eclipse rock alone (so you can mine those yourself), start it with:

```powershell
python forge_topdown.py --moon-only
```

It prints `MOON ONLY` when it starts. To make this the default, set `"mine": "moon_only"` in the `topdown` section of `config.json`.

**Stats:** every 10 minutes, and when you pause (F6) or quit (F8), it prints a summary:
- rocks mined (yellow and grey) and rocks per hour;
- average seconds per rock;
- rocks it gave up on or couldn't reach;
- sales, failed sales, resets after failed sales, and rocks per sale;
- how the time splits between mining, walking, looking around and selling.

Only the time it's actually running counts, not time paused or with another window in front.

Each run is also saved as one line in `runs.csv` in this folder. You can open it in Excel or Google Sheets to compare runs. The `version` column changes whenever the code or `config.json` changes, so you can tell which version made which run. To give a run a name, start it with:

```powershell
python forge_topdown.py --label "new walking test"
```

## 5. Optional: the rock-break sound

The macro notices broken rocks by sight. If it also knows the sound a rock makes when it breaks, it moves on sooner:

```powershell
python forge_topdown.py --learn-break
```

Then mine one rock by hand until it breaks and press F7. Turn the game sound on and the music down.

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
| Gamepass: the **Stash** tab, bottom left of the inventory (T) | `python capture_template.py templates/stash/1_stash_tab.png` |
| Gamepass: **SELL** at the top of the Personal Stash | `python capture_template.py templates/stash/2_sell.png` |
| Gamepass: **YES** in "Do you want to sell these items for …?" | `python capture_template.py templates/stash/3_yes.png` |
| Gamepass: the **X** of the Sell Items window | `python capture_template.py templates/stash/4_close.png` |
| Gamepass: **NO** in "Do you want to sell these items for …?" | `python capture_template.py templates/stash/5_no.png` |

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
| `topdown.mine` | `"all"` (default): every rock, yellow Eclipse rocks first. `"moon_only"`: only grey Moon rocks. |
| `topdown.stats_every_min` | Minutes between stats summaries (default 10). |
| `mining.equip_key` | The pickaxe's hotbar key (default `1`). |
| `mining.max_mine_s` | Gives up on a rock after this many seconds (default 45). |
| `topdown.rock_box` / `walk_box` | Where the rock field is, measured from the stall. Only change these if it wanders off the field or skips part of it. |
| `topdown.press_max_s` | How long it may spend walking into a rock before mining (default 1.5 s). |
| `topdown_sell.method` | `"walk"` (default): walk to Greedy Cey. `"stash"`: sell from the inventory with the sell-anywhere gamepass. |
| `topdown_sell.stash_fallback_walk` | If selling from the inventory fails, walk to Greedy Cey instead (default `true`). |
| `topdown_sell.zoom_more_steps` | Extra zoom-in steps before walking up to the seller (default 3; 0 turns it off). |
| `topdown_sell.sell_retries` | How many times a failed sale is retried before resetting (default 2). |
| `topdown_sell.reset_wait_s` / `reset_wait_max_s` | How long a reset waits before mining again: 15 s more for each reset in a row, at most 120 s. |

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
| `runs.csv` | Your stats, one line per run (made the first time you run it). |

While running, it keeps the last 40 screenshots (about 350 MB) to help find problems. They go in `%LOCALAPPDATA%\ForgeMacro\td_frames` on your PC, outside this folder, so OneDrive or another sync app doesn't try to upload them nonstop. The macro prints the exact folder when it starts. You can delete that folder at any time.
