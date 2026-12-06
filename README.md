# Forge mining macro (Roblox "The Forge")

A screen-reading macro for the Eclipse Temple rock field. It looks at screenshots and presses keys and the mouse the way you would. It doesn't touch the Roblox client.

**What it does:**
- Mines the nearest rock, yellow Eclipse rocks first.
- Stays on the rock field and keeps away from the boss arena (left) and the brick floor (right).
- When the stash is full, walks to **Greedy Cey's** stall, sells everything and goes back to mining. With the **sell-anywhere gamepass**, it can sell from the inventory right where it stands instead (see below).

**What's new:** see the [update log](CHANGELOG.md).

> **Use at your own risk.** Roblox's rules don't allow automation, so running this can get your account banned.

## 1. Install (once)

### Get the files

1. On GitHub, click the green **Code** button, then **Download ZIP**.
2. Right-click the ZIP and choose **Extract All**.
3. Open the extracted folder. Windows often puts a second folder with the same name inside it. The right folder is the one that holds `forge_topdown.py`, `requirements.txt` and the `.bat` files. Every command below runs in that folder.

### Install Python

1. Download Python from [python.org/downloads](https://www.python.org/downloads/windows/). **Python 3.12 or 3.13** is safest. The very newest version can be too new for some of the packages the macro needs.
2. Run the installer:
   - **Classic installer:** on the first screen, tick **"Add python.exe to PATH"** at the bottom, then click *Install Now*.
   - **"Python install manager"** (Python 3.14 and newer): once it's done, open PowerShell and run `py install --configure`. Answer **yes** when it asks about adding Python to PATH.
3. Close every PowerShell window, open a new one and check:

```powershell
python --version
```

It should print `Python 3.x.x`. If it does, go on to *Install the packages*.

**What PATH is:** PATH is the list of folders Windows searches when you type a command. If Python's folder isn't on it, Windows says `'python' is not recognized`, even though Python is installed. Each PowerShell window reads the list when it opens, so after changing it, always open a **new** window.

**If it didn't work:**

| You see | Fix |
|---|---|
| `'python' is not recognized` | Try `py --version`. If that works, write `py` everywhere this guide says `python`. Otherwise, add Python to PATH by hand (below). |
| The Microsoft Store opens | Windows' fake shortcut is in the way. Go to *Settings > Apps > Advanced app settings > App execution aliases* and turn off **python.exe** and **python3.exe** where they say **App Installer**. Leave any that say *Python install manager* on. |
| `>>>` at the start of the line, or `NameError` | You're inside Python, not PowerShell. Type `exit()` and press Enter. Commands go in PowerShell, where the line starts with `PS C:\...>`. Never open `python.exe` from Python's own folder. |
| `pip` is not recognized | Use `python -m pip` instead of `pip`. It only needs `python` to work. |

**Adding Python to PATH by hand:**
1. Find Python's folder. If `py` works, `py -0p` lists it. Otherwise it's usually `C:\Users\<you>\AppData\Local\Python\pythoncore-3.xx-64` or `C:\Users\<you>\AppData\Local\Programs\Python\Python3xx`.
2. Press the Windows key, type **environment variables** and open **"Edit environment variables for your account"**.
3. In the top list, click **Path**, then **Edit**.
4. Click **New** and paste Python's folder. Click **New** again and paste the same folder with `\Scripts` on the end.
5. Click **OK** and **OK**, close every PowerShell window and check `python --version` in a new one.

### Install the packages

Open PowerShell in the macro folder: Shift + right-click inside the folder, then *Open in Terminal* or *Open PowerShell window here*. Then run:

```powershell
python -m pip install -r requirements.txt
```

It should end with `Successfully installed ...`. If it fails with long red build errors, your Python is too new for one of the packages. Install Python 3.13 and run it again.

**Smart App Control** (Windows 11) can block the double-click `.bat` files. You don't need them: each one only runs a command, and you can type the same command into PowerShell (they're listed under *Run* below). If you can't see the `.bat` files at all, File Explorer is probably hiding file extensions. Turn them on with *View > Show > File name extensions*.

## 2. Set up the game

The macro finds things by their colour and shape, so the game has to look like it did when the macro was made.

### In-game settings

Open the game's **Settings** (the gear), then **Gameplay**:

| Setting | Set to | Why |
|---|---|---|
| **Golems** | **Hide All** | Other players' golems get in the way and can look like rocks. |
| **Show My Race Look** | **Off** | Wings, tails, horns and halos change your character's shape. |
| **Body Type** | **Use My Avatar** | |
| **Field of View** | **Max** (slider all the way right) | A different field of view changes how big everything looks. |
| **Dungeon Guides** | **Off** | Its arrows and outlines draw over the ground. |

The first screenshot shows where Field of View and Dungeon Guides are, but not the right values: set those as in the table.

![Settings > Gameplay: Field of View, Dungeon Guides, Golems Hide All](docs/settings_gameplay_1.webp)

![Settings > Gameplay: Body Type Use My Avatar, Show My Race Look Off](docs/settings_gameplay_2.webp)

Also:
- **Graphics: potato** (the lowest graphics quality). The macro was made with it, and less detail on the ground means fewer things that look like rocks.
- **Pickaxe skin: yin-yang**, if you have it. The macro watches the rock while you mine, and a different pickaxe looks different while it swings.
- **Hide all armour pieces**, so your character is just your avatar. Armour changes your character's shape and colour.
- **A black avatar if you can.** The macro was made with a dark character, so a dark one is the least likely to be mistaken for a rock or an ore.

### Where to stand and the camera

- Stand **on the Eclipse Temple rock field**, near Greedy Cey's stall (the pink roof). The spot where you press F6 becomes "home", and the macro stays near it.
- **Shift lock OFF.**
- Camera **looking straight down** and zoomed out, so your character is small in the middle of the screen and you can see the rocks around you. Turn the camera so it matches the picture below: the stall is up and to the right of you with its roof at an angle, the long stone beam runs across the top right corner, and a big column comes down from the top middle.
- **Pickaxe in hotbar slot 1** and equipped (another slot: change `mining.equip_key` in `config.json`).
- Roblox **full screen** (F11) or a **maximized window** (the square button at the top right of the window). Not a smaller window: there the game's buttons and hotbar don't shrink with the window, so the macro can't find the sale buttons. The macro only looks at the Roblox window and finds it by itself. When it starts, it prints `[screen] watching the Roblox window: …`, with the size it sees and whether that's full screen.
- **Close panels you don't need**, like the quest list and the players list (TAB). They sit on top of the rock field.

Your screen should look like this (`example_view.jpg` in this folder):

![The game set up for the macro: camera straight down over the rock field, character in the middle](example_view.jpg)

**Turn Dungeon Guides off** (*Settings > Gameplay*). The orange arrow with a distance ("60m") on the left of this picture is the Dungeon Guide: with it off, you won't see it.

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

Other double-click files, and the command each one runs:

| Double-click | Or type |
|---|---|
| `Start.bat` | `python forge_topdown.py` |
| `Start moon-only.bat` | `python forge_topdown.py --moon-only` |
| `Test what it sees.bat` | `python forge_topdown.py --test` |
| `Test selling.bat` | `python forge_topdown.py --test-sell` |
| `Set up phone messages.bat` | `python forge_topdown.py --setup-phone` |
| `Update.bat` | `python update.py` |
| `Update dev.bat` | `python update.py dev` |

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

## Overnight runs

The macro looks after itself, and tells you when something goes wrong:

- **Log file:** everything it prints goes into a text file, one per run (the last 30 are kept).
- **Problem screenshots:** when something goes wrong, it saves the last 15 screenshots from before the problem plus one of that moment (the last 25 problems are kept).
- **Watchdog:** if nothing is mined or sold for 10 minutes of running, it resets. It closes a stray potion prompt, points the camera straight down, takes the pickaxe out and walks back to the middle of the rock field. It doesn't turn the camera sideways: the next sale at the stall does that.
- **Walking into a wall:** if it holds a direction for 4 seconds but the picture doesn't move (it's pushing into a wall or a column), it steps back, steps to the side (the other side each time) and carries on.
- **Pickaxe:** if 2 rocks in a row don't break, it presses **2** and then **1**, so the pickaxe is in your hand for sure.
- **Zoom check:** every 5 minutes it compares your character's size on screen with its size at the start of the run. If the zoom has clearly changed, it reports it, but it doesn't change the zoom itself.
- **Another window in front:** if Roblox isn't in front for 2 minutes, it reports it, and again when Roblox is back.

The log files and problem screenshots are on your PC in `%LOCALAPPDATA%\ForgeMacro\logs` and `%LOCALAPPDATA%\ForgeMacro\problems`. The macro prints both folders when it starts.

**Messages on your phone:** with the free **ntfy** app, you get a message:
- right away when something goes wrong: a failed sale, a watchdog reset, a crash, an emergency stop, or another window in front;
- every 60 minutes with the stats;
- when it starts and stops.

To turn them on, double-click `Set up phone messages.bat` (or run `python forge_topdown.py --setup-phone`). It shows a private topic name to subscribe to in the app and sends a test message. The settings are saved in `notify.json`, which isn't shared on GitHub. Keep the topic name to yourself, because anyone who knows it can read the messages. To change how often you get stats, edit `stats_every_min` in `notify.json`.

**Camera turn:** after each sale, the macro turns the camera back to how it was on the first sale of the run. To always use one angle you know is right, line the camera up perfectly by hand and run one sale (`Test selling.bat`). Then copy the number from the line `camera reference: stall roof at … degrees` into `topdown_sell.camera_ref_deg` in `config.json`. If the stall's roof seems more than 60° off (`topdown_sell.yaw_max_fix_deg`), it doesn't turn the camera at all: a sale can leave the camera turned 30–45°, but a reading that far off is of something else.

## Updating

Quit the macro (F8), then double-click **`Update.bat`** (or run `python update.py`). It downloads the newest version from GitHub.
- Your own files stay as they are: `config.json`, `sell_spots.json`, `notify.json`, `runs.csv` and your learned sounds.
- New settings are added to your `config.json`, and your own values are kept.
- Any file it replaces that you had changed (for example a picture you retook) is copied to `backups/<date time>/` first.

To get the version that's still being worked on (dev), double-click **`Update dev.bat`** (or run `python update.py dev`). `Update.bat` always gets the shared (main) version, so if you're on dev, use `Update dev.bat`.

**Which version do I have?** Run `(Get-FileHash forge_topdown.py).Hash` in the macro folder and compare it with someone who has the newest version. Don't compare the `code version` the macro prints when it starts: it includes your own `config.json`, so it's different for everyone.

## 5. Optional: the rock-break sound

The macro notices broken rocks by sight. If it also knows the sound a rock makes when it breaks, it moves on sooner:

```powershell
python forge_topdown.py --learn-break
```

Then mine one rock by hand until it breaks and press F7. Turn the game sound on and the music down.

## Other screen sizes

This was made on a **2880×1800** screen, and it adjusts to other screens by itself:
- It only looks at the Roblox window, so the taskbar, a window title bar or a second monitor don't get in the way. To make it use the whole monitor instead, set `"follow_roblox_window": false` in `config.json`.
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
| `topdown.watchdog_min` | Minutes of running with nothing mined or sold before the watchdog resets (default 10). |
| `topdown.wall_stuck_s` | Seconds of walking without moving before it steps back and around (default 4). |
| `topdown.camera_check_min` / `zoom_check_tol` | How often the zoom is checked (default every 5 min) and how big a change counts (default 0.3 = 30%). |
| `topdown.away_warn_s` | Seconds with another window in front before it tells you (default 120). |
| `mining.equip_key` | The pickaxe's hotbar key (default `1`). |
| `mining.other_slot_key` | Any other hotbar key, pressed before the pickaxe's to take it out for sure (default `2`). |
| `topdown_sell.camera_ref_deg` | A camera angle to always turn back to after a sale (default: none, see *Camera turn* above). |
| `topdown_sell.yaw_max_fix_deg` | A roof reading further off than this is ignored and the camera isn't turned (default 60). |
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
| `docs/` | Pictures for this README (the in-game settings). |
| `*.bat` | Double-click files to start, test, set up phone messages and update. |
| `update.py` | Downloads the newest version (`Update.bat` for main, `Update dev.bat` for dev). |
| `notify.json` | Your phone-message settings (made by `Set up phone messages.bat`, not shared). |
| `backups/` | Files the updater replaced (made when you update). |
| `runs.csv` | Your stats, one line per run (made the first time you run it). |

While running, it keeps the last 40 screenshots (about 350 MB) to help find problems. They go in `%LOCALAPPDATA%\ForgeMacro\td_frames` on your PC, outside this folder, so OneDrive or another sync app doesn't try to upload them nonstop. The macro prints the exact folder when it starts. You can delete that folder at any time.
