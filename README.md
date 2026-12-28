# Forge mining macro (Roblox "The Forge")

## [Download the Forge app (Forge.zip)](https://github.com/lcs-ssangberg/forge-macro/releases/latest/download/Forge.zip)

Right-click `Forge.zip`, choose **Extract All**, and open **`Forge.exe`**. Nothing to install. (Not the green **Code** button: that is the source folder, without `Forge.exe`.)

Mines the Eclipse Temple rock field for you. It goes to the nearest rock (yellow Eclipse rocks first), mines it, sells EVERYTHING NOT FAVORITED at **Greedy Cey's** stall when your stash is full, and goes back to mining. It can run all night.

It only looks at the screen and presses keys and the mouse, like you would. It doesn't touch the Roblox client.

> **Use at your own risk.** this operates in a grey area of Roblox TOS and could technically be bannable if it were detectable. but its not cause its not doing anything to the client. still use at own risk

What's new: see the [update log](CHANGELOG.md).

Discord for logs and updates: https://discord.gg/sQjpr2Apt8 

## The Forge app (easiest: nothing to install)

**1.** Download [**`Forge.zip`**](https://github.com/lcs-ssangberg/forge-macro/releases/latest/download/Forge.zip), right-click it, choose **Extract All**, and open **`Forge.exe`** in the new folder. Windows may warn about an unknown app: **More info > Run anyway**. Then press **Add the icons** on the Home page: from then on you open Forge from your desktop or the Start menu.
**2.** Set up the game as in [Game setup](#game-setup).
**3.** On the **Macro** page pick mining or raids and press **Start**.

| Page | What it does |
|---|---|
| **Macro** | Starts and stops mining and boss + raids, and shows what the macro is doing |
| **Calculator** | Damage and health of your weapon, armor, accessories and Golemites, and where every stat comes from |
| **Optimizer** | The best whole build (gear, ores, runes, accessories, race) for damage, one big hit, gear score or survival, from every ore or only the ones you have |
| **Ranking** | The best build of every weapon type, for damage (macroing or playing yourself), one big hit, tank, balanced or gear score, ready-made or worked out with your own settings. Also every weapon in the same build: endgame, without the rarest ores, the bare weapon, or with your own gear |
| **Gear**, **Loot**, **Stats** | Your gear with its runes and traits, what every raid gave, and charts by day |
| **Guide**, **Settings** | Ores, races, runes, skills and stat caps; settings, messages, logs and updates |

The raids need Windows text recognition (OCR) for English (Settings > Time & language > Language & region). The calculator's numbers are estimates: they come from the wiki and from players, not from the game itself.

Prefer the source folder? Do the steps below, then open **`Forge app.bat`** or use the old launcher.

## Quick start (source folder)

**1. Download it.** On GitHub, click the green **Code** button, then **Download ZIP**. Right-click the ZIP and choose **Extract All**. Use the folder that has `Start.bat` in it (Windows sometimes puts a second folder of the same name inside the first).

**2. Double-click `Setup.bat`.** It checks everything the macros need, installs what it can, and prints a list of `[OK]` and `[X]` lines:

| It checks | Needed for | If it is missing |
|---|---|---|
| Python 3.12 or 3.13 | both macros | Setup.bat opens python.org: install it, tick **"Add python.exe to PATH"** on the first screen, then run Setup.bat again ([Python problems](#python-problems)) |
| The Python packages (opencv, numpy, ...) | both macros | Setup.bat installs them |
| AutoHotkey v2 (free) | the Raids macro only | Setup.bat installs it with winget, or tells you to download it from autohotkey.com |
| Windows text recognition (OCR) for English | the Raids macro only | Setup.bat tells you how to add it (Settings > Time & language > Language & region) |

Fix every `[X]` and run **Setup.bat** again until it says **"Everything is ready"**. (`python setup_macro.py check` only looks and installs nothing.)

**3. Set up the game** as in [Game setup](#game-setup) below. Takes a couple of minutes, and you only do it once.

**4. Go.** Mining: double-click **`launcher.pyw`** (or `Forge Macro launcher.bat`). In the window, pick a mode, press **Start**, then **Run / Pause**: Roblox comes to the front and the macro starts 2 s later. Or, without the window: double-click **`Start.bat`**, click into Roblox, and press **F6**. **Raids:** pick "Raids: boss + 4 raids + sell" in the same window and press **Start**, or double-click **`Start raids.bat`** (details in [Raids macro](#raids-macro-boss--4-raids)).

The launcher window also has:
- **Tools:** Test selling (one trip, with the gamepass if you use it), Test selling at Greedy Cey (walks there even with the gamepass), Test what it sees, Teach the break sound, Set up phone messages.
- **Export logs:** one zip on your Desktop with everything needed to look into a problem. Send it to whoever is helping you.
- **Send logs:** the same zip, sent straight to the macro maker's Discord channel. It asks for your name and what went wrong first. Nothing is sent unless you press it.
- **Update** and **Update to the test version**, and **Make a desktop shortcut**.
- **Settings:** selling with the gamepass or walking, the ore hunt's Ewalkerite close-ups and phone messages, the rock-spot map, sprinting, how often stats are printed, and the F6/F8 keys. Saved into `config.json`, everything else in it stays as it is.
- What the macro prints, live.

| Key | What it does |
|---|---|
| **F6** | Start or pause (you get 2 s to click into Roblox) |
| **F8** | Quit |

## Game setup

The macro finds things by their colour and shape, so the game has to look the way it did when the macro was made.

**In *Settings > Gameplay*:**

| Setting | Set to |
|---|---|
| Golems | **Hide All** |
| Show My Race Look | **Off** |
| Body Type | **Use My Avatar** |
| ~~Field of View~~ | ~~**Max** (slider all the way right)~~ |
| Dungeon Guides | **Off** |

<details>
<summary>Screenshots of where these settings are</summary>

The first picture shows where Field of View and Dungeon Guides are, but not the right values: use the table.

![Settings > Gameplay: Field of View, Dungeon Guides, Golems Hide All](docs/settings_gameplay_1.webp)

![Settings > Gameplay: Body Type Use My Avatar, Show My Race Look Off](docs/settings_gameplay_2.webp)
</details>

**Also:**
- **Roblox's graphics quality at the maximum** (Roblox menu > Settings > Graphics Quality: Manual, all the way up).
- **In the game's own settings, everything graphics-related off except *Detailed Textures*, which is on.** That means Effects, Other Players' Effects, Event Screen Effects, Admin Event Visuals and World Event Visuals off. With Detailed Textures on, the fossil ores show tan and brown instead of white, so a white ore in a close-up can only be Ewalkerite. You can then set `"hunt_ewalk_white_only": true` in `config.json` (under `"topdown"`) and the ore hunt keeps a rock for its white alone.
- **Hide all armour pieces.** A dark avatar works best.
- The **yin-yang pickaxe skin** if you have it.
- **Pickaxe in hotbar slot 1**, in your hand.

**Where to stand and the camera:**
- Stand on the **Eclipse Temple rock field**, near Greedy Cey's stall (the pink roof). Where you press F6 becomes "home".
- **Shift lock off.**
- Roblox **full screen** (F11) or a **maximized** window, not a smaller window.
- Close the quest list and the players list (TAB).
- Camera **looking straight down**, zoomed out, and turned so your screen looks like this (the stall up and to the right of you):

![The game set up for the macro: camera straight down over the rock field, character in the middle](example_view.jpg)

To check it can see everything, double-click **`Test what it sees.bat`**. It presses nothing and writes `topdown_debug.png` every second: open it and look for a red circle on the nearest rock, green circles on the other rocks and a cyan circle on you. F8 stops it.

## Other ways to run it

Each `.bat` file just runs a command, so you can also type the command in PowerShell (handy if Windows blocks `.bat` files).

| Double-click | What it does | Or type |
|---|---|---|
| `Start.bat` | Mines everything, yellow rocks first | `python forge_topdown.py` |
| `Start moon-only.bat` | Mines only the grey Moon rocks and leaves yellow ones for you | `python forge_topdown.py --moon-only` |
| `Start ore hunt.bat` | Mines yellow rocks only to half health and finishes just the ones showing a rare (violet/purple) ore | `python forge_topdown.py --ore-hunt` |
| `Start recording ores.bat` | Mines as usual and saves close-ups of every yellow rock | `python forge_topdown.py --record-ores` |
| `Test what it sees.bat` | Shows what it detects, presses nothing | `python forge_topdown.py --test` |
| `Setup.bat` | Checks and installs everything the macros need (Python packages, AutoHotkey v2, OCR): run it first, and again after an update if something is missing | `python setup_macro.py` |
| `Start raids.bat` | The raids macro: boss, then 4 raids, then sells, over and over (see below) | `ahk\watchdog.ahk --live --cycles 0` with AutoHotkey v2 |
| `Test what raids sees.bat` | Checks what the raids macro can read on your screen, presses nothing | `ahk\raids.ahk --check` with AutoHotkey v2 |
| `Test selling.bat` | Does one selling trip, then stops | `python forge_topdown.py --test-sell` |
| | One selling trip walking to Greedy Cey, even with the gamepass | `python forge_topdown.py --test-sell --walk` |
| `Send logs - raids.bat` | Something wrong with the **raids** macro: sends only its logs and screenshots (short, the important lines) to the macro maker's Discord | `python collect_logs.py --kind raids --send "name, what went wrong"` |
| `Send logs - mining.bat` | Something wrong with the **mining (Eclipse)** macro: sends only its logs and problem screenshots | `python collect_logs.py --kind mining --send "name, what went wrong"` |
| `Collect logs - raids.bat` / `Collect logs - mining.bat` | The same zips, saved on your Desktop to send by hand | `python collect_logs.py --kind raids` (or `mining`) |
| `Collect logs.bat` | The zip of logs to send when something's wrong | `python collect_logs.py` |
| `Send logs.bat` | The same zip, sent to the macro maker's Discord | `python collect_logs.py --send "name, what went wrong"` |
| `Set up phone messages.bat` | Phone messages, see below | `python forge_topdown.py --setup-phone` |
| `Update.bat` | Gets the newest version | `python update.py` |

**Sell-anywhere gamepass:** choose *Stash gamepass* in the launcher's Settings, or set `"method": "stash"` in the `topdown_sell` part of `config.json`. It then sells from the inventory (T) wherever it stands, and walks to Greedy Cey only if that fails. Favourited items are never sold.

## Raids macro (boss + 4 raids)

This is separate from the mining macro: it kills the boss (Asura's Temple), plays 4 raids in the Tower of Hell, goes back to the island, sells, and starts again. Run only one macro at a time. Turn on **Shift Lock Switch** in Roblox's own settings: the macro aims with it on the boss waves (without it, it aims the old way, which is slower to find the boss).

**What you need, once:**
1. **AutoHotkey v2** (free): download it from [autohotkey.com](https://www.autohotkey.com), choose v2, install with the default settings. (The mining macro doesn't need it.)
2. **The Python part is already installed** if the mining macro works: the raids macro uses it for selling.
3. **Windows text recognition (OCR) in English.** Windows has it if English is one of your Windows languages (*Settings > Time & language > Language & region*). The macro reads the game's menus by their text.

**Every time:**
1. Open Roblox, join The Forge and stand on the island. Make Roblox **fullscreen** (press **F11** in the game) and close any menus.
2. Double-click **`Start raids.bat`**. Roblox must stay in front: don't click on other windows or use the mouse and keyboard while it runs.
3. Press **F8** to stop it (it lets go of every key). It stops by itself after 8 hours.

**Things to know:**
- The boss opens every 10 minutes: the macro waits at the door for it. The 4 raids take about 14 minutes with the usual build; a damage buff in the game lasts 15 minutes.
- **Screen sizes:** tested at 2880x1800 and 1920x1080 (fullscreen). On other sizes it may not find the boss door's **E** prompt. Run **`Test what raids sees.bat`** with the game open (it presses nothing and lists what it can read), and if it says "no" for things that are on your screen, double-click **`Send logs - raids.bat`** (or **`Collect logs - raids.bat`** and send the zip by hand).
- The first time on a screen it also measures your mouse turning (about 10 seconds at the start, the camera spins a bit): your mouse and Roblox camera settings differ from other people's, and the boss door walk depends on turning exactly the right amount.
- Something wrong? Double-click **`Send logs - raids.bat`** (it sends only the raids macro's logs and screenshots, cut down to the important lines).

## Phone messages

With the free **ntfy** app you get a message when something goes wrong (a failed sale, a crash, Roblox not in front), stats every hour, and when it starts and stops. Double-click `Set up phone messages.bat`: it shows a private topic name to subscribe to in the app and sends a test message. Keep the topic name to yourself, since anyone who knows it can read the messages.

**Discord instead (or as well):** in Discord, open a channel's settings > Integrations > Webhooks > New Webhook > Copy Webhook URL. Then in the launcher's Tools tab press *Set up Discord messages* and paste it. The same messages go to that channel, and a test message is sent. The link is saved in `notify.json`, which isn't shared. Keep it to yourself, since anyone who has it can post in that channel. If the phone messages fail with "certificate has expired", Discord usually still works.

## Updating

Quit the macro (F8), then double-click **`Update.bat`**. Your own settings and files are kept, and anything it replaces that you had changed is copied to `backups/` first.

The launcher has the same thing under **Tools > Update**. If the top of the [update log](CHANGELOG.md) mentions something new that is needed (a program, a setting), double-click **`Setup.bat`** after updating: it checks everything again.

`Update dev.bat` gets the version that's still being worked on. Once you're on dev, keep using `Update dev.bat`; `Update.bat` takes you back to the shared version.

## Something not working?

When something goes wrong the macro saves screenshots of it. It prints where when it starts; normally that's `%LOCALAPPDATA%\ForgeMacro`. Paste that into File Explorer's address bar (the folder is hidden, so you won't find it by clicking). The `logs` folder there has a text file of everything it did, and `problems` has the screenshots.

<a id="python-problems"></a>
<details>
<summary><b>Python problems</b> ("python is not recognized", the Microsoft Store opens, ...)</summary>

Close every PowerShell window, open a new one and run `python --version`. It should print `Python 3.x.x`.

| You see | Fix |
|---|---|
| `'python' is not recognized` | Try `py --version`. If that works, write `py` instead of `python` everywhere. Otherwise add Python to PATH (below). |
| The Microsoft Store opens | Go to *Settings > Apps > Advanced app settings > App execution aliases* and turn off **python.exe** and **python3.exe** where they say **App Installer**. |
| `>>>` at the start of the line | You're inside Python. Type `exit()` and press Enter. |
| `pip` is not recognized | Use `python -m pip` instead of `pip`. |
| `No module named 'cv2'` (or another name) although the install worked | You have two Pythons and the packages went into the other one. The macro now installs them into the Python it runs with by itself (update first). If that fails, the launcher's window prints the exact install command for its Python: run that line. |
| Long red errors when installing packages | Your Python is too new. Install Python 3.13 and run the install again. |

**"Python install manager"** (Python 3.14 and newer): after installing, run `py install --configure` and answer **yes** about PATH.

**Adding Python to PATH by hand:** find Python's folder (`py -0p` lists it; it's usually under `C:\Users\<you>\AppData\Local\Programs\Python\`). Press the Windows key, type **environment variables**, open **"Edit environment variables for your account"**, click **Path**, then **Edit**. Add Python's folder, and the same folder with `\Scripts` on the end. Then open a new PowerShell window.

**Windows blocks the `.bat` files** (Smart App Control): type the commands from the table above instead. If you can't see `.bat` at the end of file names, turn on *View > Show > File name extensions*.
</details>

<details>
<summary><b>Selling doesn't work</b> (or you have a different screen size)</summary>

The macro was made on a 2880×1800 screen and adjusts itself to others, but selling depends on pictures of the game's menus and two saved click spots. First run `Test selling.bat` from the rock field and watch it. If it doesn't sell:

**1. Retake the pictures.** Get each thing on screen, run its command, switch to Roblox within 3 seconds, drag a tight box around it and press Enter.

| What | Command |
|---|---|
| The "Greedy Cey" name tag | `python capture_template.py templates/seller_name.png` |
| The **E** prompt at the seller | `python capture_template.py templates/e_prompt.png` |
| The "stash full" notification | `python capture_template.py templates/stash_full.png` |
| **1. ["Yes."]** after pressing E | `python capture_template.py templates/sell/1_yes.png` |
| **1. ["Deal."]** | `python capture_template.py templates/sell/4_deal.png` |
| The potion stand's "Purchase Prompt" | `python capture_template.py templates/potion_prompt.png` |
| Gamepass: the **Stash** tab (inventory, bottom left) | `python capture_template.py templates/stash/1_stash_tab.png` |
| Gamepass: **SELL** at the top of the Personal Stash | `python capture_template.py templates/stash/2_sell.png` |
| Gamepass: **YES** in "Do you want to sell these items...?" | `python capture_template.py templates/stash/3_yes.png` |
| Gamepass: the **X** of the Sell Items window | `python capture_template.py templates/stash/4_close.png` |
| Gamepass: **NO** in "Do you want to sell these items...?" | `python capture_template.py templates/stash/5_no.png` |

**2. Save the sell-menu buttons.** Open the sell menu by hand (talk to Greedy Cey, click Yes), run `python forge_topdown.py --set-sell-spots`, hover over each button it names and press F7.

**3. Test again** with `Test selling.bat`.
</details>

<details>
<summary><b>It misses rocks or wanders off</b></summary>

- Compare your screen with the example picture above, especially the zoom and which way the camera is turned.
- Run `Test what it sees.bat` and look at `topdown_debug.png`.
- If it walks into walls a lot, close any panels over the rock field.
- Check the graphics settings under *Game setup*: maximum Roblox graphics, and in the game's own settings everything off except Detailed Textures.
</details>

## More details

<details>
<summary><b>What it does on its own during long runs</b></summary>

- **Failed sale:** walks away from the stall and tries again. After 3 failures in a row it goes back to mining for a while (15 s, then longer each time, up to 2 minutes) and tries again at the next full stash.
- **Watchdog:** if nothing is mined or sold for 10 minutes, it resets: closes a stray potion prompt, points the camera down, takes the pickaxe out and walks back to the rock field.
- **Stuck on a wall:** if it walks for 4 s without moving, it steps back and goes around.
- **Pickaxe:** if 2 rocks in a row don't break, it presses 2 and then 1 so the pickaxe is in your hand.
- **Zoom check:** every 5 minutes it checks your character's size on screen, and tells you if the zoom has changed.
- **Camera turn:** after each sale it turns the camera back to how it was at the first sale. To pin an angle, line the camera up by hand, run `Test selling.bat` and copy the number from `camera reference: stall roof at … degrees` into `topdown_sell.camera_ref_deg` in `config.json`.
- **Stats:** every 10 minutes and when you pause or quit, it prints rocks per hour, sales and where the time went. Each run is also saved as a line in `runs.csv` (open it in Excel). Name a run with `python forge_topdown.py --label "my test"`.
- It keeps the last 30 logs, the last 25 problems and the last 40 screenshots (about 350 MB) in `%LOCALAPPDATA%\ForgeMacro`, outside this folder so OneDrive doesn't try to upload them. You can delete that folder any time.
</details>

<details>
<summary><b>Optional: the rock-break sound</b></summary>

The macro sees when a rock breaks. If it also knows the sound, it moves on a little sooner. Turn the game sound on and the music down, run `python forge_topdown.py --learn-break`, mine one rock until it breaks and press F7.
</details>

<details>
<summary><b>Settings in <code>config.json</code></b></summary>

Most settings don't need changing. Useful ones:

| Setting | What it does |
|---|---|
| `topdown.mine` | `"all"` (default), `"moon_only"`, or `"ore_hunt"`. |
| `mining.equip_key` | The pickaxe's hotbar key (default `1`). |
| `mining.other_slot_key` | Another hotbar key, pressed first to make sure the pickaxe comes out (default `2`). |
| `mining.max_mine_s` | Gives up on a rock after this many seconds (default 45). |
| `topdown_sell.method` | `"walk"` (default) or `"stash"` (sell-anywhere gamepass). |
| `topdown_sell.stash_fallback_walk` | If selling from the inventory fails, walk to Greedy Cey (default `true`). |
| `topdown_sell.sell_retries` | Retries of a failed sale before it goes back to mining (default 2). |
| `topdown_sell.camera_ref_deg` | A camera angle to turn back to after each sale (default: none). |
| `topdown.stats_every_min` | Minutes between stats summaries (default 10). |
| `topdown.watchdog_min` | Minutes with nothing mined or sold before the watchdog resets (default 10). |
| `topdown.wall_stuck_s` | Seconds without moving before it goes around (default 4). |
| `topdown.away_warn_s` | Seconds with another window in front before it tells you (default 120). |
| `topdown.rock_box` / `walk_box` | Where the rock field is, measured from the stall. Only change these if it wanders off the field. |
| `follow_roblox_window` | `true` (default): look only at the Roblox window. `false`: the whole monitor. |

`Update.bat` adds new settings to your `config.json` and keeps your own values.
</details>

<details>
<summary><b>What the files are</b></summary>

| File | What |
|---|---|
| `forge_topdown.py` | The macro. |
| `forge_macro.py` | Shared helpers (keys, screenshots, sound). |
| `config.json` | Settings. |
| `sell_spots.json` | Where the sell-menu buttons are on the screen. |
| `templates/` | The pictures it looks for. |
| `capture_template.py` | Takes a new picture for `templates/`. |
| `example_view.jpg` | What your screen should look like. |
| `docs/` | Pictures for this page. |
| `update.py` | The updater behind `Update.bat`. |
| `Forge app.bat` | The app: run the macro, calculator, optimizer, gear, loot, stats, settings and updates. `tools/build_app.py` makes the download with `Forge.exe`, which needs nothing installed (`forge_app.py`, `loot.py`, `app/`; the game data in `app/` is from forgewiki.org, CC BY-SA 4.0). |
| `launcher.pyw` | The launcher window (`Forge Macro launcher.bat` opens it too). |
| `notify.json` | Your phone-message settings (private, not shared). |
| `runs.csv` | Your stats, one line per run. |
| `backups/` | Files the updater replaced. |

**Which version do I have?** Run `(Get-FileHash forge_topdown.py).Hash` in the macro folder and compare it with someone who has the newest version. The "code version" the macro prints includes your own settings, so it differs for everyone.
</details>
