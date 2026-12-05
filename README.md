# Forge mining macro (Roblox "The Forge")

A screen-reading macro for the Eclipse Temple rock field. It looks at screenshots and presses keys and the mouse the way you would. It doesn't touch the Roblox client.

**What it does:**
- Mines the nearest rock, yellow Eclipse rocks first.
- Stays on the rock field and keeps away from the boss arena (left) and the brick floor (right).
- When the stash is full, walks to **Greedy Cey's** stall, sells everything and goes back to mining.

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
- **A black avatar if you can**, like the character in `example_view.jpg` below. The macro was made with a dark character, so a dark one is the least likely to be mistaken for a rock or an ore.

### Where to stand and the camera

- Stand **on the Eclipse Temple rock field**, near Greedy Cey's stall (the pink roof). The spot where you press F6 becomes "home", and the macro stays near it.
- **Shift lock OFF.**
- Camera **looking straight down** and zoomed out, so your character is small in the middle of the screen and you can see the rocks around you. Turn the camera so it matches the picture below: the stall is up and to the right of you with its roof at an angle, the long stone beam runs across the top right corner, and a big column comes down from the top middle.
- **Pickaxe in hotbar slot 1** and equipped (another slot: change `mining.equip_key` in `config.json`).
- Roblox **full screen** on your main monitor.

Your screen should look like this (`example_view.jpg` in this folder):

![The game set up for the macro: camera straight down over the rock field, character in the middle](example_view.jpg)

**Turn Dungeon Guides off** (*Settings > Gameplay*). The orange arrow with a distance ("64m") on the left of this picture is the Dungeon Guide: with it off, you won't see it.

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
| `Test what it sees.bat` | `python forge_topdown.py --test` |
| `Test selling.bat` | `python forge_topdown.py --test-sell` |
| `Update.bat` | `python update.py` |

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

**Which version do I have?** Run `(Get-FileHash forge_topdown.py).Hash` in the macro folder and compare it with someone who has the newest version. Don't compare the `code version` the macro prints when it starts: it includes your own `config.json`, so it's different for everyone.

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
| `docs/` | Pictures for this README (the in-game settings). |
| `*.bat` | Double-click files to start, test and update. |
| `update.py` | Downloads the newest version (`Update.bat`). |
| `backups/` | Files the updater replaced (made when you update). |

While running, it keeps the last 40 screenshots (about 350 MB) to help find problems. They go in `%LOCALAPPDATA%\ForgeMacro\td_frames` on your PC, outside this folder, so OneDrive or another sync app doesn't try to upload them nonstop. The macro prints the exact folder when it starts. You can delete that folder at any time.
