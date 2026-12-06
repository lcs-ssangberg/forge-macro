# Update log

What changed in each version, newest first. To get the newest version, double-click `Update.bat` (see *Updating* in the README).

- **main** is the shared version, tested in the game.
- **dev** is the version being worked on. It goes to main once it has been tested.

## Coming next (dev, being tested)

- **The pop-up reader knows Ewalkerite.** Its name is pink, which used to be read as Divine purple. Now a pink row is reported as Ewalkerite, with an "Ewalkerite!" phone message, even for a rock the hunt didn't keep for violet. A red row now says "Invertite or Merfarukite", since both are red.
- **Ore hunt: finds Ewalkerite.** Ewalkerite (a white ghost with violet-pink horns and red glasses) never got kept: from the normal camera height its horns are only a few pixels, too few for the violet rule. Now, when a half-mined rock shows a bright-white ore, or red right next to a white one, the hunt zooms the camera in 12 steps. It saves a sharp picture in `%LOCALAPPDATA%\ForgeMacro\ghost_zoom` and zooms back out by the same 12 steps. If the picture shows violet-pink horns touching a white body, it finishes the rock ("Ewalkerite: finishing it" in the log). That works even when a disk lies over most of the ghost. The first Ewalkerite caught this way had 498 horn pixels, and the macro needs 150. The white disks and round white ores it also zooms in on had none. Merfarukite (blue-violet with red, not wanted) doesn't pass: the horns have no blue-violet in them. Rocks it zoomed in on are tagged `_GHOST` in `ore_shots`. Turn the zooming off with `"hunt_ghost": false`.
- **Rock-spot map.** Rocks only spawn on fixed spots. Each time the stall is in view, the macro now notes where the rocks are, measured from the stall (in `%LOCALAPPDATA%\ForgeMacro\rock_map`). At every start it builds a map of the spots from those notes; on a new PC that takes a few runs. With the map it:
  - corrects where it thinks it is from the rocks in view, between stall sightings;
  - ignores "rocks" that sit far from every spot in a part of the field it knows well (the base of the big pillar used to look like one);
  - remembers which spot it left half-mined, even after walking around;
  - walks toward a spot out of view when there's nothing to mine on screen.
  Each ignored "rock" is saved as a picture in `map_shots`, so wrong calls can be checked. Turn the map off with `"use_map": false`.- **Collect logs** (`Collect logs.bat`): when something doesn't work, double-click it and send the zip it puts on your Desktop. It holds the newest logs, problem screenshots and debug frames, your config.json and sell_spots.json, and your screen size and Windows scaling. Your phone-message settings are not included.

## 2026-12-06 (main)

- **Fixed: selling with the sell-anywhere gamepass.** With `"method": "stash"`, the macro never found the "Select matching" button in the Sell Items window, so every sale gave up and walked to Greedy Cey instead. It now finds the button, and the whole sale happens from the inventory in about 14 seconds. If an inventory button is ever missed again, a screenshot of the screen is saved in the problems folder.
- **Fixed: the ore hunt stopped right after a good rock.** Counting a correct "right call" in the run summary crashed the macro, because that count had never been set up. All the new counts are set up now, and a missing count can no longer stop a run.
- **No more mining the terrain.** A thin sliver off the edge of the big boulders at the bottom of the field could look like a small rock, and the macro swung at it for 45 seconds. Small shapes that are really the edge of something huge are now ignored.
- **Recording ores** (`Start recording ores.bat` or `--record-ores`): mines as usual, and saves close-ups of every yellow rock while it's mined, in `%LOCALAPPDATA%\ForgeMacro\ore_shots`. It's the first step toward an ore-hunting mode that half-mines yellow rocks and only finishes the ones with the ore you want.
- **Ore hunt, test version** (`Start ore hunt.bat` or `--ore-hunt`): mines yellow rocks only to half health (when the round ring breaks into a jagged shell, at about 5–7 s) and looks at the ores inside. Rocks with violet, purple or pink on them (Aidaite's fox, Fireatackkite's witch hat, Ewalkerite's horns) are finished; the rest are left half-mined and tried again after 45 s, once they've healed with new ores. Grey rocks are mined as usual. Every yellow rock is recorded and tagged `_KEPT` or `_LEFT`, and a finished one also gets a picture of its pop-up, so the colour rule can be checked. Half-mined rocks don't count toward pity.
- **Ore hunt: no more finishing rocks it lost sight of.** When a yellow rock's shell breaks open, it can stop looking like a rock for a few seconds. The hunt only looked at the rock while it was seen, so it never decided and mined the rock all the way (4 of 16 yellow rocks in the first test). It now keeps watching the rock's last spot and decides anyway. A yellow rock that's already half-mined when it gets there (a broken shell from the start, not healed yet) is judged straight away, instead of waiting for a round ring that never breaks. And at half health it now stops swinging while it looks at the ores: swinging on through those ~2 seconds hit one rock so close to breaking that it broke anyway after the macro walked off.
- **Recording only real yellow rocks:** a grey rock next to a yellow one is no longer recorded as yellow (the hit sparks are yellow).
- **Faster selling.** Walking up under "Greedy Cey" could take 25 seconds of tiny steps back and forth, when it was already in the right place. Now, when the camera jumps in (walking in under the stall's eaves blocks the camera's view), it stops walking and zooms in step by step. It presses E only once Cey's E prompt has shown twice in a row, not the moment it flickers into view.
- **Faster mining start.** Before each rock it used to walk into the rock for up to 1.5 seconds before swinging, even when it was already touching it. Now, when it's already touching the rock, it starts swinging right away and walks the last bit in while mining. That saves about 1.4 seconds a rock. To go back to walking in first, set `"swing_gap_px": -1` in `config.json`.
- **Last-resort reset.** If the watchdog has to reset twice in a row (nothing mined or sold for 10 minutes, twice), walking home clearly isn't working. It then resets your character (Esc, R, Enter). You respawn on the brick tiles of the previous area, and it sprints straight left until rocks are in view (about 13 seconds), sets home there and takes the pickaxe out. It stops early if the boss arena comes into view, and after 18 seconds at most. A reset doesn't change the camera and costs nothing. To turn it off, set `"respawn_after_resets": 99` in `config.json`.
- **Less swinging at the air.** When the rock it's mining disappears, it lets go of the mouse straight away, and decides the rock is gone after about 1 second instead of 2. Before, it hit the air for 2–3 seconds after almost every rock. If the rock was only hidden by effects for a moment, it starts swinging again.
- **Camera going into the rock.** Walking right into a yellow rock makes the camera go through its glowing ball, and the whole screen turns yellow-orange. The same happens under a leaning pillar's overhang. The macro used to read that as the rock breaking (counting it toward pity) and as a big jump in where it was, so it forgot which rocks it had left half-mined and went back to one. Now it ignores the screen while the camera is that close. While mining, it stops swinging, steps back a little and carries on with the same rock. Only if that happens more than 3 times does it leave the rock for 30 seconds.
- **Less wiggling at the seller.** Walking up below "Greedy Cey", it could step left-right (or up-down) back and forth for 25 seconds, overshooting a tiny target. Now, once it's close and has turned back 3 times, it's close enough: it stops and zooms in from there, which found the E prompt within 3 seconds.
- **Same zoom after selling.** Zooming back out by as many steps as it zoomed in left the camera about 20% further out than before: right under the stall, some zoom-in steps do nothing. On the first trip it now notes how wide the stall's roof looks at your zoom. After each sale it zooms in or out a step at a time until the roof looks that wide again. To turn it off, set `"zoom_match_stall": false` in `config.json`.
- **Ore hunt: half health spotted sooner, and no more under-mining.** It waited for the shell to grow 1.3× in 2 looks in a row. But the first look after the shell breaks shows it only ~1.25× bigger (though clearly not round any more), so the call came about 1.5 seconds late, about 3 swings from breaking. One clearly broken look is now enough. Replaying 40 recorded yellow rocks, the call now comes at about 5 seconds instead of 6–7.5. The judgement is made from the picture, so critical hits (double damage) don't throw it off. Also, your character's orange shirt touching the rock's golden ring used to make a full rock look broken. The rock was then left at ~2 seconds, far from half health. The shirt's redder orange no longer counts as part of the ring. A rock with no ring at all (often not a yellow rock: a grey one, or the shirt itself) is judged after 3 seconds instead of 8.
- **Ore hunt: better at telling the wanted ores.** Checked against real drops on potato graphics: Fireatackkite's hat measures hue 135–145 and Aidaite's fox 125–135. A blue-and-pink figure that gave no wanted ore sat at 120–125, inside the old range, so that rock was finished for nothing. The violet range now starts at 127 and needs 40 pixels (was 122 and 25). The two real ores still pass easily (81 and 66 pixels), and the false one drops to 31. Both numbers are in `config.json` (`hunt_hue_min`, `hunt_violet_px`).
- **Reading what came out of a yellow rock.** After a recorded yellow rock breaks, it now looks at the pick-up pop-up several times over ~2.5 seconds, not once at 1.5 seconds (that often missed it). It saves the best picture and logs how many items it showed. If nothing came out at all, no real yellow rock broke (often our own orange shirt taken for one), so it isn't counted toward pity.
- **Rock map, step 1: collecting data.** Rocks only ever spawn on a fixed set of spots. To learn them, the macro now writes down where it sees every rock, about once a second, measured from the seller's stall (which never moves). It also logs every stall-based correction of its position, to show how far its sense of position drifts. One file per run in `%LOCALAPPDATA%\ForgeMacro\rock_map`. It changes nothing in how it mines. Later the map can be used to ignore "rocks" that aren't on a spot, and to remember left yellow rocks by their spot. To turn it off, set `"map_log": false` in `config.json`.
- **Ore hunt: no more going back to half-mined rocks.** It could walk back to a yellow rock it had just left half-mined, when its sense of position had drifted (once by 417 px). Walking into it then sent the camera into the rock's ball, and it swung at it before it could tell. Now it judges yellow rocks from across the screen: a whole one is a smooth ball (an oval if seen at a slant), a half-mined one is an angular broken shell. Of 154 yellow rocks in the saved pictures, it told every one apart. Half-mined rocks with nothing wanted showing are skipped until they heal. It also no longer starts swinging while the camera is inside a rock.
- **Ore hunt: false alarms undone.** Your character's shirt touching the ring could still make a whole rock look broken for one look (23:36:51 was left at full health). Now, if the next two looks show the same round ring again, it goes back to mining.
- **Checking every finished rock.** For each rock it finished for its violet, it reads the pop-up's name colours: purple = Divine (Fireatackkite), red = Mythic (Invertite), blue = Rare, green = Uncommon, gold = Eclipse Stone. It logs whether that was a right call, writes a line to `ore_shots\hunt_results.csv`, and sends a phone message ("rare ore!" or "finished a rock for nothing"). To turn the messages off, set `"notify_kept": false`. A pop-up with no new Eclipse Stone row (only rows left over from the rock before) no longer counts toward pity.
- **Pity counter** (optional, with a `pity.json` file in the macro folder): counts fully broken yellow rocks for each ore's pity, like the game's *Your pity - Eclipse rock* panel. The rock that should give an ore by pity is always recorded, with the ore's name in its folder name. The macro can't see ores you get by luck, so copy the numbers from the game into `pity.json` now and then.

## 2026-12-05, evening (main)

**Instructions**
- **New example picture** (`example_view.jpg`): the character in the middle of the rock field, with the camera turned the way the macro expects.
- **Hide all armour pieces** is added to the in-game settings.
- **`Update dev.bat`** gets the newest dev version, the same as `python update.py dev`. `Update.bat` still gets main.
- The README explains installing Python and fixing PATH step by step. It also lists the in-game settings to use (Golems: Hide All, Show My Race Look: Off, Field of View: max, Dungeon Guides: Off, potato graphics, yin-yang pickaxe, a dark avatar), with screenshots.

**Overnight runs**
- **Never stops by itself.** If 3 sales in a row fail, it no longer pauses for you to sell by hand. It walks back to the rock field, waits (15 s more each time, up to 2 minutes) and tries again.
- **Watchdog.** If nothing is mined or sold for 10 minutes, it resets. It points the camera straight down, takes the pickaxe out and walks back to the middle of the field. It no longer turns the camera sideways: stuck in a column, it once read the column as the stall's roof and turned the camera 114°.
- **Walking into a wall.** If it holds a direction for 4 seconds without moving (pushing into a wall or a column), it steps back, then to the side, and carries on. It tries the same side twice (the second time further) before trying the other side, so it doesn't walk back and forth in front of the obstacle.
- **Camera turn limit.** If the stall's roof seems more than 60° off, it leaves the camera alone, because a reading that far off is wrong. A sale can really leave the camera turned 30–45°, and that still gets fixed.
- **Pickaxe check.** If 2 rocks in a row don't break, it presses 2 and then 1, so the pickaxe is in your hand.
- **Zoom check.** Every 5 minutes it checks that your character is still the same size on screen, and tells you if the zoom changed.
- **Log files and problem screenshots.** Each run is written to a log file. When something goes wrong, it saves the screenshots from just before it.
- **Phone messages** with the free ntfy app. You get problems right away, the stats every hour, and a message when it starts and stops. To turn them on, double-click `Set up phone messages.bat`.
- **Camera angle setting** (`camera_ref_deg`). After each sale it can turn the camera back to an angle you saved, instead of the angle from the run's first sale.

**Stats**
- A summary every 10 minutes and when you pause or quit: rocks per hour, seconds per rock, sales and where the time goes.
- One line per run in `runs.csv`, to compare runs and versions. `--label "name"` gives a run a name.

**Screen**
- **Works in a maximized window, not just full screen.** The macro only looks at the Roblox window's game area. (Not in a smaller window: the game's buttons don't shrink with it, so the sale buttons aren't found.) Before, a game that didn't fill the whole screen put the character in a different spot than the macro expected: it took its own character for a rock and walked off toward the boss arena. When it starts, it prints the size of the window it's watching.

**Mining**
- **Moon-only mode** (`Start moon-only.bat` or `--moon-only`) mines only the grey Moon rocks and leaves every yellow Eclipse rock for you.

**Selling**
- **Ore pop-ups aren't the stall any more.** Picking up a rare ore (Iavertite) shows a red-pink pop-up in the bottom-left corner, and the macro once took it for the stall's pink roof. That moved "home" next to the boss arena, and it walked toward the arena to get "home". The bottom-left corner is now left out when looking for the stall.
- **Sell-anywhere gamepass** (`"method": "stash"` in `config.json`, *not tested in the game yet*): sells from the inventory where it stands, using T, the Stash tab, SELL, Select matching, Sell, YES and T again. If that fails, it walks to Greedy Cey.

## 2026-12-05 (main)

- **Double-click files:** `Start.bat`, `Test what it sees.bat`, `Test selling.bat` and `Update.bat`.
- **Updater:** `Update.bat` downloads the newest version. It keeps your settings, sell spots and stats, adds new settings to your `config.json`, and backs up any file you had changed before replacing it.

## 2026-12-05: first shared version (main)

- Top-down mining on the Eclipse Temple rock field, yellow Eclipse rocks first.
- Keeps away from the boss arena and the brick floor, and stays inside the rock field (measured from Greedy Cey's stall).
- Walks into each rock before mining, so it doesn't swing at the air next to it.
- Sells at Greedy Cey when the stash is full. If a sale fails, it walks away and tries again.
- Works on other screen sizes: the menu pictures are resized by themselves.
- Debug screenshots are kept on your PC, outside OneDrive, so they don't fill your cloud storage.
