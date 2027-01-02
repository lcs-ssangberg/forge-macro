# Update log

What changed in each version, newest first. To get the newest version, double-click `Update.bat` (see *Updating* in the README).

- **main** is the shared version, tested in the game.
- **dev** is the version being worked on. It goes to main once it has been tested.


## 2027-01-02 - Raids: a small boss that got lost no longer spoils the whole raid
- About 1 raid in 45 lost sight of a small boss in wave 8 or 9 and needed 4 to 5 minutes. Not found in 10 s: it now zooms out for 10 s, then in again.
- If it still can not hit the boss for 45 s, it uses the old way of aiming only until the next wave, not for the rest of the raid, and the camera goes back out.
- Tested without the game; it has not met a lost small boss in a real raid yet.

## 2027-01-02 - Raids: it notices when the boss is behind it
- Waves 8 to 10: when a big boss stands between the camera and your character, your armour is hidden. After a second of that it turns round. This needs blue, cyan or green armour that stands out from the red arena; with other armour it turns after a skill that missed.
- Raid mode that waits for the crowd: it waits 4 s on wave 5 and 3 s on waves 6 and 7 (was 5 s), holds the block (F) while it waits, and lets go of the walk key at the start of a wave.
- 12 of 12 raids won in the game. Not faster so far: 165.5 s without one slow raid, before that 166.0 s.

## 2027-01-02 - Mining: it sees the moon rocks right beside you
- Smooth grey rocks close to your character were not seen, so it walked past the nearest ones and went searching ("no rocks to mine in view"). Thanks to Breno for the video.
- It no longer takes the foot of a pillar for a rock.
- Checked on 151 saved screenshots from 1080p and bigger screens: 71 more rocks found, all real. Not tried in the game yet.

## 2027-01-02 - Abyss: it drops off the ramp above floor 80
- On floors with a ramp out of the cage it goes halfway down, then drops off the right side, so they do not all hit you at once at the bottom.
- Tried in the game on floor 85: cleared 7 of 8 times, before that 3 of 6. Lower floors still go to the bottom of the ramp.

## 2027-01-01 - Raids: it dashes to the bosses
- Waves 8 to 10: to a boss far away (20 studs and more, straight ahead) it dashes with Q, and it sprints nearly all the rest of the way instead of swinging while it walks.
- The log says how far each dash went. Not tried in the game yet.

## 2027-01-01 - Skills only on bosses again (raids and Abyss)
- Raids: waves 1 to 7 are fought with the sword only. With skills they took just as long, because it stands still while it casts. Waves 8 to 10 use both skills as before.
- Abyss: skills only on the boss floors (every 10th).

## 2027-01-01 - Abyss: it uses your skills
- Both skills are pressed whenever enemies are within reach. Before, only the boss floors used them. It lets go of the attack first, because no skill starts during a swing.
- It also sees the enemies that glow orange on the high floors. The glow hides their health bars, so it thought nobody was there and pressed no skill.
- It is ready when the countdown ends, instead of standing in the cage for another 4 seconds. If somebody is at the gate already (floor 71 and up), it fights first and looks for the way out after that.
- When the last enemy shoots from far away and your health drops, it goes there instead of staying on the spot.

## 2027-01-01 - Raids: skills that land, and one in every wave
- A skill on a boss is only pressed right after a sword hit landed, now in wave 8 too. And after a skill that missed, the other one waits for the next hit: it used to go into the air as well.
- With "wait for the crowd", 43 of 100 early waves got no skill, because the enemies stood behind each other and too few could be counted. Now two in sight are enough once the wait is over.
- The early waves get both skills too, not only the quick one.
- They get them even when bright effects hide the skill labels and the enemies' names: before, some waves passed without a skill because of that.
- Wave 8 uses both skills. Only Unstoppable Force is still kept for wave 9.
- "Go To Island" is clicked again when the first click got lost.

## 2027-01-01 - App: Frost Wyrm goes past the caps, Supernova is whole from 10%
- Frost Wyrm's 20% damage and attack speed (30% with a Draconic weapon) come on top of the caps of 300% and 150%. The app counted them inside. A profile from the game shows it: 295.8% and the race's 20% together on the weapon.
- Supernova has its full 60% chance from 10% Fireatacckite on, not only from 30%. Meteors and Arcane Missiles still grow up to 30%.
- The best builds on the Ranking page are searched again with this.

## 2026-12-31 - Ranking: middle, high or max accessory rolls
- The Ranking only had builds with max rolls, which almost nobody gets. Now you choose Middle (what you get on average), High or Max, and each has builds searched for those rolls: with lower rolls other traits and ores win, and the order of the weapons changes.
- Constellations have their own checkbox there. Before, the Ranking took it from the setup open in the Calculator, so the same build could show other numbers than in the Optimizer. The best builds also show the damage from the worst to the best constellation.

## 2026-12-31 - Guild boss: it walks to the boss by its name
- After the teleport it reads the boss's name on screen and turns towards it, instead of only running right for a fixed time. At 15:00 it ran past the boss and probably missed. At 21:00 it hit the boss about 5 seconds after the start.

## 2026-12-31 - Raids: fewer missed skills in wave 9, fewer wrong turns in wave 8
- Unstoppable Force dashes through the boss, so it then stands behind you, and the skill right after it missed 7 of 12 times in wave 9. That skill now waits until a sword hit has landed again.
- Wave 8: dark speckles on a wall no longer count as the small golem. Once it walked 15 seconds the wrong way because of them.

## 2026-12-31 - App: a timer for Santa
- The timers at the side show when Santa drops presents next: every 4 hours, 15 minutes long (02:35, 06:35, 10:35, 14:35, 18:35 and 22:35 UTC). It goes away by itself after the last one on January 4.

## 2026-12-31 - Mining: it keeps its place when it sells
- While the inventory was open, the macro took the moving menu for walking, and after the sale it thought it was somewhere else (370 to 940 px off, mostly up or down). Sometimes it never found its way back and walked into walls. What it measures during a sale through the inventory no longer counts.

## 2026-12-31 - Abyss: three deaths on the same floor and it leaves
- The third death on one floor above 80 (also with other floors in between) ends the Abyss and starts the raids. Before it took 5 deaths above floor 90 without a new best floor. The count starts again after a guild boss trip.

## 2026-12-31 - App: the Optimizer's progress stays when you switch pages
- A search always went on while you looked at another page, but the button forgot it. It now still says how far it is when you come back. The same for "Find the best mix" and for "Find the best swaps" on the Gear page.
- "Find the best build" has a Stop button while it searches.

## 2026-12-30 - Raids: a cooldown tracker for your skills
- Each of your two skills now has its own timer, and is used as soon as it is ready and the boss is close. Before, there was one timer for both: in wave 9, X stood ready for about 7 seconds until Z was back.
- Wave 8: it runs to the boss and uses Z as soon as it gets there, without waiting for a sword hit first. X still comes when Z missed.
- Waves 8 to 10: it keeps the boss in front of you while a skill is prepared and cast. The wave 9 boss moves a lot, and skills missed it. If the boss gets away first, the skill is kept until it is in front again. When the boss stands right on top of you it may be behind you, so a sword hit has to land first: Z on wave 8 missed 3 of 9 times without that.
- The log says how much of the boss's health each skill took.

## 2026-12-30 - Roblox updates itself during a run
- When Roblox disconnects with "Your version of Roblox may be out of date", the raids macro closes Roblox, starts it again (it updates itself then) and joins the game. Before, it looked for a Reconnect button that this message does not have. The Abyss macro does the same when joining again did not work the first time.

## 2026-12-30 - Calculator: measured attack speeds and two corrected skills
- Attack speed: every weapon now counts its whole combo, with the pause after the last hit. The wiki's numbers leave that pause out, so swings were 3 to 8% too fast (daggers and gauntlets 10 to 21%). The best builds lose 0.3 to 4% damage a second. Measured in the game for all 100 weapons (credit: lolo0510p). Boss health bars recorded in our own raids agree better with these than with the old ones.
- Skills, tested again by Aloh: Wavecut (Great Sword) deals 2.69 hits instead of 4.8, Armorbreaker (Halberd) 7.1 instead of 5.76. Great Swords lose about 10% damage, halberds gain 2 to 5%.
- **Rockshoot** (Mace) deals 6.8 hits instead of 8: its three hits never all land on one enemy (measured by lolo0510p). Maces lose about 5% damage and go down in the Ranking; their best builds were searched again.
- The Calculator page shows two damage numbers. **On a dummy**: your hits, what they set off, and skills, but nothing that only starts in a real fight (getting hit, Constellation, Heaven's Ascent, a Frost Wyrm's hunting bonus and breath). **In combat**: the average of a fight with everything counted. The Ranking goes by the in-combat number.
- Optimizer: "Skill spam" is now called **Max DPS**, and "Most damage" (normal attacks only) is called **No skills**. They work as before.
- Ranking: the best builds were searched again with the new numbers.
- Ranking, new list **All weapons**: all 100 weapons, each in the best build of its own type, for macroing or playing, with or without Invertite. It takes the place of the lists "No Invertite" and "Late game". AlohTea's build on every weapon is now called "Same build".
- Gear score stays as it was: the game's own number leaves the pause out too.
- Raids: with a Great Sword the macro no longer uses Wavecut (it skips skills under 3 hits of damage).

## 2026-12-30 - Raids: only Z on wave 8
- X always came when the wave 8 boss was dead already, and then it was still on cooldown for wave 9. Now wave 8 gets only Z, and X only when Z missed (the boss lost less than 15%).

## 2026-12-30 - Abyss: Hellbringer is fought like in the raids
- When the boss of a floor is Hellbringer, the raids macro's own boss logic takes over: it turns only until its hits land, and uses both skills. He died in 17 seconds on floor 40. If it can't hit him for 45 s, the old way goes on. Golems and the Behemoth are fought the old way: tried live, the new one was slower on them and lost floor 90 eight times in a row.
- The old way now knows the boss by its name, not by the floor: the bosses change with every reset. It could not find a Behemoth on floor 40.

## 2026-12-30 - Abyss: finds the way in with a bright aura on
- With a purple aura on your character it could not read the compass in the lobby, and after that its click on TELEPORT did nothing. Now it reads the letters through the aura and zooms out before it travels. Worked live on 2026-12-30.

## 2026-12-30 - Raids: a second mode to choose, "wait for the crowd"
- New, not tried live yet, and off unless you choose it: in waves 1 to 7 the macro stands still without swinging until the enemies are around you, then hits them all at once. That is meant for a weapon with Fireatacckite: its Supernova pulls everybody in. A tester found it faster by hand.
- Choose it in the app under Settings, Raids, Raid mode ("Tried and tested" stays the default), or in the old launcher as "Raids, new: wait for the crowd". By hand: `--gather`.
- raid_stats.csv says "gather" for these raids and "hunt" for the tried and tested ones, so the two can be compared.

## 2026-12-29 - Guild boss: hits it on every side, and the times follow your time zone
- It missed the guild boss at 2:00: it ran past it and hit the wall behind. Now it stops where the boss stands and swings to every side until it has hit it. Not tried at a real boss yet.
- When you travel, the guild boss times in the app change to your new local time by themselves, and the raids macro and the Abyss go at the right moment. Times saved before this stay on your PC's clock, until you change them once in the app.
- Hit live on 2026-12-30 at 3:00 (Tokyo): 5 seconds after the boss came.

## 2026-12-29 - Raids: it walks to the enemies (still being tuned)
- The macro finds the enemies by the name plates above their heads, turns to the nearest one, sprints to it and keeps hitting it. It does that in every wave, so a boss that stays far away or jumps behind you no longer costs 10 to 20 seconds.
- The camera is zoomed out at the start of a raid (keys I and O), so it sees what is behind you.
- Waves 2 to 7: the skill with the shortest cast goes into the crowd once it is around you.
- It tells small and giant bosses by their health: for a small one it zooms in, because its name plate only shows from close by. A boss that is nearly dead is found by its level text.
- If it has not seen the boss in a whole turn, it runs a stretch and looks again. In wave 10, when the boss it hits does not lose health (Asura floats out of reach at first), it takes the other one.
- It looks at the screen about ten times a second instead of six, and a busy PC no longer makes it miss its own hits. In wave 10 it goes to the golem first, not after Asura, who dashes around.
- After a raid it clicks Retry again when the game did not take the first click. Before, it stood in front of the open panel for 90 seconds.
- Only tried at 2880x1800 so far. `--no-hunt` = the way it was.
- Watchdog: it also lets go of the arrow keys and Shift when it restarts the macro. Guild boss: it tries again when the inventory does not open while it changes the loadout.

## 2026-12-30 - Raids: less waiting between raids
- Wave 10: it keeps seeing the last boss when that one is nearly dead. A purple "Spatial" Asura with little health left was invisible to it most of the time. Tested on recordings, not live yet.
- A raid is noticed as soon as "CURRENT WAVE: 1" shows, 2 seconds before the enemies come, and also when "ENEMIES LEFT" is misread. One start in ten was noticed 7 to 17 seconds late.
- Wave 8: it also sees a gold golem far away. Only grey ones were seen, and one gold golem took 25 seconds to find.
- Fixed: with a small wave 8 boss it zooms in, and then followed its own grey wings instead of the boss. That cost 13 to 20 seconds a time, and once a whole raid (10 minutes).
- Raids, waves 1 to 7: it turns round when an enemy hangs behind it for 5 seconds. That once cost 16 seconds.
- Guild boss: a macro started right after a boss no longer goes there a second time.
- Wave 8: it sees the grey boss itself from far away (the arena is all red), looks again every quarter second on the way to it, and turns further when its beam leaves the screen. It used to run the wrong way for up to 20 seconds.
- A skill whose cooldown ends while the other one is playing is used at once, not 3 seconds later.
- After a sale it read the whole inventory for the app (17 seconds). It now does that at most once an hour.
- The list of rewards is scrolled once instead of twice when everything already fits (about 1 second a raid).

## 2026-12-30 - Abyss: finds the last enemy up on the walkway
- On the pit map the last enemy sometimes stays up by the cage, right behind the "FLOOR 15" text, and the macro did not look there: up to 100 seconds lost, or the whole floor again. Now it sees it there, steps sideways until it stands straight in front of the ramp, and runs up. It saves a picture of every step (climb_*.jpg).

## 2026-12-29 - Abyss: it gives up and goes to the raids
- After 5 deaths above floor 90 without a new best floor it goes back to the island and starts the raids macro (with your raid settings), instead of trying the same floors all night. It does not go back to the Abyss by itself.

## 2026-12-29 - Abyss: a misread floor number no longer counts
- In the middle of floor 75 it once read "76" and then "761", and thought the next floor had begun (floor 43 too). A floor that doesn't fit now has to read the same twice in a row.

## 2026-12-28 - Abyss: one mistake no longer stops it
- It stopped at the floor 80 boss after 88 floors: red things of the fight stood beside the floor's number and it could not read that. Fixed, and any other unexpected mistake is now written down and it goes on.

## 2026-12-28 - App: start the Abyss and the guild boss from Home
- **Abyss** is on the Home page now. It is still being tested: above floor 90 it often dies. Put the graphics on Potato first (an aura hides the way), and have your weapon in slot 2.
- **It uses a Vitality Totem on floor 90 only if you choose its hotbar slot** in Settings, Abyss.
- **Guild boss only** is new on Home: it waits for the times you set, goes to the boss, comes back and waits for the next one, until you stop it. In between you can use your PC. If you are busy when the boss is near, you get a message instead (with Discord or phone messages on). (Tested without the game so far.)
- The mining macro never goes to the guild boss.
- When Roblox has no free server or is down, the Abyss macro waits longer and keeps trying, instead of stopping after 3 tries.

## 2026-12-28 - Guild boss: set your own times
- **In the app: Settings, Guild boss.** Fill in when your guild's boss comes (on your PC's clock), and the raids macro goes there by itself, hits the boss once, waits until it is dead and goes back to the raids. Without times it is off.
- **Choose the loadout for the boss and the one for after it,** or "Don't change". Before, it always took loadouts 1 and 2. A times file you made by hand keeps doing that.
- Your guild still has to summon the boss.

## 2026-12-28 - Raids: Roblox stays in the background while you use the PC
- **Rejoining no longer pulls Roblox to the front while you are doing something else.** It waits until nobody has touched the mouse or keyboard for 2 minutes. Before, it pulled the window forward every second. The same when the macro starts itself again. (Not tried in the game yet.)
- The keys that leave the game are only pressed when Roblox is in front, never in another window.

## 2026-12-28 - Abyss: works on 1920x1080 too
- **Every position now follows the screen.** Played live at 1920x1080 (floors 101 and 102) and 2880x1800 (101 to 103). On pictures only: 1366x768, 1600x900, 1920x1200 and 2560x1600.
- **It measures your camera itself** in the Abyss lobby, before it walks to the lift: the mouse sensitivity and the Field of View (70 to 90). Both were fixed numbers before. If you start it on a floor instead, it tries for 3 seconds at the start of each floor.
- Big turns go by the arrow keys, which turn as far on every PC.
- **It no longer joins the game again when it gets lost:** on a floor it resets the character and takes Retry, in the lobby it resets and teleports in again. Joining again is only the last resort. To the guild boss it goes by Go To Island.
- It makes sure it really is in the Abyss lobby before it walks: with a high ping it walked off in the main world.
- Roblox's title bar could stay over the compass, so it did not find south: it is hidden first.
- Our own health bar is looked for, because it is shorter with fewer things in the hotbar.
- **Turn auras off, or put the graphics on Potato:** in first person an aura fills the whole screen, and it can't see the compass or the way out of the cage.
- **Known problems:** on screens narrower than about 1700 pixels the game's "Active Boosts" bar covers the compass, so it can't find south in the lobby. Above floor 90 it sometimes misses the door after fighting in the cage.

## 2026-12-28 - New: a macro for the Abyss (being tested)
- **`python abyss.py` farms Abyss Shards:** it goes to the lobby and into the lift by itself, climbs the floors, picks the cards and starts again from the last checkpoint when it dies.
- **Cards:** Greed first (up to 2), then fusion, epic, rare, common. The only other curse it takes is Berserker, once it has two Greeds. Without a Greed after floor 9 (or a second one after floor 19) it leaves and takes Retry, which gives the rerolls back.
- **Got to floor 97 on the first day,** with every boss up to floor 90 beaten. Shards are only paid the first time a floor is cleared in a cycle.
- It uses one Vitality Totem (slot 3) on floor 90.
- It goes to the guild boss by itself (the same times file and steps as the raids), then back to the last checkpoint.
- **Known problems:** above floor 90 it often dies, and on the ramp map it can lose the last enemy.
- F6 = pause, F8 = stop.

## 2026-12-28 - Raids: a shorter hit at the guild boss
- It stops hitting the guild boss after 8 seconds at most (was 12), and clicks Return when the game asks if you want to travel back. (The 20:00 boss went well with it.)

## 2026-12-28 - App: the best builds with your own settings
- **"My settings" on the Ranking page's "Best builds" tab:** fill in how you play and fight (dashing, how often you parry and get hit, constellations, skills, night and more), your ores, race, accessory rolls and least EHP, and the app works out the best build of all 12 weapon types again. The last answer for each goal is kept.
- **Dashing has its own switch:** "Playing without dashing" is new in the Calculator, between playing and macroing.
- A build opened as a new setup now takes all the settings it was worked out with, so the Calculator shows the same number.

## 2026-12-28 - App: the best build of every weapon type
- **The Ranking page has a new first tab, "Best builds":** the best build found for each of the 12 weapon types, with its ores, armor, race, runes and accessories. "Open as a new setup" puts one in the Calculator.
- **Two lists: macroing** (you stand still and hit) **and playing** (a dash before each skill, your race's moves and a parry every 3 seconds).
- Damage also has lists without Invertite, and without Invertite, Aidaite and Ewalkerite. There are lists for the biggest hit, balanced, tank and gear score too.
- They assume the best rolls there are, and that you are hit every 2 seconds.

## 2026-12-28 - App: a Ranking page
- **New page "Ranking": every weapon by damage a second in the same build**, like AlohTea's lists in the Discord. Endgame (AlohTea's build), without Invertite, late game (also without Aidaite and Ewalkerite), the bare weapon, and your own gear. With or without skills.
- The builds without those ores are our own: the missing ores are swapped for the ones that give the most damage instead, so those numbers are not AlohTea's.

## 2026-12-28 - Raids: the guild boss works (first real boss, 2 AM; the way back by the button is not tried yet)
- **The macro joined the 2:00 guild boss by itself:** loadout 1, the guild island, one hit, a step back, and loadout 2 afterwards.
- **It now knows the boss is dead from the game's own message** ("defeated the Fallen Guardian", "Guardian's Chest sent to your mailbox"). Before, it went by the health bar, which can't be read with the boss right in front of the camera, so it thought the boss was dead 4 seconds too early.
- **It goes back with "Return to Main World" instead of leaving the game and joining again.** That is only done when the button fails.

## 2026-12-28 - App: Roll Dice does more
- **Roll Dice does 14.5 times a normal hit on average, not 9.57.** It always starts with a fixed hit (4.64 times a normal one), which the app left out, and a 6 does more than thought. Daggers gain the most: about 19% on a Cultist Dagger. With Luck at its maximum it is 16.8.

## 2026-12-28 - App: normal attacks before a skill, measured
- **Skill builds show about 1 to 3% more damage, and more of it from normal attacks.** Before each skill the app took off one whole swing. Timed on the DPS dummy with an Executioner's Greataxe, it is half a swing on average: the swing already under way still lands. The simulated fight does the same.

## 2026-12-28 - App: constellations on or off
- **New: "Count constellations", under You.** On, your damage is shown as a range, from the worst constellation to the best, with the average below it. Off, they are left out. The Optimizer compares builds by the average.

## 2026-12-28 - Raids: the messages no longer repeat old drops (not tried live yet)
- **The message after every 3 rounds lists only the loot since the last one.** Before, it counted from the start of the run, so one Galaxite was in every message after it. The message at the end of a run still has the whole run.

## 2026-12-27 - Raids: the guild boss (only the trip tried in the game, not the boss)
- **The raids macro can go to the guild boss between raids.** It puts loadout 1 on, goes to the guild island at least 5 minutes early, waits until somebody summons the boss, hits it once, steps back, and when it is dead goes back to the raids with loadout 2.
- Off for everybody, unless `%LOCALAPPDATA%\ForgeMacro\guild_times.txt` has the times of your guild's boss on your PC's clock, like `2:00,8:00,14:00,20:00`.

## 2026-12-27 - Raids: not stuck at the quest NPC any more
- **When E starts a conversation with the quest NPC by the boss door, the macro now says no and tries the door again.** Before, it pressed E at him until the time for the lobby was over.

## 2026-12-27 - App: Super Nova with less than 30% Fireatacckite
- **Super Nova's chance now grows with the share of Fireatacckite in the weapon:** 6% at a 10% share, up to 60% at 30%. Before, it was 60% from 10% on, as the wiki says; a build maker tested that it isn't. Weapons with 30% or more don't change.

## 2026-12-27 - App: Voidstrider and Wendigo
- **Full Voidstrider counts now:** after a dash your next hit deals 30% more. The app assumes you dash right before every skill, so its first hit gets it (without skills: a dash every 3 seconds), and never when you are macroing.
- **A Wendigo's biggest hit has its two bonuses in it:** 15% more after dashing through the enemy, and 14% more under half health. They multiply.

## 2026-12-27 - App: you stop attacking before a skill
- **Before every skill the app now leaves out one swing's time of normal hits,** because a swing has to end before a skill starts. It depends on your attack speed. Every build with skills shows less damage: 2 to 5% for the build we checked, the most with slow weapons (Executioner's Greataxe, Grave Maker), the least with the Royal Guardian's Glaive.

## 2026-12-27 - App: skill damage was counted wrong
- **Most skills do less damage than the app said, most of them 20% less, and some do more** (Ishigiri 13.44 times a normal hit in place of 9.6, Fourfold Slash 15.72 in place of 13.55, also Trick Spinner, Gap Closer, Lightning Flash, Rampage, Machbreaker and Falling Axekick). The numbers came from the wrong column of the build makers' sheet. Windcaller seen in the game (5.2 times a hit, not 6.5) and our own Roll Dice test both fit the right one, and theforge.gg gives the same numbers. Mutilate is 13.08 (it was 10.9): on the DPS dummy it did 9.76, probably because not all of its 12 hits land there. Tauntcry counts now, with 1.52.
- Katana and Straight Sword gain from it; Great Axe, Colossal Sword and the others with 20% less lose. Look at your best build in the Optimizer again.
- **Frost Star's Frost Slash comes at most every 8 seconds,** as the build makers in the Discord say. The app let it come on any hit. It is about 0.3% of a build's damage.
- **Full Shogun's 150% after 3 blocks or parries goes to one hit,** whichever comes next: mostly a normal swing. The app gave it to your strongest skill, and to all of its hits, so Shogun builds with blocks filled in looked far better than they are. The biggest hit counts it on the first hit of the skill only.

## 2026-12-27 - App: Reverberation works on skills too
- **Every hit of a skill can echo,** with Echotite and with the accessory trait: each hit rolls on its own, and an echo repeats that one hit, not the whole skill. The calculator, the simulated fight and the Optimizer counted it on normal swings only. Daggers gain the most (their chance is the highest), but the best builds of the other weapons stay ahead of theirs.
- **Roll Dice does 5.2 to 13.9 times a normal hit, 9.57 on average (it was 10):** every number on the die adds 1.74, on top of a fixed 3.48. With Luck at its maximum it is 11.6: that takes the place of Cooldown, and the app uses whichever gives more damage.
- The Optimizer now says which skill upgrade it counts: a skill has one active at a time, and the app takes Cooldown, at the maximum unless you change it. What Bleed, Execute and the others do is not counted.
- **The full Eclipse set's +60% Super Nova and Black Hole damage counts now.** It was left out. All four pieces are needed; that it multiplies, as the set's explosion bonus does, is not measured in the game yet.
- **Fireatacckite and Galaxite together: only Super Nova counts.** It takes the place of the Black Hole and of Bismuth's Rainbow Wave. The app counted all three, so weapons with both ores looked better than they are.

## 2026-12-25 - App: Bizzarite is not whole from 10% after all
- **Bizzarite in armor grows until 30%, like other ores.** The game's forge preview with 10% of it says: Void Mark 3% chance for 1.5% more damage (not 30% and 15%), Void Phase 1.2% (not 12%). The calculator and the Optimizer counted all of it from 10% since earlier today, so builds with 10% looked better than they are. With Galaxite in your armor the dodge is still 15% and the mark 22.5% from 10%, as the game says.

## 2026-12-25 - Raids: the teleport to Asura no longer misses YES (not yet tried in the game)
- **Fixed: the click on YES sometimes missed.** The question slides in, and the macro read where YES was while it was still moving, so it clicked below the button. It now waits until the question stands still.
- When YES does not work, it reads again where the button is and asks once more from the map, before it counts as an error.

## 2026-12-25 - App: Improve this build, Paste a build, Undo, and the newest weapons
- **Improve this build** (Gear page): the few swaps that help most together, with what each gives, also ones that only work as a pair or three at once: "Earring: Critical Damage to Vitality". Choose the goal and the EHP it must keep. Nothing here needs better luck or new pieces. When something goes over a cap, it shows what to have instead for free.
- **Paste a build** (Calculator): paste a post from the Discord and it becomes a setup. It knows short names ("DD", "Jugg Leggings", "5 Bis/Gal", "30% fs") and typing mistakes, shows what it made of them, and asks when it isn't sure. The code of someone's Share button goes in the same box (it was *Open a code*).
- **With other accessory rolls** (Calculator): your damage and EHP with the lowest, middle and highest rolls of the same traits.
- **Compare all weapons** (Optimizer, *Only better ores, another weapon, ...*): every weapon with your ores, armor and accessories, the best first.
- **Undo** (or Ctrl+Z): takes back your last changes to your gear and setups, up to 50.
- **New weapons:** Reindeer Katana, Krampus Spear and Jingle Dagger.
- **Frost Wyrm** gets 30% damage and attack speed with a Draconic weapon (Solaria, Dragon Slayer, ...) instead of 20%.
- **Dragon:** 15% of its damage and its 10% attack speed only count with a Colossal Sword, as on the wiki. They counted with every weapon.
- What to upgrade next and the swaps can also put a part of one ore in place of another ("12 Frost Star in place of 12 of the 28 Aidaite").
- The delay before a skill now says how long finishing a swing takes with your own weapon.

## 2026-12-25 - App: a new look, everything about a piece, and ores as a ratio or as amounts
- **A new look, after the game's own menus:** dark panels with bright corners, the game's lettering, and items framed in the colour of their rarity (the colours are now the game's too).
- **Ores as a ratio or as amounts.** In the Calculator, each piece has a switch. With *Ratio* you type 3 / 3 / 3 / 1 and how many ores go in (it starts with as many as lock the type); with *Amounts* you type the real numbers. *Ores still needed* now counts the real ores: 12, not 3. Pieces you typed in before with too few ores to lock the type are now a ratio. Did you really forge one with that few? Switch it to *Amounts*.
- **Everything about a piece.** Click a piece on the Gear page or on Home, or press *Details* in the Calculator: what it adds to your setup, its stats, its ores and what they do, runes, its set, what it takes to forge it, and its strength at every enhance level. Weapons, armor and accessories in the Guide open the same way.
- **`Forge.exe` updates itself:** when you open it, it first gets the newest version from GitHub (a second or two). Without internet it opens as it is. If you have an older one: Settings, *Get the newest version*, one last time.
- **Easier to find:** the app offers an icon on your desktop and in the Start menu, and the download is the first thing on the GitHub page.
- **Pin it to the taskbar:** opened with `Forge app.bat`, the app now has a window, name and icon of its own, instead of one of Microsoft Edge. The first start still shows the old window while it gets what it needs; the next one is right. The desktop shortcut has the icon too.
- **Gear page: now about the setup you have open.** On top its damage, gear score, health, EHP and healing; below that what you wear, with *Swap* to try another piece of yours (it shows what that changes), and all your numbers. Beside it you: race, achievement, mastery. The race list shows your damage and EHP with each race.
- **Accessories have an enhance level**, like your weapon and armor. It sets the main stat, which has no roll, and the range of each trait; a trait opens at +3, +6 and +9. Traits keep their roll when you change the level. The level of the accessories you had is worked out from what you filled in. *What should I upgrade next?* now says what enhancing them gives.
- **What should I upgrade next?** moved from the Optimizer to the Gear page, with the goal and rerolls it counts with. It shows the best change for each kind of gear you wear, so your weapon is always there when it can be better. New: a different weapon or armor piece with the same ores, or another piece you have. A rune trait that does nothing for you, because you are at its cap, is now called *any other trait*, there and in the Optimizer.
- **Echotite's echo grows with its share of the mix,** like other traits: a tenth of its chance at 10%, all of it at 30%. It counted in full from 10%, so the Optimizer put 10% of it in Golemites.
- **A Golemite's rarity is that of its main ore** (the one you use most of, or of equals the one with the highest multiplier), as in the game. It was that of its rarest ore, so 1 Bismuth made any Golemite Divine.
- **Some buffs go past the caps:** Aidaite's Constellation, Fireatacckite's sigils and Frost Star's Polar Shift now count on top of the caps of Lethality, Critical Damage and Attack Speed. About 6% more damage for a build at its caps.
- **New: a delay before you press a skill** (Calculator, *Skills of the ...*). 0 is the moment a skill is ready, as it always was; finishing a swing first costs about 0.3 seconds. The simulated fight and the Optimizer use it too.
- **Bizzarite works fully from 10%:** its Void Mark (enemies take more damage) and its Void Phase (you dodge 12% of hits, 15% with Galaxite) no longer need 30%. More damage when you get hit, and more EHP, for builds with 10% of it.
- **The Optimizer puts the best multiplier on the chestplate,** then the leggings, then the helmet, when that costs no damage.
- **Golemites get the weapon-kind bonus too:** Invertite with a Graveyard weapon (Cursed Orb with Hellbound, Holy Iris with Holy) gives 1.8% Lethality and Attack Speed for each Golemite with 30% of it.
- **Reverberation on accessories:** you can pick it as a trait on Eclipse accessories (1 to 4%, the same at every level). Only the highest one counts, and only on normal swings. The Optimizer uses it with perfect rolls only, because it is rare.
- **Skill Cooldown upgrades count as maxed (level 5)** unless you typed in something else. Yours are lower? Change them under *Skills* in the Calculator.
- **Being hit counts from the start:** setups that had 0 hits a second now have 0.5 (set it back to 0 in the Calculator if you like). With 0, Bizzarite's mark (15% more damage) and other effects of being hit counted as nothing, so the Optimizer left Bizzarite out.
- **The Optimizer puts 10% Bismuth in a Golemite** when that costs less than 1%: it also shortens stuns and heals.
- **Worth fixing:** the Gear page says what is missing or does nothing: empty rune sockets where Ward Patch would help (one press puts them in), an earring for another weapon, stats over their cap, empty slots.
- **Other tabs on the Gear page:** *All my gear* is the list of every piece, much shorter now. *What I need* lists what to forge for a setup and which ores are missing. Tick *Already forged* on what you have, and its ores are not counted.
- **Home:** Boss + raids is the big button, the last raid takes less room, and the ores still to farm are there too.


## 2026-12-25 - Raids: no more switching back to the old aiming, and out of a stuck wave
- **Fixed: some raids went back to the old W A S D aiming.** The boss of wave 8 does not walk to you at once, and the new aiming gave up after 20 seconds without a hit, often just before the boss was there (15 of 78 raids in one night). It now looks for 45 seconds.
- **Fixed: a raid that got stuck in one wave ended the whole run.** Wave 7 once never ended, and restarting the macro only put it back in the same wave. When a wave before the bosses takes over 3 minutes, it now leaves, joins the game again and starts over (that raid's ticket is lost).
- The new aiming ran a whole night: 78 raids, all won. With these two fixes a boss and 3 raids were won; no wave got stuck in that run, so leaving a stuck one has not been seen in the game yet.

## 2026-12-25 - Raids: the new aiming works, and is the main way now
- **Fixed: no swinging in raids.** With the new aiming on, every raid stopped with an error right after taking out the weapon: your character stood there, and after a while the macro rejoined and went back to the boss.
- **The new aiming is the main way of raiding.** Turn on Shift Lock Switch in Roblox's own settings (without it the raid goes on the old way). The old aiming is still there: launcher "Raids with the old aiming", app: Settings, Raids.
- It stays where it is after a hit. It turned back a little, and often lost the boss that way.
- **Only real sword strikes count as a hit.** Damage thrown back when a boss hits you, and burning, made it stop turning before it was at the boss. When it misses about one swing, it turns on.
- The boss bar is read better, in both ways of aiming: red trees behind the bar were taken for health, which looked like hits.
- Fewer pauses in attacking: it no longer presses skills that are still on cooldown because of one misread label.
- Tried in the game (2880x1800): 5 raids with the new aiming, all won. The parts about real strikes, the bar and the skill labels came after those and were tested on a recording of a raid, not in the game yet.

## 2026-12-24 - App: races you have
- New in the Optimizer: **Races I have**. Pick them, and "Find the best build" only uses those, and shows what your other races do with the same build. With none picked it uses the best of all races, as before.
- Relic and Mythical races are shown, and the one you wear.

## 2026-12-24 - App: Ewalkerite, Armorbreaker and Batter
- **Ewalkerite** charges again from the moment you use a skill, so during the cast too. The app only counted it from the end of the cast, which was too little for every build with skills and Ewalkerite.
- Enemies hit by **Armorbreaker** (Halberd) take 30% more damage for 5 seconds, by **Batter** (Mace) 45% more for 3 seconds. The calculator, the simulated fight and the Optimizer count that now, on everything you deal. Halberd and Mace builds with skills go up, and a Mace may use Batter as one of its two skills.
- It is counted from the end of the cast, so not for the skill itself.

## 2026-12-24 - App: simulate the fight
- New in the Calculator, under "You": **Simulate the fight too**. It plays your fight hit by hit, hundreds of times, for the length you choose (10 to 600 seconds), and shows the damage a second beside the calculator's, the range most fights fall in, each effect, and why the two differ.
- Without skills the two are mostly within 3%. With skills a long fight is up to about 4% lower, and a short one can be higher because your skills start ready.
- The Optimizer still uses the calculator: on the best builds both picked the same weapon, and the calculator is much faster.

## 2026-12-24 - App: earring and newer races in the calculator
- An **earring's main stat** ("+24.7% Gauntlet Damage") adds up with Lethality and shares its 300% cap. The app multiplied it, which showed 11 to 25% too much damage.
- The newer races get what always works: **Krampus** Chain Lash; **Ice Dwarf** +10% damage and attack speed with Great Axes; **Wendigo** +14% against enemies under half health, and its doubled bonus with a full Light set; **Frost Wyrm** +10% against burning or poisoned enemies.
- New: **How you play** (Calculator, "You"; the Optimizer uses it too). **Macroing**: standing still, so no dashes, blocks or parries. **Playing**: also what your race does with those (Krampus, Frost Wyrm, Ice Dwarf, Demon, ArchAngel, Wendigo), as often as it can.
- Heavy attack effects count in both: Krampus' present and Frost Wyrm's Glacial Breath, every 10 seconds.
- Still not counted: what needs a kill or a dodge, crash landings from flight, and frozen enemies shattering. The dash circles of Demon and ArchAngel assume a dash every 3 seconds.

## 2026-12-24 - Raids: new aiming to beat your times (optional, not yet tried in the game), skill timing in the calculator
- **New aiming in raids (test)**, off unless you turn it on (app: Settings, Raids; launcher: "Raids with the new aiming"; or `--turn-aim`). Shift lock on, the camera turns until the boss takes damage, then it stands still. It never walks, so it stays in the middle. It sees damage in milliseconds instead of 1.4 seconds: finding the boss took 9 to 16 seconds a wave.
- With it, wave 10 goes for **Asura first** and for both bosses when one direction hits both.
- With it, **both skills on any weapon**: as soon as they are ready, the stronger one first (it gets the whole Ewalkerite build-up), the other right behind it.
- Shift lock is switched off before every click on a menu and on again in the fight. If shift lock does not come on or nothing is hit for 20 seconds, that raid goes on with the old aiming.
- Your raid times say "turn" for these raids, so you can compare. Turn on Shift Lock Switch in Roblox's own settings.
- **Calculator:** two skills are timed the best way (each as soon as it is ready, or together with the stronger one first), and Ewalkerite goes to the skill that really gets it. Builds with two skills change by a few percent.

## 2026-12-24 - App: five mistakes in the calculator
- **Glacier Explosion** (Frost Star) has a 50% chance on a crit, as the ore's text says. The wiki's calculator uses 30%.
- **Gear score** leaves out what only works in a fight for Golemites too (Polar Shift, sigils), and what depends on your health, hits and allies.
- **Dryad's Vital Power** counts: burn, poison, black hole and lightning +5% per 1,000 health, up to 50%.
- **Orc Lord** and **Minotaur** get their extra damage at low health ("Health you are missing").
- A Golemite's Starfall no longer gets the Galaxite bonus twice.
- New: the **Cooldown upgrade** of your skills (Calculator, "Skills of the ..."): 0 to 5 for each, 6% shorter a level. The Optimizer uses it too, for every weapon type.
- **Frost Wyrm** deals 22% more weapon damage to slowed enemies: counted with Frost Star in the weapon or a Chill Dust rune.

## 2026-12-24 - App: Echotite, Foxfire and Fireatacckite's sigils
- **Fireatacckite's sigils** (Forbidden Grimoire) count now, as an average: 8 of every 15 seconds one of its random buffs, if you stand in it. Its health buff is not counted, and gear score leaves the sigils out.
- **Echotite's second hit** only comes on normal swings, not on skills. The app let it double skills too, so the Optimizer picked 10% Echotite for builds that use skills.
- Foxfire (Kitsune) that is set off again while it is active does nothing, like burn and poison. The app counted it as if the time started over, which made Foxfire's own damage about 25 to 30% too high at normal attack speeds. Other races are not affected.

## 2026-12-24 - Raids: no rejoin at the start (not yet tried in the game)
- The raids macro no longer leaves and rejoins the game when you start it, which saves about 25 s. It was there to reset the camera, which the race menu step now does. In the maker's logs since 2026-12-16, 18 starts without a rejoin all found the boss door. It still rejoins after a missed door, after 2 errors in a row and after a disconnect. The option `--no-rejoin` is gone.

## 2026-12-24 - Raids that recover by themselves, loot in the messages, steadier Optimizer (raid changes only partly tested in the game)
- **Roblox closed or the connection gone:** the raids macro joins again by itself, and keeps trying every 5 minutes for up to 3 hours. Before, it could wait forever.
- **Roblox signed out by itself:** you get a message, and the macro presses nothing until you have signed in and joined the game. Then it goes on.
- **F6 in the middle of a raid** no longer strands it: when you go on, it looks whether the raid or boss is still there. The watchdog leaves a paused macro alone, and a restart no longer starts the time limit from zero.
- **Map:** when the map doesn't open, M is pressed once more instead of starting the round over; pausing while the macro waits for a window no longer uses up the time for it.
- **Skill:** when a press doesn't fire (another attack was still going) it presses again at once, instead of waiting for the next try.
- **Messages:** the totals every 3 rounds now have the gold first, then the best drops. A rare drop (Galaxite, Frost Star, Gargantuan, Singularity, Matter, Anti Matter, Supermassive Black Hole) is sent right away.
- **Stop the raids when I have all of these** (under "Ores still needed"): off unless you tick it. After each round it counts your ores, and when none is missing it sends a message and stops. Home shows it while it is on, with a button to keep raiding.
- **Smaller screens:** text is enlarged with smooth edges before it is read. On shrunk screenshots 1680x1050 and 1920x1200 now read everything; 1440x900 and smaller are better, but not complete.
- **Optimizer:** three searches from different starts, then a second round that combines the best pieces of all of them. It ends within about 0.3% of the best build known for each goal (before up to 14% under it), in one to two minutes. "Search thoroughly" does it from 24 starts, for when you are about to forge.
- **Accessory rerolls** (Optimizer): choose how far you go, from "Few" to "The limit", which nobody really reaches. "Like mine" takes the average of the rolls you have now, and is what it starts with. "What should I upgrade next?" uses the same, so it no longer suggests perfect rolls.
- **Caps:** "Where your stats come from" now counts what a race adds on top of a cap (Kitsune: Critical Damage up to 165%, Attack Speed 170%, Lethality 320%).
- **Fixed:** the loot history could be emptied if its file was in use at the wrong moment; the list of ores still needed ran out of its card.

## 2026-12-24 - Your stash in the app (reading tested in the game at 2880x1800)
- **Gear > My stash:** everything in your inventory with its number: ores, runes, essences, potions and the rest. "Read it now" lets the macro open the inventory, scroll through it and close it again (about 15 seconds). It never clicks an item.
- **By itself:** after a sale through the inventory (raids, or mining with the sell-anywhere gamepass) it reads what is left, at most every 15 minutes. Settings has a switch for it.
- **My ores follow your stash**, so the Optimizer's "only my ores" and "what is still missing" are up to date. If you filled in My ores by hand they stay as they are, until you tick "Keep My ores the same as my stash". Ores in the Vault are not in the stash.
- **Pictures** for the items that only showed a letter (shards, scrolls, totems II, chests, Snow Star...).

## 2026-12-24 - App: easier to read, with explanations (tested without the game)
- **"?" buttons** say what a word means (EHP, gear score, share of an ore...). Guide has a new first tab, **Basics**: three steps to start, and every word explained.
- **Calculator:** damage, gear score, health, EHP and healing stay in view in a bar on top while you change things. Each ore shows its traits, and what they do can be opened below.
- **"Make it separate":** a copied setup wears the same pieces as the first one, so changing one changed both. The Calculator says so now, and one button makes a copy of the piece.
- **Optimizer and Settings:** every choice has its name above it and a line on what it does.
- **What runs** shows beside every page, not only on Home. If the app has closed, it says so there.
- **Easier to see and use:** larger small text, clearer edges on fields, and everything works with the keyboard (the focus no longer jumps away after a click). Narrow windows have a layout that fits.
- **Faster:** pictures no longer flash after each click, and sliders do about a third of the work while you slide.
- **Caps from the guide:** Lightning damage stops at 250%, and a Golemite's Ancient Poison, Starfall or Stellar Mark no longer adds to the weapon's: the highest counts.

## 2026-12-24 - App: a new homepage, runes you just add, and gear as pictures (tested without the game)
- **Runes:** "Add a rune" on a weapon or armor piece, one for each socket (+3, +6, +9). A weapon only offers weapon runes, armor only armor runes. Then click the traits yours has and slide them to its rolls. Runes whose own effect the calculator can't count say so; their traits do count.
- **Accessories:** only the traits that piece can really have, at most three, with sliders from the lowest to the highest roll, for the main stat too. A new accessory starts without traits.
- **Stats you typed in before** are still there and still count, under "Other stats". If they were your runes: add the runes, then remove them there, or they count twice.
- **What should I upgrade next?** (Optimizer): every single change to the setup you have open, the biggest gain first for your goal: enhancing, a rune, another ore, an accessory's main stat or trait, a Golemite's level, the achievement. "Try it" puts a copy in your setup.
- **Compare with another setup** (under the Calculator): damage, health, EHP, gear score and every stat side by side, and which gear is different.
- **Runes are tier 3** now, each with its real numbers (they were tier 1 and 2, much too low), Thunder Shard too. Their extra traits still roll as before: a tier 3 rune rolls those at tier 1.
- **Ward Patch** runes count: their blocked damage adds up with your ores' shields to at most 80%, and the highest block chance counts. The Optimizer puts them in armor now.
- **Healing a second** in the Calculator: Life Steal (Drain Edge and the rest) and regeneration (1% of your health a second plus your ores', measured in the game), what one hit heals, the limit of 8% of your health a hit, and where your Life Steal comes from. In the setup comparison and the Optimizer's result too.
- **Home** shows what is running or what you can start, today's numbers, your build and your last raid.
- **Gear** is cards with pictures, a search and a filter by kind; one "Add gear" button. What you wear in the calculator is pictures too, with the enhance level on them. Ores show as a coloured bar, and an ore under 10% says that it gives no traits.
- **Checked in the game (2026-12-24):** gear score with the belt off, belt and ring off, and another weapon: all within 0.1%. Corrected from it: an earring's main stat only counts for its own weapon type ("+24.7% Gauntlet Damage": pick the type in its editor); Eclipse's explosion bonus starts at 2 pieces and multiplies (50% becomes 60%, not 70%); a Golemite with Bismuth passes on 30% of Vital Power (+6% burn).
- **Echotite's second hit** counts as a full second swing, with crit and Lethality but without effects. The Optimizer can pick 10% Echotite again.
- "Damage it survives" is now called **EHP** (effective HP) everywhere.
- A build from the Optimizer opens with its runes in the sockets, and shared codes carry runes.

## 2026-12-24 - App: health, gear score, burn and skills checked against the game
- **Health:** an ore's minus health now counts in a Golemite too (Kokorite). A real build now gives 29,945 health; the game shows 29,941.
- **Gear score** no longer counts what only works in a fight: Polar Shift, Constellation, Heaven's Ascent, and Aidaite's 8% damage reduction with 2 enemies close by. The same build now gives 32,687; the game shows 32,673.
- **Dragon** also gives +25% damage and +10% attack speed, as the game's profile shows.
- **Weapon mastery** gives its damage reduction too (3-4% for some weapons), and Dreadhorn's Helmet gives 1.3% instead of 5.3%.
- **Burn, poison and Soul Burn:** one that is set off again while it is still active does nothing, so they deal less than the app said.
- **Skills:** the cooldown starts when you press the skill, not when it ends, so skills come a little more often.

## 2026-12-22 - App: it opens again right after its window was closed, and mastery 100
- With the app still running in the background (up to 3 minutes after closing its window, or as long as a macro or test runs), opening it again could show nothing: it took an unseen Windows window with the same name for its own. Now it opens its window.
- Weapon mastery starts at 100 instead of 0, also in the setups you have, so skills and mastery bonuses count in the Optimizer. Lower? Fill yours in under **You** in the Calculator.
- **Gear score was far too high** (about double for builds with shields): it now counts the weapon's own hits and health with damage reduction, not shields, dodging, stacks that build up in a fight, or what only works at night.
- **Optimizer:** "Health at least" is now **Survives at least**: effective health, 30,000 for the damage goals. A **Skill spam** goal, and Balanced counts skills. **Accessory traits** can be achievable (two useful ones, average rolls; the default), good or perfect. Echotite's second hit counts as base weapon damage, like every other effect, so it is no longer in most weapons. Krampus' shorter cooldowns count. The Armor Smith achievement (+25% Vitality) can be picked, by you and by the Optimizer.

## 2026-12-22 - App: a new Optimizer page (tested without the game)
- **Find the best build** picks everything at once: weapon, armor, ores, runes, accessories, Golemites, race and achievement, because the stat caps are shared by all of it. Goals: balanced, most damage, biggest hit (nuke), gear score, tank. It keeps to a weapon type, your own weapon, your ores, an enhance level, a least health, and your race or accessories if you want. About 13 seconds.
- **Ore amounts fit the item:** as many as lock its type (3 for a dagger, 20 for a gauntlet, 40 for a great axe, 50 for a colossal sword, 60 for a heavy chestplate; the wiki's numbers, rounded up to tens), with the molds for the exact piece. Straight swords: 4 ores, a gamble. New accessories are always the Eclipse set.
- **The result** shows each piece's multiplier, runes (weapon lines, Vitality on armor), every stat against its cap, the difference with your setup, the ores you still need and the best build with each other weapon type.
- **Corrected in the calculator:** a belt has one main stat (it counted all four; pick it in the belt's editor), Kitsune's bonuses are not in the gear score, full Shogun's 150% on the next attack counts when you fill in how often you block, and Bismuth in armor gives its whole regeneration and Vital Power from 10% of the mix.
- "Whole build" is gone (the new search replaces it). Better ores for one piece, races and armor are still there, folded in at the bottom.

## 2026-12-22 - The Forge app: macro, calculator, optimizer, gear, loot and stats in one window (raids tried live through Forge.exe; mining from the app not yet)
- **`Forge.exe`**: one download (82 MB zip) with everything in it. Python, AutoHotkey and the packages don't have to be installed; updating is a button in Settings. In the source folder `Forge app.bat` opens the same app. It starts and stops mining and boss + raids the way the launchers do; the old launchers still work.
- **Calculator, gear and setups:** weapon, armor, accessories and Golemites with their ores, runes and enhance level; damage, health, and where each stat comes from against its cap. Damage is the wiki's own calculator (forgewiki.org, CC BY-SA 4.0) with corrections from the Discord: Critical Damage cap 150%, ore synergies, Moon Knight on top of Lethality at night, every effect (burn, meteors, explosions...) from the weapon's damage before enhancing, without Lethality or crit, Ewalkerite left out of the multiplier, Golemites' armor traits. It gives the health and armor numbers of one published forge-legends build, and the damage a second of another within 3%.
- **Optimizer:** the best ore mix for one piece or for weapon and armor together, from every ore you can get in World 4, or only the ones you have. It also compares every combination of armor pieces, with their set bonuses, and every race. **What should I build?** picks the weapon, armor, ores and accessories, from the ores you have or from all of them; "Health at least" keeps it from trading all your health for damage.
- **From loot to builds:** new loot can be added to your ores with one click, and a setup shows which ores are still missing, how often your raids dropped them and about how many raids that is. Setups can be shared as a code.
- **Attack speed counts properly:** the wiki's calculator rounds ability cooldowns up to whole swings, so a bit more attack speed could lower the damage. Now it is the average. Weapon mastery bonuses and an estimated gear score are in it too.
- **Skills:** tick **Count skills** and the two best skills of your weapon count: their damage, the swings a cast costs, Skill Damage (Aidaite), Ewalkerite's 4% a second, and ore effects, which every hit of a skill can set off. Your own numbers win. Not counted: skill upgrades and the boosts of War Cry, Giant Slayer, Batter and Armorbreaker.
- **Loot:** every raid so far from `raid_wins.log`. New: after a win the raids macro saves a picture of the rewards (about a second a raid), and mining saves the pick-up pop-up after each rock (beside the mining, no waiting); the app reads the amounts from them and deletes them. The raid picture works live (2026-12-22; the coloured corner of a card was read as a 1, fixed); the mining one has not run in the game yet.
- **Stats:** for today, 7 days, 30 days or everything: raids won, average and fastest raid, gold and gold an hour, wins in a row, bosses, resurrection stones, where a raid's time goes, the rarest drops, and charts by day. The same for mining. Today's numbers are on the first page.
- **Look:** sharper pictures (256 pixels instead of 96), icons, and a light that shows whether the macro runs.
- Also a guide (ores, weapons, armor, races, runes, synergies, stat caps), stats per day, all settings of the old launcher (Discord and phone messages, logs, update, shortcut), and timers for Comet Star, Fungi Shop and World Event.

## 2026-12-22 - Raids: the Mailbox gifts are claimed and the window closed
- With an unclaimed gift the game opens the Mailbox on joining. It hides the screen the macro waits for after a rejoin. The macro now clicks Claim All and closes it. Tested on a screenshot, not live yet.

## 2026-12-22 - Raids: the daily reward window no longer freezes a raid
- While the daily reward is unclaimed, the game opens the Events window on every new server, so also when a raid starts. It stayed open over the whole fight and hid "RAID VICTORY": the macro never saw the win, and the watchdog restarted it after 5 minutes, again and again (about 7 hours on the maker's PC on 2026-12-21). The macro now looks for that window every 5 s during a raid and before each sale, clicks CLAIM and closes it.

## 2026-12-21 - Raids: click the rewards list before scrolling it
- On a win with more reward cards than the panel shows, the macro moves the mouse over the cards and now clicks once before it scrolls the list. Not seen working live yet (needs a win with more than 18 rewards).

## 2026-12-21 - Raids: claim the daily reward when the Events window opens on joining
- The Events window that opens by itself when you join (daily reward not claimed) is now used: the macro clicks CLAIM first, then closes the window with F3. Claiming makes the window stop coming back for the day. Not seen working live yet (the macro has not rejoined since).

## 2026-12-21 - Raids: the macro closes the Events window that opens by itself when you join
- If you have not claimed the daily reward, the game opens the Events window (the Daily Rewards page) on its own right after you join. It hides the part of the screen the macro reads to know the game has loaded, so a rejoin waited 150 s three times and then the run was restarted as hung (3 times in 40 minutes on the maker's PC). The macro now presses F3 to close that window while it waits for the game. Tested live: "the Events window is open: closing it", back in the game after 25 s. Claiming the daily reward also stops the window from opening.

## 2026-12-21 - Raids: a missed click on Dungeons is tried again
- When the F3 menu opens on the daily reward page (you have not claimed it), the click on Dungeons in the sidebar can do nothing, and the run stopped with "timed out waiting for the Tower of Hell card" (one error in an 11-cycle run). It now clicks Dungeons again, up to 3 times. Not seen working live yet: it needs an unclaimed daily reward.

## 2026-12-20 - Raids: a slow rejoin gets 150 s to load, not 60 s
- A tester's game takes about 62 s to load after a rejoin. The macro gave up on each try at 60 s, left again and started the load over, so three tries in a row failed and one rejoin took 188 s. It now waits 150 s per try. Not tried on a slow PC; here the game loads in about 24 s. When a rejoin try times out, the log now also says what was on screen, so a stuck rejoin can be diagnosed from the tester's logs.

## 2026-12-20 - Raids: the E prompt is looked for over a wider part of the screen
- A tester at 1920x1080 walked to the boss door, the E prompt was on screen, and the macro never saw it: the prompt sat at 35 % of the screen width and the search only covered 40-60 %. It now looks at 25-75 % of the width. The picture patch it matches is unchanged (it finds that prompt exactly). Tested live at 1920x1080: the door was reached and the boss killed.

## 2026-12-20 - Raids: the boss door turn no longer misses the Shop tab
- Before the boss door the macro opens the inventory (T) and clicks the Shop tab to put the camera north. The inventory slides up after T, and the macro read where "Shop" was while it was still moving (about 40 px too high), so the click missed, "Go to Race Menu" never showed up and every boss run ended in an error and a rejoin. It now waits 0.8 s, reads the tab again, clicks, and if the shop still does not open it tries once more. Tested live: a full run of 9+ cycles with no lost raid.

## 2026-12-20 - Selling works again after the game's inventory update
- The game gave the inventory a new look: the Sell tab next to "Personal Stash" is now a sans-serif "Sell" with corner brackets, and the macro no longer recognised it ("didn't see the inventory's sell button"), so no sale worked, in mining and in the raids. The macro now knows the new button too (and still the old one). Tested live: a whole sale, tab to YES, ends with "sold from the inventory!".

## 2026-12-19 - Raids: hold mode finds the boss by facing one side at a time
- Waves 8-10 no longer spin to look for the boss. The character faces W, D, S, A in turn, each for 2 boss bar readings (about 2.8 s), and when a reading shows the bar falling (2 %/s or more) it turns back to the side held during that reading and stands still. A bar reading arrives about 1.3 s after the hit it shows, so a spin always stopped on the wrong side. If the damage stops it tries the next side once, then looks again from the start. The log says which side it is on.
- The skill and the stand-still decision now use each reading's own fall (`HIT_RATE`, 2 %/s) instead of the smoothed rate, so one big hit no longer counts as two readings. The skill (waves 8 and 9) needs 3 readings in a row at 4 %/s or more (`SKILL_HIT_RATE`): a raid had cast it after the bar fell only 4 %.

## 2026-12-19 - Raids: the skill on waves 8 and 9 needs repeated hits
- The once-per-wave skill (waves 8 and 9) now waits for 3 damaging boss bar readings in a row (`SKILL_MIN_HITS`), not a single reading: a lone drop of the bar can be the reflection of our own damage. Wave 10 (a cast on every cooldown) is unchanged.

## 2026-12-19 - Raids: slower spin on the boss waves, and hold waits for real damage
- Waves 8-10: each spin key is held 200 ms (was 70), one turn takes about as long as one boss bar reading, so the character stops nearer the side that hits. Standing still now also waits for damage actually seen on the bar (before, the bar appearing was enough, and it stood still facing a random way for 3 s).

## 2026-12-19 - Raids: no camera tilt and no centering by default
- The raids no longer tilt the camera straight down at the start of a cycle and no longer walk the character back to the middle of the arena. Drift was never a problem in practice, and a revive resets the camera anyway. `--topdown` and `--arena` turn them back on (the re-tilt after a revive only runs with `--topdown`).

## 2026-12-19 - Raids: the camera after a revive, and skills only after real damage
- After a resurrection stone the game puts the camera back to the side view. The macro now tilts it straight down again (and checks the arena reference still fits, taking a new one if not); before, the drift correction read garbage for the rest of that raid.
- Boss waves: the x skill waited only for the boss bar to show up (a benefit of the doubt, meant for standing still), so it could fire before any damage. It now waits until the bar has really been falling, and only goes on while it keeps falling.

## 2026-12-19 - Raids: hold still while the boss takes damage (waves 8-10), shorter pauses between clicks
- Boss waves 8, 9 and 10: the character spins until the boss bar starts to fall, stands still and attacks while it keeps falling, and spins again after 3 s without damage. This was the "hold" mode, used only up to wave 9 and off by default; it is now the default and covers wave 10. (The overnight test of 2026-12-15 had spin faster and safer in wave 10: 45 s against 55 s, and 0 raids lost of 28 against 3 of 27.)
- The pause after every menu click or key press is 350 ms instead of 700, and the mouse hovers 60 ms before a click instead of 120.

## 2026-12-19 - Raids: slower spin
- The spin keys (W A S D) were held 50 ms each; now 70 ms, so the character turns a little slower and the attack seemed to land more of the time.

## 2026-12-19 - Raids: finds the Tower of Hell card with the new dungeon
- The game added the Frostbound Workshop dungeon, so the Dungeons page has four cards and Tower of Hell moved from the 2nd place to the 3rd. The macro looked for its name only up to 60% of the screen width and stopped after the boss with "timed out waiting for the Tower of Hell card". The search now covers up to 74%.

## 2026-12-18 - Raids: the rejoin no longer waits forever for Roblox
- Leaving the game closes Roblox's window. The rejoin waited for Roblox to be in front before it launched the game again, so a closed or hidden window left the macro paused for good (overnight 2026-12-18: no raids at all). Now the rejoin brings the Roblox window forward itself, and still stops on F6 / F8.

## 2026-12-17 - Raids: two reading fixes
- A raid that starts is also recognised when the screen text reads "NE-MIES LEFT" (before: the macro waited 90 s without attacking, then restarted the cycle).
- On Roblox's "Same account launched experience from different device" message the macro clicks the real Reconnect button (before: it clicked the word in the sentence above it and never reconnected).

## 2026-12-16 - Raids: a picture when the boss door is missed
- When the macro walks to the boss door and never sees the E prompt, it saves the screen (`door_missed.png`), and `Send logs - raids.bat` includes it at full size.

## 2026-12-16 - Raids: teleport when YES can't be read
- If the macro reads "Do you want to teleport" but not the YES button, it now clicks where YES sits under the question, instead of stopping with "no YES button".
- Text is read with the English recognizer when one is installed (before: your Windows language). The log's first lines say which one is used.

## 2026-12-16 - "AutoHotkey is not installed" when it is
- AutoHotkey v2 installed without admin rights (into your own AppData folder) or into a folder you chose is now found by `Start raids.bat`, `Test what raids sees.bat`, `Setup.bat` and the log collector. Before, they only looked in Program Files.
- Fixed right after: that change broke `Start raids.bat` for everyone (it only said "2. Install it with the default settings"). Run `Update.bat` again.

## 2026-12-16 - Raids: a new, more reliable way to turn to the boss door
- **What you will see:** after the teleport to the temple the macro now presses T, opens the Shop, opens the race menu and closes it again. That puts the camera back facing north. It then turns with the arrow key and walks to the door. Menus flashing there is normal: it never clicks Buy or Reroll.
- **Why:** the old mouse-drag turn depended on your camera sensitivity and screen scaling, so on some PCs it missed the door. The arrow key turns the same on every PC (tested at sensitivity 0.2, 0.52 and 1.0), and it no longer matters which way the camera was left.
- The boss fight's opening turn uses the arrow key too. The per-PC "turn calibration" at the start of a run is gone.
- Tested live at 2880x1800 (a full boss kill) and at 1920x1080 (to the start of the fight). Then a 5 hour run at 2880: 19 of 19 door turns reached the door, 66 raids won, 0 lost. NOT tested: low frame rates, other screen sizes, and the check that skips the quest NPC's E prompt next to the door.
- `boss.ahk`: `FaceNorth`, `TURN_DEG` 35 (degrees right of north), `BOSS_TURN_DEG` 34; `FindE` searches a taller area (the camera is level after the reset). If a menu button isn't found, the log now says what was on screen.

## 2026-12-16 - Raids: a stall that sells "sold" but never raids now stops the run; the sale waits for Roblox (NOT yet tested live)
- 2026-12-16 03:45 to 07:14: after raid 1 the screen said "stash is full", the sale reported "sold" every cycle, yet no raid started for 3.5 hours (a timeout + rejoin every ~10 min, never enough errors for ERRORS_MAX 10).
- `gNoStart` (raids.ahk): 3 "timed out waiting for the raid to start" errors with no raid fought in between stop the run with an urgent alert (log says `finished`, the watchdog ends too).
- `SellStash` tries up to 3 times; each try first waits in `Gate()` for Roblox to be in front (the Python sale aborts with no result when Roblox leaves the front, which used to count as a failed sale); a pause in Gate no longer eats the 150 s limit.
- `HitStashFull` (raiddetect.ahk) also matches "stash is full" (the game's own message was "... filled all the available slots", the 03:45 screen said "<name>'s stash is full").
- `RejoinGame` no longer calls `WinActivate` (it pulled Roblox forward every 1.5 s) and waits with `Nap` instead of `Sleep`: F6 pauses / F8 quits during a rejoin (they did nothing before), and a Roblox that is not in front pauses the macro until you bring it back. Startup still brings it forward once.
- Not known: why the sale says "sold" while the stash stays full. Validated only (`/validate` exit 0).

## 2026-12-16 - Raids: a run that never got to its sale sells at the start of the next cycle (NOT yet tested live)
- 2026-12-15 22:44 a raid ended in an error before the 4-raid run's sale; 3 hours later the stash was full, FIND MATCH did nothing and the macro looped (boss kill, FIND MATCH, 10 min timeout, rejoin) without a single raid. The "full stash" check in `StartFromMenu` did not see the game's refusal.
- `gUnsold` (raids.ahk): true at start and whenever a run begins its raids, cleared by a successful sale. At the start of a cycle that begins at the menu, if it is still true, `SellStash` runs first. So an errored run, or a restart, always sells before the next boss. The normal sale after the 4 raids is unchanged.
- Validated only (`/validate` exit 0). The macro that was running keeps its old code until it restarts.

## 2026-12-15 - Raids: why raids are lost, and the revive that was not clicked
- All 10 lost raids of 192 (3 of them today) were lost in wave 10, with the two bosses at 20-115% health: the character dies to them. Of the three losses with the death watch running: 17:51 the macro clicked the stone's title instead of REVIVE (fixed earlier); 20:54 the REVIVE popup stood on screen for 8 s but the HP bar was misread as "367" (OCR of "0 / 28,347"), so `dead` stayed false and nothing was clicked; 16:49 no revive attempt either. `DeathCheck` now also counts the word **Revive** being on screen as dead (that word exists only on the death popup).

## 2026-12-15 - New: `Setup.bat` (one double-click installs what the macros need)
- **`Setup.bat`** checks Python (3.12 / 3.13), the Python packages (installs them), **AutoHotkey v2** (installs it with winget, or says where to download it; only the Raids macro needs it) and Windows text recognition (OCR) for English (only Raids), and prints an `[OK]` / `[X]` list ending in "Everything is ready" or what to fix. `python setup_macro.py check` only looks.
- **If you update and use the Raids macro for the first time, double-click `Setup.bat` once.** Mining-only users need nothing new.
- The README quick start is now: download, `Setup.bat`, game setup, go (mining through the launcher, raids through its "Raids" mode or `Start raids.bat`).

## 2026-12-15 - Python macro: a wide menu-size range broke the 1920x1080 sale (fixed), 1280x720 selling is a known limit
- I widened `WIDE_MENU_SCALES` to 0.30-1.50 for every screen to help 1280x720: the 1080 sale then failed twice ("didn't see the inventory's tab button", then a false "Disconnected" stop) and sold again with the old 0.45-1.35 range (A/B on the same screen). Now the old range is used everywhere and `WIDE_MENU_SCALES_SMALL` (0.30-1.50) only on screens narrower than 1500 px. Lesson: test the 1080 and 2880 flows after touching shared matching ranges.
- At 1280x720 the sale still fails: the inventory tab (0.54x) and the close button (0.44x) are found but the SELL button's best match is 0.77 at 0.62x, under the 0.82 minimum of the wide search (each button scales differently). Not changed (the threshold guards a click). Raids work at 1280x720; selling there needs a human or a lower threshold tested with care.

## 2026-12-15 - Raids: screen sizes tested live (one PC, this panel)
| size | Windows scaling | door | boss | raids / menus | sale |
|---|---|---|---|---|---|
| 2880x1800 | 150% | 5.1 s | dead 28 s | 4 of 4 won (14:47) | sold |
| 2560x1600 | 100% | 5.2 s | not run | not run | not run |
| 1920x1200 | 100% | 5.1 s | not run | not run | not run |
| 1920x1080 | 100% | 5.1 s | dead 25-32 s | 7 of 8 won over 2 cycles (14:59, 15:06) | sold |
| 1600x1000 | 100% | 5.2 s | dead 30 s | 1 raid won (revive used) | sold |
| 1280x720 | 100% | 5.1 s (1 of 2 first tries walked into a world sign, the retry rule recovered) | dead 31 s | 1 raid won (revive used) | FAILED (the Python menu search measured the menus at 0.44x its pictures and missed the inventory's sell button) |
- The 552 px drag turns 103-106 degrees at every 100% size and 70 at 2880 (150%): the gain follows the Windows scaling. `CalibrateTurn` measured it at every size (compass read at 1080/1280/1600/1920x1200/2560; unreadable ones fell back to 4.0 px/deg = 6 x dpi/144, a 368 px door turn).
- At 1280x720 and 1600x1000 the skill cooldown label ("Unstoppable Force (17s)") is often not read (4 of 6 presses logged "NO cooldown showed" against 2 of 35 at 1080/2880): the macro then retries the press every 3 s. Not fixed. The earlier cast start (0.4 s before the cooldown ends) did not change the retry rate at normal sizes (2 of 35 before and after).
- Not tested: a full 4 raid cycle at any size below 1080, 2560x1440, 3840x2160, 1366x768, 1600x900 (this panel does not offer them), a Windows scaling of 125% or 175%.

## 2026-12-15 - Raids at 1280x720 (and the first successful revive)
- **Revive works:** at 1280x720 raid 1 died in wave 10 with the bosses at 20% and 4%; the death screenshot shows the popup: a Resurrection Stone icon, a **REVIVE** button under it and "Once per raid / 5 left". With `Revive` first in `REVIVE_WORDS` the macro clicked the button (640,592), the character was back at 28,084 / 28,347 HP and the raid was won (217 s).
- **Gain by Windows scaling, not by width:** the 552 px drag turns 103-106 degrees at 1280x720 and at 1920x1080 (both 100% scaling) and 70 at 2880x1800 (150%). The unreadable-compass fallback now scales 6 px/deg by the Windows DPI (`6 x dpi/144`: 4.0 at 100%), not by the width, and the "tuned setup" that skips calibration is `TunedSetup()` = 2880 wide AND 144 DPI.
- **Small screens (width < 1700):** every ordinary scan is OCR'd enlarged `Max(2, 1920/width)` times (the small labels SQUAD and FIND MATCH were not read at 1x/1.5x). The teleport question is read on an enlarged crop (`AskScan`) when the whole-screen scan misses it; `HitSquadLabel` also accepts the OCR misreadings SOUAD / SOUAO; `HitMapOpen` also accepts the map's "Click waypoints to teleport!" line (the world chat can run into the title). At 1280x720 the door was reached in 5.1-5.2 s (2 attempts out of 3: the first walked into the big "ASURA'S" world sign after a 1-2 degree turn error and the retry rule recovered), the boss died in 31 s, the squad arrow, FIND MATCH, waves and the death handling all worked. The 1080 E-prompt patch matched at 1280x720 too.
- **Not working at 1280x720:** the Python selling step (`forge_topdown.py --test-sell --stash-only`) failed: "didn't see the inventory's tab button", then it measured the menus at 0.44x its pictures and "didn't see the inventory's sell button" (its template search range probably does not reach 0.44x). Not touched (the Python macro; selling at 1080 sold every time). Also not seen at 720p: wave 9 (the wave counter missed it: "wave 8: 121 s") and a full 4 raid cycle.

## 2026-12-15 - Raids: first live death (1080): the stone is read, the click probably missed; per-width E patch lookup
- Raid 2 of the 1080 long run (17:50): wave 10, HP read 3,202 / 28,347, then "RESURRECTION STONE ... REVIVE" in the low-middle text, `DeathCheck` clicked at 932,844 twice and re-equipped the sword; the raid still failed 12 s later. The click went to the first word that matched (`Resurrection`, the stone's title) while "REVIVE" is probably the button: `REVIVE_WORDS` now tries `Revive` first. No picture was saved: the 12 per-run low-HP shots (OCR misreads like "21/3002") were used up before the death; death shots now have their own count (8). Still to see on a real death: whether the REVIVE click revives (`death_*.png`).
- `FindE` looks for `templates/e_prompt_core_<game width>.png` first (cut with `tools/cut_e_patch.py FRAME.png --check "frames/*.png" --write`, which finds the prompt in a real frame at any size and reports false matches), then the 2880 and 1080 patches. Tested on the 2880 door frame: it finds the prompt (the 1080 patch scaled x1.48) and the 30x41 patch matches only the two real prompts of the 32 frames.

## 2026-12-15 - Raids: the skill is started 0.4 s before its cooldown ends; a Stop message for the launcher
- Wave-10 casts were 19-22 s apart for an 18 s cooldown: the count started when the animation ended and UseSkill first stops attacking for 0.6 s. Now `nextSkill` counts from the press and the cast starts `SKILL_LEAD_MS` (0.4 s) early, so the press lands ~0.2 s after the cooldown (target ~18.5 s apart, ~8% more casts in wave 10). Watch the "pressed but NO cooldown showed" count: an early press does not fire and costs a 3 s retry.
- `raids.ahk` quits (same as F8) when it receives window message 0x5555: the launcher uses it for its Stop button (a keystroke sent from another script does not trigger another script's hotkey).

## 2026-12-15 - Raids: x skill once in waves 8 and 9 (only above 50% boss health), on cooldown in wave 10
- Game facts from the user: the skill-damage buff grows 4% a second to a cap of 140% (35 s) and resets on every cast; x dashes the character off the boss; wave 10 bosses have far more health and hit back; a damage buff lasts the first 15 minutes of the raids. Rule: waves 8 and 9 get one cast each, and only while the boss bar reads above 50% (`SKILL_MIN_BOSS_HP`; a boss already low is finished by the swings); wave 10 casts on every cooldown. Before: every cooldown in waves 8-10 (~5 casts a raid). `SKILL_FROM_WAVE` 8, `SKILL_SPAM_WAVE` 10, `castWave` per raid; `BOSS_WAVE_FROM` 8 keeps the HP watch and the hold variants apart from the skill setting. (A 36 s gap rule was considered and dropped: wave 9 lasted 8-19 s in four raids.)
- Measured at 1080 (this rule, without the 50% condition): raid 1 won 171 s, raid 2 won 217 s, **raid 3 lost in wave 10** (boss bar at 30%; wave 9 lasted only 8 s, its cast came 3 s before wave 10, so the first wave-10 cast was 21 s into the wave), raid 4 won 225 s. First raid started 16:39:26, raid 4 ended 16:53:52: **14:26** for four raids, under the 15 minute buff. Old rule at 1080: 216, 188, 242, 189 s (4 of 4, 14:47). **2880 regression with the same rule (plus the 50% condition): 4 of 4 won (230, 211, 179, 214 s), 14:47 from the first raid start to the end of raid 4, door in 5.1 s, boss dead in 28 s, sale "sold".** One loss in seven raids at 1080 so far (about 4% was the rate at 2880). The death watch did not fire (no DEAD line, no death screenshot): the revive stone has still never been seen; the HP OCR drops digits at 1080 too ("21/3002").

## 2026-12-15 - Raids at a real 1920x1080: the boss step works (door in 5.2 s, boss dead in 32 s)
- Tested with the PC's display switched to 1920x1080@120 and Roblox in fullscreen (F11), not a resized window (a window lays the UI out differently). Switch with `ChangeDisplaySettingsEx` (temporary; a reboot restores 2880x1800).
- **The door turn: "92" is a pixel count, not 92 degrees.** `TURN_DEG` 92 x `PX_PER_DEG` 6 = a 552 px right-drag. Measured with an arrow-key ruler (Roblox turns 120 degrees a second on Left/Right, so 767 ms is exactly 92 degrees; compare the compass change of that with the compass change of the drag, both from the same start): the 552 px drag turns **70.3 real degrees at 2880** (69.3 and 70.8) and **104 at 1080**. So the door needs ~70 degrees; the same 552 px over-turned by ~34 degrees at 1080 (shrine far to the left) and every angle sweep (88-96) missed.
- `CalibrateTurn` (boss.ahk, once per run, not at 2880 width where the 6 px/deg is tuned and untouched): measures the drag against the arrow ruler, sets `PX_PER_DEG` so the door turn is `DOOR_REAL_DEG` = 70.3 real degrees (372 px at 1080; plain width scaling predicts 368). Compass unreadable: `6 x width/2880` px per degree (two data points, `shortcut:` in the code). The camera is dragged back at the end. Also covers other mouse sensitivities. `CompassHeading` reads the diagonal labels (NE NW SE SW) of the compass strip by OCR (one-letter labels are not read; several enlargements are tried); the strip is not linear, so only differences measured over the same stretch are used.
- Rejoin "game loaded" check looked for the Leaderboard tab only down to y 0.12; at 1080 its text ends at 0.126, so every rejoin looked unloaded for 3 minutes. Crop now 0.16.
- Teleport "YES" is not read on a whole-screen scan at 1080: `FindYes` rescans just the question at OCR scale 3 when the full scan misses it.
- E prompt: the 2880 patch cannot match at 1080 (the box is 66 px against 75: the UI does not scale with width). `templates/e_prompt_core_1080.png` was cut from a real 1080 frame (6 real prompts, nothing on 156 other frames); `FindE` tries both. No E counts before 3.5 s of walking (`MIN_WALK_MS`): the waypoint's E sits much nearer than the door's and was taken for it.
- `RightDrag` rounds its distances (a calibrated gain makes floats, `//` wants integers).
- Reliability reference: overnight at 2880, 42 door walks, all found the door's E in 3.9-5.4 s, 3 soft misses.
- Tried and removed: arrow-key turns for the walk itself, a compass-heading turn (target heading), angle sweeps. They were built on the wrong idea that 92 was real degrees.
- Lessons: measure what the known-good setup really does before tuning the new one; a script that includes only raidlib.ahk gets an "unassigned variable" warning dialog (hidden behind fullscreen Roblox, it looks like a hang): keep functions in the file that defines their variables.
- Not yet verified at 1080: raids (F3 menu list y, FIND MATCH, wave counter, HP bar, arena drift, Go To Island), selling, a long run. Other sizes (2560x1600, 1920x1200, smaller) untested; the E prompt needs a patch per size.

## 2026-12-15 - Other resolutions: first look at 1920x1080 (work in progress)
- Test setup: Roblox windowed with a 1920x1080 CLIENT area in physical pixels (this panel is 2880x1800 at 150% scaling, so PowerShell's 1920x1200 is not the real size). Real shots: `research/` is untracked, 1080 shots live in the session scratch folder.
- `tests/test_raid_detect.ahk` can now run on resized copies of the shots: env `FORGE_SHOTS` (folder), `FORGE_SHOT_W`, `FORGE_SHOT_H`. Default is unchanged (2880x1800, 928 checks, 0 failed). The same shots shrunk to 1920x1200 give 12 fails, all small text (teleport question, boss name, wave counter). OCR upscaling through `Scan.File` made it worse (its coordinates are not mapped back), so that is not a valid probe.
- Real 1080 findings so far: horizontal fractions match the 2880 shots to 0.001 (UI scales with width); vertically the centred panels follow `y = H/2 + (y2880 - 900) * W/2880`; edge-anchored HUD is still to be checked. `SQUAD_ARROW_DY` is better scaled by width (44/2880) than by height. `MAP_ICON` is right as it is. `FindMatch`, `SquadLabel`, `TowerCard` fire; `EventsMenu` ("Dungeons" at y 0.37) misses its region (0.40-0.52); the map title is read "Minimop" live, so `HitMapOpen` now accepts one-letter OCR slips (`FindRaw`, same region).
- Later 2026-12-15: `SQUAD_ARROW_DY` (now of the width), the map-icon nudges and the teleport YES retry offsets scale by `gw/2880` (exact no-op at 2880). The centred-panel formula does NOT hold for the F3 list: "Dungeons" is at y 0.45 (2880x1800) and 0.37 (1920x1080) where the formula says 0.447, so `HitEventsMenu` now searches y 0.33-0.52. `Scan.Screen` maps coordinates back correctly with `scale` (the OCR library does it); only `Scan.File` does not. Not scaled: `PX_PER_DEG` (camera sensitivity, not window size; measure a turn live first).
- Open: the teleport question ("Do you want to teleport to...") is not read at all at 1080 on a full-screen scan (needs a tight region with OCR scale, untested live), YES offsets (0, -22, -40, -10 px) and map-icon nudges should scale by width, the E-prompt patch, `boss_bars.py` / `arena_shift.py` (arena_shift uses a fixed 720x450 resize, wrong for 16:9), ARENA_TOL_PX / dash distances.

## 2026-12-15 - Watchdog: a fresh start is not "quiet"
- The watchdog judged a just-started macro by the OLD log's age, so after one hang it restarted the macro every 15 s (each restart rejoins the game) until it gave up. Quiet time now counts from the macro's start at most.
- Cause of that hang: a `tail -F` left reading raids.log kept the macro's log lines from being written (tested: 150 of 150 appends failed with it, 150 of 150 worked without) (Log() drops a line after 8 tries), the log looked dead and the watchdog killed a healthy macro. Never follow raids.log with tail; read it with a shared-read open (poll.ps1) or `Get-Content -Tail`.

## 2026-12-15 - Raids: HP watch, resurrection stone at 0 HP
- User: dying in wave 10 is not hitting the boss enough; if the character dies use the resurrection stone (a button low in the middle
  of the screen) and take the sword out again. `DeathCheck` (every 2.5 s from wave 8): OCR of the bottom middle gives the HP numbers
  (tested on saved frames: "17,722 / 28,347"). At 0 HP and a button whose text has Resurrection/Resurrect/Revive/Stone it clicks it,
  waits 2.5 s and does 1, 2 (sword out). It never clicks while alive (the item's name also sits in the hotbar).
- The button's real text is not known: below 30 % HP and at death it saves a screenshot (`lowhp_*.png`, `death_*.png`, max 12 a run,
  in `%LOCALAPPDATA%\ForgeMacro`) and logs the low-middle text ("hp 0/28347 DEAD; low-middle text: ..."), to fix `REVIVE_WORDS` from the
  first real death. No tracking of the boss: a death is still ~1 raid in 25 (wave 10).

## 2026-12-15 - Raids: spin is the default again (A/B result)
- Overnight A/B, 91 raids (01:34-08:15): **spin 62/63 won, mean 208 s (median 204); hold 25/28 won, mean 217 s (median 216)**. (At the time of the switch it was 28/28 against 24/27; the 3 hold losses and the 1 spin loss were all in wave 10.) Hold (all waves, then
  waves 8-9 only) was faster in wave 9 but gave no total gain and lost 3 raids in wave 10 (also when wave 10 itself spun).
  `HOLD_MODE` now defaults to "spin"; `--hold` and `--ab` bring the variants back.

## 2026-12-15 - Raids: hold only in waves 8-9 (HOLD_MAX_WAVE)
- Overnight A/B after 16 spin and 12 hold raids (all won): both ~215 s. Hold was faster in wave 9 (27.5 s against 35.6 s) and slower in
  wave 10 (55.2 s against 44.9 s; two bosses, so standing still while one bar falls leaves the other boss unhit). The hold rule now
  applies up to `HOLD_MAX_WAVE` = 9; wave 10 always spins.
- x's dash measured on the recorded Potato frames: ~70 px (one clean reading), well under the 90 px drift tolerance, so no counter-key.

## 2026-12-15 - Raids: the teleport YES retries higher when the question stays up
- 02:13-02:14 (comet star event up): the map teleport question stayed on screen after the YES click, 3 times. OCR put YES at y=1010,
  the button's centre is ~972 (earlier clicks at 973-996 worked, so the text position drifts down). `GoToBossDoor` now clicks YES,
  and while the map stays open tries y offsets -22, -40, -10 (5-8 s each) before giving up.

## 2026-12-15 - Raids: wait 15 s after the boss dies before the first raid
- Overnight, twice (01:24, 01:49): the F3 menu opened 3 s after the boss kill, FIND MATCH was clicked, the game showed "Traveling..."
  and came back to the menu with no raid; the 90 s wait timed out and the recovery cost ~4 min and another boss kill. After a boss kill
  `FightBoss` now waits 15 s (was 3 s), as in the manual boss-then-raids run that worked (raid started ~20 s after the kill).

## 2026-12-15 - Raids: FIND MATCH again when the raid hasn't started after 40 s
- Overnight run, 01:24: after the boss kill FIND MATCH was clicked, the screen showed "Traveling..." and the game came back to the
  menu without a raid; `WaitRaidStart` waited 90 s, timed out, and the recovery went to the boss door. It now clicks FIND MATCH once
  more when the menu is still up after 40 s (recovery still follows at 90 s).

## 2026-12-15 - Raids: boss waves A/B (hold vs spin), per-raid stats file
- `HOLD_MODE` (`--hold` / `--spin`; default "ab"): in boss waves 8-10 the "hold" variant stands still while the boss bars fall
  (`bbHitAt` within `FACE_PATIENCE_MS`) and spins only after 3 s without damage, the rule that works in the boss fight. "ab" runs
  hold on odd cycles and spin on even ones, so each variant gets every raid position. The summary line names the variant and each
  raid appends `time,cycle,raid,variant,result,secs,wave8,wave9,wave10` to `%LOCALAPPDATA%\ForgeMacro\raid_stats.csv`.
- `FACING_TEST` is off by default (`--facing-test` turns it on): its raid 3 died in wave 10 and its wave-10 readings were
  invalid (a 2.6 s dwell leaves under two bar readings, so `BarRateSince` gave -1). Its wave-8 "25x" is one reading, probably
  the slow Golem arriving, not a proven gain.
- Overnight 2026-12-15: game preset Low, Roblox quality 10, toasts off, PC display-off/sleep timeouts off on AC (restore commands in
  the scratch notes: `powercfg /change monitor-timeout-ac 10`, `standby-timeout-ac 300`, `ToastEnabled` = 1).

## 2026-12-15 - Raids: boss "dead" check waits 8 scans; a boss-only run resumes a fight already on
- On Potato graphics a boss run was called dead after 17 s: the cutscene between two Skips hid the bar for 3 scans. `barGone`
  now needs 8 (the ticket loot still ends the fight at once). The character stood idle in the live fight until a second run.
- `FightBoss(resume)`: with `--boss-only`, a boss bar already up at the start (stage "fight") carries on with that fight: no weapon
  swap, camera turn or forward walk, phase 2 rules. Watched live: dead after 21 s, ticket loot showed.
- Display note: StarDesk's virtual display became the only screen (2556x1179) and the macro could not find the F3 menu or the
  FIND MATCH button. At 2880x1800 it works. Game settings: Roblox Graphics Quality 10; the game's own Graphics Preset tested
  on Potato (Effects Off, other players hidden, render distance 200). Baseline: Medium preset, Effects Reduced, Bloom on.

## 2026-12-14 - Raids: `--record` (data for hitting the boss; changes no behaviour)
- Bosses are different colours and the arena is full of red hazards and explosions, so a colour locator is out. Spinning on the
  spot (50 ms a key) only hits when the boss walks up to the character; the Golem in wave 8 stands ~700 px away, and the old
  `--facing` mode went round W/D/S/A for 4 minutes without the bar dropping. Plan: find the boss from what differs from this
  raid's wave-1 reference picture (the arena code already aligns on the red patches; against another raid's picture it can't:
  response 0.02-0.08), and/or pick the direction by the bar falling.
- `--record`: in raid 1, waves 8-10: `capture_shot.py` takes 100 frames at 1 per second into `research\raids\rec_<time>_w<N>`
  (with that raid's `arena_ref.png`), and every boss bar reading goes to `%LOCALAPPDATA%\ForgeMacro\rec_bars.csv`
  (A_TickCount, bar sum, wave; the "rec:" log line has the tick the frames start at). Not run yet.

## 2026-12-14 - Raids: z stays off (x only)
- Tried z with x on the boss waves and reverted it at the user's request. Next: the facing experiment (raid 3 of a cycle) is the
  untested lever for the boss waves; its "facing test" lines in raids.log have never been produced.

## 2026-12-14 - Raids: boss skill only after good damage, forward walk 5 s
- Phase 2: the skill (and so the spinning after it) waits until the boss bar is `BOSS_SKILL_DROP` = 5% below its highest reading
  since the Skip (the last run fired it 2 s after the Skip, on a bar still settling). Logs "good damage ... skill allowed".
  Both forward walks 4000 -> 5000 ms. Not watched live (the user: fine for now).

## 2026-12-14 - Raids: boss fight - skill in phase 2 only, shorter forward walk, spin after the skill
- User: the boss's air attack landed while the character walked under it, then it walked past the boss and never turned back.
  `BOSS_FORWARD_MS` and `BOSS_SKIP_FORWARD_MS` 6000 -> 4000; `BOSS_Z_PHASE1` off (z only in phase 2, once the swings land);
  after the first skill in phase 2 the character spins (W, A, S, D) instead of standing still, until the next Skip. Not watched live yet.
- Door-walk fix from the entry below watched live: missed the door after 12 s, rejoined (24 s), reached the door in 5.2 s.

## 2026-12-14 - Raids: a missed boss door rejoins once and retries
- Cause (raids.log): the 92 degree camera turn is relative. Every door walk that worked came right after a rejoin (6 s);
  every miss came with a camera left turned by an earlier run (a boss run, or a restart at the door), and the generic
  recovery restarted from that same camera, so it missed 7 times in a row (14:24-14:44). The 109/125 ms "successes" were
  the character already standing at the door.
- `BossHalf`: a "without the E prompt" miss now calls `RejoinGame()` and tries `GoToBossDoor()` once more. `WALK_TIMEOUT_MS`
  20 s -> 12 s (a good walk is ~6 s). Not watched live yet.

## 2026-12-14 - Raids: rejoin in 29 s, only at the first start and after errors; slow loads rejoin again
- `RejoinGame()` waits for the game's HUD ("Leaderboard") instead of fixed sleeps: 29 s (was 66-100 s). Not loaded after
  `REJOIN_LOAD_MS` = 1 min: leave and join again, up to 3 tries.
- BossHalf rejoins only before the first boss run after the start (and after errors, in RunForever). Between cycles the
  raid half ends with Go To Island, which moves servers and resets the camera (user), so no rejoin is needed there.
  (Earlier today a respawn was tried for the camera and a rejoin every cycle: both replaced by this.)
- Tried to undo the top-down camera by hand (drag up, i keys, o keys): the zoom keys stopped responding once zoomed fully in;
  not needed now.

## 2026-12-14 - Raids: rejoin before every boss run again (a respawn keeps the camera angle)
- The character reset before the boss did not fix the tilted camera (user: a respawn keeps the camera angle; only leaving
  and rejoining resets it). `BossHalf` rejoins every cycle again; `--no-rejoin` skips it.

## 2026-12-14 - Raids: boss phase tweaks, rejoin only at the start, reset instead of rejoin between cycles
- Phase 1: z is pressed once (no retry 3 s later, it came too late). Phase 2: once the boss bar falls the character
  stands still and attacks (walking on carried it past the boss); it walks only before damage starts and spins only when
  no damage is done for 3.5 s.
- Rejoin before the boss only on the first boss run after the start (`didRejoin`, errors still rejoin). Coming from a raid
  cycle the camera is left tilted straight down (the walk to the door then timed out): BossHalf does a character reset
  (Esc, R, Enter) first. The reset run got to "walking to the door" fine; not watched to the end (stopped by the user).

## 2026-12-14 - Raids: rejoin before every boss run; Roblox brought forward on autostart
- `REJOIN_BEFORE_BOSS` (`--no-rejoin` turns it off): BossHalf leaves and rejoins first (~100 s). `--live --autostart`
  now brings Roblox to the front itself (a test run waited 40 s for the window).
- Watched: rejoin, door, z in phase 1, Skip, 6 s forward, "hitting the boss" in phase 2, x fired, boss dead after 33 s
  (was 41-73 s). The cooldown check read z's "(11s)" as "(Ils)": the check now accepts I/l/O for digits.

## 2026-12-14 - Raids: boss phase 1 uses z once, right after the forward walk
- The z skill (a powerful overhead slash) fires once when the first forward walk ends, before any spinning (2 tries if no
  cooldown shows). `BOSS_Z_PHASE1`, `BOSS_Z_ANIM_MS` in boss.ahk. `UseSkill` takes optional keys and animation time.

## 2026-12-14 - Raids: boss fight phase 2 (after the Skip) reworked
- After the Skip the cutscene puts you back at the phase-1 start spot: walk forward `BOSS_SKIP_FORWARD_MS` = 6000 ms (was 2000),
  as at the start.
- Phase 2 reads the boss bar from pixels (`boss_bars.py` works on the Asura bar: same place as the raid boss bars, 0.992 on
  the full-health shot). Bar falling = hitting: then just hold W and the skill is allowed (x only once the swings land,
  never in phase 1). No fall for 3.5 s: spin W/A/S/D to find the boss again. Logs "phase 2 hitting / no damage" lines.
- Not watched live yet.

## 2026-12-14 - Raids: leave and rejoin the game as the recovery
- `RejoinGame()`: Esc, L, Enter to leave, then `roblox://placeId=76558904092080` to join again (The Forge), wait for the
  window and 35 s of loading. Watched live: back in the game in 66 s, camera and character fresh; the boss run right after
  it (door on the first E, Mythic set, dead after 41 s) worked. `raids.ahk --rejoin` runs just that.
- Used when two errors happen in a row (instead of waiting), and when Reconnect on the Disconnected message fails.

## 2026-12-14 - Raids: reconnect after a Disconnected message
- The macro stopped at 14:56 on Roblox's Disconnected message (the old behaviour: alert and stop). It now clicks
  "Reconnect" (found by OCR), waits for the game to load, and starts a cycle again from wherever it lands; gives up
  with an alert after 3 failed tries. Untested live (no real Disconnected shot with the button exists yet).

## 2026-12-14 (dev: raids, preparation)

- Raids will be an AHK v2 script (OCR + image search); farming stays in Python. Nothing of the raid loop is written yet: this is the groundwork for the capture pass.
- `ahk/capture.ahk` (+ `capture_shot.py`): F9 saves a screenshot of the Roblox game area named after the next step of the raid cycle into `research/raids/` (F10 again, F11 skip, F12 back, Ctrl+F12 quit). Reads the screen only.
- `ahk/OCR.ahk`: Descolada's wrapper for Windows' built-in OCR (no install; English present). Checked on a test picture: reads "Wave 7/10 Tickets: 4", 3-16 ms a read. `tests/ocr_probe.ahk image.png [scale]` shows what it reads from any image; `tests/ocr_find.ahk image.png "word|word"` shows where words are.
- `capture.ahk` also has F7 (a burst of 16 shots, 250 ms apart, to see the won panel's animation) and no longer leaves its own tooltip in the pictures (shot 12 had it in the corner). Steps added for the travel confirmation, the boss setup screen, the boss skip button, party size and the won-screen buttons.
- **The raid half is written** (`ahk/raids.ahk`, `raidlib.ahk`, `raiddetect.ahk`): F3 menu -> Dungeons -> Tower of Hell -> squad 1 -> FIND MATCH -> fight (hold the attack, W A S D in turn, z and x every 5 s) until RAID VICTORY -> Reveal All (waits until it stands still) -> Retry, for 4 raids. Buttons are found by their text with the OCR, in tight regions and as whole words, not by pictures. Nothing has been run in the game yet: it starts as a dry run that sends no input; `--check` reads the screen and says what it sees, `--move` moves the mouse onto its first target, `--live` is the real thing. F6 run/pause, F8 quit, everything is let go on pause/quit/error/focus loss. A full stash stops it with a beep (selling isn't wired in yet). Wins' drop text goes to `%LOCALAPPDATA%\ForgeMacro\raid_wins.log` for the later ore tracker.
- **The boss half is written too** (`ahk/boss.ahk`): M map -> click the Asura's Temple icon (nudged until the teleport question shows; it refuses to teleport unless the question names Asura's Temple) -> YES -> turn the camera 35 degrees right (right-drag, 6 px a degree like the Python macro) -> hold W until the E prompt shows over the character (image search with `templates/e_prompt_core.png`, a 14x18 patch cut from inside the E: AHK's ImageSearch needs every pixel within tolerance and the whole prompt never matches that way; the patch matches the 3 real prompts within 40 and nothing on 27 other screenshots; checked live at the door, found at 1506,776) -> E -> Boss Lobby -> difficulty arrow until MYTHIC -> FIGHT - MYTHIC (only ever clicks that exact text) -> fight (turn the camera 45 degrees right, walk forward 2 s, then W A S D in turn to spin, attack held, z/x, Skip clicked whenever a cutscene shows it) until the "Raid Ticket" loot shows. The lobby only opens every 10 min, so E is retried for up to 11 min. A cycle = boss, then 4 raids, then Go To Island. Flags: `--boss-only`, `--raids-only`, `--cycles N` (0 = until stopped).
- `tests/test_raid_detect.ahk`: 21 detectors x 27 screenshots (567 checks, all pass), including that each stays silent on the wrong screens. Known limit: "ENEMIES LEFT" is unreadable on boss waves 8-10 (the boss name covers it), so a raid is ended on RAID VICTORY alone. The OCR drops letters from small text ("Click wa oints to tele ort!"), so the detectors use big titles ("Minimap", "Lobby") as anchors.
- **First live boss run (2026-12-14, `--live --boss-only`, watched):** map, icon click, YES on the teleport question, camera turn, walk, E, lobby, difficulty to MYTHIC (3 arrow clicks), FIGHT, Skip in the cutscene, fight and the Raid Ticket loot all worked; the boss died after 73 s. The camera turn needed about 90 degrees (35, 60 and 75 missed the door); `--turn N` sets it per run; the default is 92 now ("almost perfect, maybe 2 more"). After that run the boss fight was changed (not run since): 1 s after the FIGHT click (the load) the weapon is equipped (key 2, which toggles: only pressed when it is known to be put away, i.e. on spawning into the arena and after each Skip, which is followed by a short walk forward: `BOSS_SKIP_FORWARD_MS`) and the camera is turned 45 degrees right, then forward 2 s, then W A S D to spin (no arrow-key camera turning).
- Second live boss run: the fight worked and the boss died, but the script didn't notice (after the kill you are teleported to spawn) and kept attacking until paused. It now ends on the ticket toast, the "Max Raid Tickets reached" toast, or the boss's name bar disappearing for 3 scans after it had been seen (`HitBossBar`, `HitTicketCap`; detector test now 23 detectors x 27 shots = 621 checks). The W A S D spin step went from 450 ms to 100 ms ("a lot faster"; also used in the raids).
- First live raid (`--live --raids-only --raids 1`): F3 -> Dungeons -> Tower of Hell -> squad 1 (3 arrow clicks, SOLO RUN confirmed) -> FIND MATCH -> the fight started after an 18 s load. The character died on wave 5 (RAID FAILED, 5/10 waves, 1 death, 5:38) and the script didn't notice: it now recognises the failed panel (`HitFailed`; a live frame of it is test shot 28), counts the raid as spent, skips Reveal All (the panel already shows every reward) and carries on with Retry / Go To Island. Fixed a bug found on the way (the squad label is scanned in its own region). "Go To Island" is found by the word "Island" (the OCR drops "Go To" on the failed panel). Detector test: 24 detectors x 28 shots = 672 checks.
- The first raid died because the weapon was never equipped (the user spotted it on the second raid and pressed 2 by hand). Every raid now starts with key 2 (a fresh spawn only: it toggles, so a raid picked up half way through is left alone), also after each Retry. Only the x skill is pressed for now (`SKILL_KEYS`).
- Second live raid (weapon equipped by hand, x skill only): won in 338 s with 0 deaths; Reveal All was clicked once the panel stood still, all 14 rewards revealed, Go To Island clicked, back on the island. The win text, drops included (Darkryte and Ceyite mythic, Vooite exotic...), is in `raid_wins.log`. Not yet run live: Retry for raid 2-4, the weapon key at a raid start, a full boss + 4 raids cycle.
- After the won raid: the weapon is equipped by pressing 1 then 2 (always ends with it out; 2 alone toggles). The x skill is on its 18 s cooldown (`SKILL_EVERY_MS`) and in the raids only pressed while a boss health bar is up (waves 8-10: the bar's "709,323 / 773,039" numbers are read by `HitBossHp`; the wave banner and the bar's percentage are unreliable to read). The spin keys have their own hold times (`KEY_MS`: A 115, D 85, W/S 100) as a first guess against the drift to the right. The fight loop reads only the top strip of the screen (faster). Detector test: 25 detectors x 28 shots = 700 checks.
- The wave banner ("WAVE: 9") does read on most frames (waves 2, 8, 9, 10 in the shots; only wave 8's own banner was overlapped by the boss name), so `WaveNumber` tracks it (it only goes up, by at most 2 per read) and the x skill is used from wave 8 (`SKILL_FROM_WAVE`) or whenever a boss bar is up. Detector test: 728 checks.
- Selling inside the raids: `forge_topdown.py --test-sell --stash-only` (new flag: sells through the inventory like the Eclipse Temple macro, never walks to a seller, exit code 0 = sold; one small change in the `--test-sell` branch) is run by `SellStash()` in raids.ahk. Tested alone live (`raids.ahk --sell --live`): sold in 17 s. Wired in reactively: when the game says the stash is full after FIND MATCH the F3 window is closed, the stash sold and FIND MATCH redone; after a Retry it sells and presses Retry again (the inventory over the win panel is not tried live yet). Gives up if the stash is still full after two sales. Also: the raid wait now logs what the screen shows (and saves `wait_last.png`) when a start takes over 6 s; `OnExit` lets go of the mouse and keys whenever the script ends; the stash-full detector has two synthetic test shots (the template pasted into a menu and a wave shot).
- Skills: the x press only fired in wave 10 (the cooldown label "(18s)" showed twice, 19 s apart) and not in waves 8 and 9, because pressing it right after releasing the attack cut the swing short. `UseSkill()` now: release the attack, wait 600 ms (the swing ends), press the key, stay off the attack for ~1 s (the skill animation), read the bottom-right cooldown label, and if no cooldown shows try again in 3 s instead of 18 (`SKILL_PRE_MS`, `SKILL_ANIM_MS`, `SKILL_RETRY_MS`). Every press is logged with whether it fired. The same routine is used in the boss fight. Alternative if this isn't enough: spam the key while attacking. Also new: `--capture-waves` (the script takes 2 screenshot bursts of 6 JPEGs in each of waves 8-10 by itself: `research/raids/burst_w8_early_*` ...), `--topdown` (right-drag fully down + zoom out with o at the start of each raid, like the Greedy Cey selling camera; not run yet).
- Raids, next round: the camera is tilted straight down and zoomed out once at the start of a raid cycle (first raid; `--no-topdown` leaves it); the win panel's rewards are scrolled and every page read (a long drop list is cut off at the bottom) into `raid_wins.log`; the "no raid tickets" case is recognised from the game's own text (a guessed pattern, kept silent on all screenshots by the test; the first real occurrence logs the true wording and saves `no_tickets.png`) and ends the raid chain cleanly with Go To Island; `--capture-waves` now captures wave 8 only, three bursts of 10 shots (+1.5 s, +8 s, +16 s). Boss finding, first look at the wave-8 shots: the "green line from the boss to the player" effect is visible in some frames only, and by the late frames the boss is on the player; nametags aren't legible zoomed out. Nothing steers yet. Detector test: 810 checks.
- Written, not run live yet: keeping the character in the middle (`arena_shift.py` + ARENA_* settings in raids.ahk; `--no-arena` turns it off). The camera follows the character, so the arena's glowing red patches shift on screen when the character drifts (the x skill moves it): `arena_shift.py REF [CUR]` measures that shift by phase correlation on a red-patch picture with the HUD blanked (0.6 s a call; on the wave 8 bursts it read 2-40 px where the character was almost still and gave a low response where effects filled the screen). At the start of a cycle's first raid the script holds D and W for 0.4 s each to see how far they move the arena (so a rotated view works too), takes a reference picture at every raid start, then in the fight measures every 2.5 s in the background and, if the drift is over 90 px and the reading is sure (response >= 0.45), holds D/A and W/S for the right time (at most 0.9 s per correction) to walk back. The win panel's wheel scroll only happens when the panel says more than 18 rewards (the first version zoomed the camera: the list fitted, and the mouse was in the gap above the cards). The wave counter accepts a bigger jump when the same number is read twice (it had stuck on wave 5 in raid 2 while the screen showed wave 10).
- Out of tickets, seen live (3 tickets, 4 raids): after the 3rd raid the panel shows a gold "No Ticket" button where Retry was (Max Tier and Go To Island unchanged). raids.ahk now waits for Retry OR No Ticket after Reveal All (also on the failed panel), logs OUT OF RAID TICKETS and ends the chain with Go To Island; a panel that is already revealed is picked up as it is. The spin keys are held 50 ms each (was 100) with the same A-long / D-short bias. Detector test: 868 checks (the live No Ticket frame is shot 30). The 4-raid run itself: raids 1-3 won in 239 / 253 / 276 s, the x skill fires from wave 8 on (with the retry), the camera tilt + zoom out worked; that run was started before the drift correction existed, so it did not have it.
- Boss fight, corrected by the user: on spawning into the boss room the camera turns 45 degrees LEFT (not right) and the first forward walk is 4 s (was 2 s).
- First live try of the drift correction: the calibration failed (D held 0.4 s read as a 144 px shift with a response of 0.05) so that raid ran without correction. The correlator itself is fine on artificial shifts (up to 200 px at response >= 0.86), so the cause is the scene: the pictures are now compared with a blank square over the character (its own glow and nearby enemies don't move with the arena; on the wave 8 bursts that raised the response from 0.79/0.85/0.62 to 0.87/0.92/0.70), the calibration step is 0.25 s (smaller shift), a calibration reading is accepted from a response of 0.25 (corrections still need 0.45), the attack is held while it walks, and on a failure both pictures are kept (`arena_ref.png`, `arena_cal_d.png` in %LOCALAPPDATA%\ForgeMacro). The raid's "middle" is where the character stands when the raid starts: in the reference frame it sits exactly at the centre of the arena's concentric rings.
- Bug found from "the correction at the start of wave 8 was really weird" (the arena correction hadn't run at all in that raid): `UseSkill()` takes ~1.9 s and only released the attack, so the spin key that happened to be held kept the character running in one direction the whole time. It now releases every key first; the fight loop presses them again afterwards.
- Boss fight: the first forward walk is 6 s and the one after each Skip 2 s ("increase the move forward distance").
- Drift correction, first live result (raid 3 of the last cycle): calibration worked (D: arena -38,-6 px per 0.25 s, W: -10,+33) and the correction fired six times on readings of response 0.45-0.64, always the same way (the character drifted LEFT by ~100 px): the A-long/D-short spin bias was wrong, so the spin keys are equal again (50 ms). A black frame at a wave change had broken the first calibration tries; `arena_shift.py` now reports a black picture as no reading and the calibration retries up to 4 times per key. The rewards scroll worked once for a 19-reward panel.
- Boss waves (written, not run live yet): `boss_bars.py` reads how full the boss health bars are from pixels (the OCR drops digits): exact on the shots (0.992 / 0.910 / 0.757 + 0.711, and -1 = no bar on all others). In waves 8-10 the character no longer spins: it holds one facing (the swing goes where the character faces), watches the bars every ~0.7 s, and when they stop falling for 3 s it turns 90 degrees (W, D, S, A in turn: a boss that moved behind is found again). The x dash is only pressed while the bars are falling. `--no-facing` spins as before. Nametags are not readable by the OCR at these zoom levels (not in the top-down frames, not at the closer camera either: only the top bar's name), so the boss's position is not known directly yet.
- Boss waves, first live try of "face the boss": the bar-feedback version turned every 3 s all through waves 9 and 10 and the waves took minutes, so facing is now opt-in (`--facing`) and spinning stays the default. The bars are now read in every mode (`BARS`): the log gets the boss bar and how fast it falls with an estimate of the damage per second (first reading at wave 10: 2.57 %/s, about 37k/s against the user's 40-50k target), and the x skill is pressed only while the bars are falling faster than `FACE_MIN_RATE` (0.25 %/s) and at least 40 % of the best rate seen (the boss also takes a little reflection damage on its own). A running raid is recognised at start-up from the wave banner or a boss bar too (the "ENEMIES LEFT" text is covered in boss waves).
- Unattended-run safety (for hours without the user): `RunForever()` wraps the cycles: an error waits 15 s and starts a cycle again from wherever the game is (Main works that out from the screen), 4 errors in 30 minutes stop it for good; `CheckDisconnect()` reads for Roblox's Disconnected message every 20 s and stops the run (a rejoin isn't automated); `Alert()` sends phone/Discord messages through the Python macro's own notify (new `forge_topdown.py --notify "title" "message" [priority]`; nothing if none is set up) at start, every 3 cycles, on recovered errors, on a stop, a disconnect, and when Roblox hasn't been in front for 2 minutes; the stash is sold through the inventory once per cycle on the island (`SELL_EACH_CYCLE`, `--no-sell`; the full-stash handling during the chain stays as the backup); `--max-hours N`; every raid logs a summary line with the time each boss wave took (the number to compare spin and facing with); `--capture-waves` takes its bursts only in the first raid of a cycle, at most 8 raids. Detector test: 928 checks (the Disconnected word is checked on a synthetic shot).
- The "hang" of the first unattended start (the user's "ahk crashed or smth"): the macro's own `Log()` failed with error 32 (raids.log was open in another program at that instant: my own polling) and the uncaught error dialog froze it. `Log()` now retries quietly and never throws (checked: 400 lines written under thousands of simultaneous reads). New `ahk/watchdog.ahk` starts raids.ahk with `--autostart` and restarts it if its log goes quiet for 5 minutes or its process vanishes without a `finished` line (not when it is paused or waiting for Roblox; at most 6 restarts an hour, then it alerts and gives up); start long runs with it. `--force-boss` starts the first cycle with the boss step whatever the screen shows.
- Guesses to check on the first watched run (the turn angle is settled; the rest were not tested separately): the camera turn's direction (`TURN_SIGN` in boss.ahk), the E prompt image search tolerance (`--check` shows whether it sees the prompt), and the z/x timing.
- Not built yet: selling inside the loop (a full stash stops it), death and out-of-tickets handling, Disconnected check.

## 2026-12-14 (dev: tidy up)

- Removed the two demo scripts of the dropped helper experiment, `ahk/test_helper.ahk` and `ahk/walk_test.ahk` (still in git history). The rest of the experiment stays: `vision_helper.py`, `ahk/vision_loop.ahk`, `ahk/helper.ahk`, `docs/protocol.md`, `tests/test_helper.py`.
- Not in git, sent to the Recycle Bin: the `old third-person` folder (data of the removed third-person macro), the stale `Forge Macro (share).zip` and the old `topdown_debug.png` / `topdown_frame.png` ("Test what it sees" makes new ones). The ore-research pictures and notes from 12-06/07 moved from the project root to `research/` (not tracked).
- CLAUDE.md has the status for the next session.

## 2026-12-13 night (dev: the AHK launcher gets launcher.pyw's other features)

- **Tools... window** in `ahk/main.ahk`: Test selling (also at Greedy Cey), Test what it sees, Teach the break sound, Set up phone messages, Export logs, Send logs, Open logs / problem screenshots folders, Update (and to the test version), Open config.json, and a desktop shortcut ("Forge Macro (AHK).lnk": the old one is left alone). One job runs at a time, as in launcher.pyw; the buttons are off while one runs. Update warns when the folder is a git checkout (it replaces every file that differs with GitHub's version of the branch, saving the old ones in `backups\`; config.json, notify.json, sell_spots.json, runs.csv and the learned sounds are kept).
- **Settings... window:** the same 12 settings as launcher.pyw's Settings tab. The AHK script never edits `config.json`: it asks `launcher.pyw --get-config PATH` / `--set-config PATH section.key=value ...`, which uses the existing writer (keeps the file's layout, checks it reads back as intended). `tests/test_launcher_cli.py` checks that on a scratch copy.
- **Not ported:** Discord setup (it needs `notify.json`, which holds the private ntfy topic / webhook): use launcher.pyw for that. Untested on purpose while the macro was running: Update, Send logs, Set up phone, Test selling, the desktop shortcut. Saving from the Settings window was only tested through the command line on a scratch copy (the window itself opened and read the settings, and said "Nothing to change").

## 2026-12-13 late (dev: farming stays in Python; AHK is the launcher)

- **`ahk/main.ahk` is now a launcher window** for the Python macro (ore hunt is the default mode; also mine everything, moon rocks only, record ores): Start, Run / Pause, Stop, Roblox to front, Open logs, and the macro's output. It runs `forge_topdown.py --launcher` and sends `toggle` / `quit` like launcher.pyw. It binds no keys (the Python macro keeps F6 / F8). Quit is polite: `quit`, up to 20 s, then ended; killing the launcher makes the macro quit too (closed stdin). `launcher.pyw` lists Ore hunt first as well.
- **Why:** the AHK + helper version of walking and mining reached about a third of the Python macro's speed (about 1 rock a minute against 3.5), so that loop stays in Python. The experiment is kept in `ahk/vision_loop.ahk` + `vision_helper.py`; `ahk/proc.ahk` is the shared hidden-process-with-pipes class.

## 2026-12-13 (dev: first step of the AutoHotkey move)

- **New `vision_helper.py`: the Python side of the hybrid.** AutoHotkey starts it once and asks `nearest_rock` over stdin/stdout (one JSON line each way, described in `docs/protocol.md`). It reuses `find_rocks` and `not_by_pillar` from `forge_topdown.py` and never presses a key or clicks. The macro itself is unchanged.
- **More helper commands:** `rocks`, `player`, and `step` (which of W/A/S/D to hold to walk to the nearest rock, checked by the macro's own boss-arena / brick-floor safety). `nearest_rock` also reports how far those two floors are.
- **Mining from AutoHotkey: `ahk/main.ahk`** (F6 start/pause, F8 quit): walk to the next rock, swing until it's gone, repeat. The helper does the looking with the macro's own tracker, `scan()`, leash/arena rules and mining watch (new commands `reset`, `walk`, `mine_start`, `mine_check`, `stop`); AHK holds the keys and the mouse button and lets go of them on any error. Not ported yet: selling (it stops when the stash is full), ore hunt, break sound, sprint, watchdog/respawn.
- **Walking fixes and a decision log (AHK macro).** `walk` now keeps its direction until the rock is clearly in another one (no flicker near a diagonal, as in the Python macro) and says how long to hold the keys when the rock will be touched before the next look (`hold_ms`), so it no longer runs past it. `vision_helper.log` now has a `[walk]` line per look (gap, keys, hold, how far the picture slid, look time) and a `[mine]` line per look; it is kept to the last two files.
- **AHK walk, from the first real log:** it stalled about 100px short of rocks for the whole 25 s timeout (8 times in 4 minutes): the look took longer than the predicted time to the rock, so it let go of every key. It now always keeps a short burst going and measures the picture's age from when it was taken. The stash-full check runs once a second instead of every look (0.17 s of a 0.4 s look). Mining itself worked: 3 rocks in 14 s each.
- **AHK walk, redone as the macro's own approach loop (from the second real log: inching toward rocks and going to random ones).** The 30 ms taps (every look is 0.4 s) made it inch; dropping the rock after one unseen look made it pick another across the field. `walk` now runs the same logic as `approach()`: keys held continuously, the tracker lets go at the rock, a few unseen looks are put up with, sprint, going round rocks, bump / blocked / stuck handling. The helper no longer decides key presses in AHK terms: the macro's own `key_down`/`mouse_down` calls become `key`/`mouse` events that `ahk/main.ahk` carries out (the helper still presses nothing).
- **A/B switch for the AHK walk:** a run with the walking logic in the helper failed at once (tracker saw almost no movement, orbited a rock), though the Python macro's own movement is fine. `ahk/main.ahk` now has `DIRECT_KEYS := true`: the helper presses W/A/S/D and the mouse itself with pydirectinput, exactly like `forge_topdown.py` (`vision_helper.py --direct-keys`); `false` sends the presses to AHK as events and logs each event's delay in `%LOCALAPPDATA%\ForgeMacro\ahk_events.log`. Same walking logic either way, so the two runs tell the AHK key path from the logic.
- **`ahk/helper.ahk`:** a client class that starts the helper hidden and reads without blocking, so a stuck helper times out instead of freezing the script.
- **`ahk/walk_test.ahk`:** F10 walks to the nearest rock with W/A/S/D and stops there (no mining, no clicking); F8 stops at once.
- **`ahk/test_helper.ahk`:** F9 shows the nearest rock in a ToolTip on top of it. `tests/test_helper.py` checks the protocol without the game.

## 2026-12-09 (main: pictures when a rock is lost)

- **Pictures when the macro loses the rock it's walking to.** The first 4 times in a run, the screenshots from just before are kept in `problems` (sent with Send logs), to find out why it happens much more on some PCs.
- The 20 s self-profile is skipped if you pause in the middle of it.

## 2026-12-09 night (main: faster looks on most screens)

- **Much faster on screens other than 2880x1800.** The self-profile found it: the check for the 'stash full' notice searched the whole screen at 38 sizes on every look whenever the notice wasn't there - about 1 s of a 2.2 s look on a 1920x1080 tester's PC. Now that wide search runs at most every 15 s, and once the notice has been found its size is remembered. (The notice is normally found at the menus' size anyway, so selling isn't delayed.)

## 2026-12-09 evening (main, new: please send logs after 3+ minutes)

- **The log finds out what makes a look slow on your PC.** On slow PCs one look takes 2.3 s, but everything the `[speed]` line timed came to about 0.35 s (on the maker's PC the whole look is 0.3 s). Now, 2 minutes into a run (then every 30 minutes), the macro profiles itself for 20 s and writes two `[speed] profile` lines with the functions that took the time. The `[speed]` line also times the stash-full check, the disconnect check, the pop-up watch, the ore close-ups, the ore hunt's checks and the waiting between looks. Please send logs after a run of 3+ minutes.

## 2026-12-09 later (main, new: please send logs)

- **The boss-arena and brick-floor safety now checks about 5 times a second**, not once per look (2+ s on slow PCs, when a sprinting character covers ~700px). Between looks it lets go of any key heading toward the arena, the brick floor or out of the walk area; backing off still happens at the next look.
- **The walk also lets go once a rock is behind us**, not only at touching range: if the PC stalls for a moment, it no longer runs on past the rock.
- **Keys are let go if the walk stops deciding** for 8 s (it hung): no more running on with W held.
- **Pressing T (the inventory) pauses the macro**, like F6. Before, it kept walking and swinging into the open window (the swings are clicks), and the window hid the ground it tracks your steps on. Close the inventory and press F6 to carry on. The macro's own T (opening the stash to sell) doesn't pause it.

## 2026-12-09 (main, new: please send logs - walking on slow PCs)

- **Walking to rocks should work much better on slow PCs** (checked with a pretend character, not yet in the game). On some testers' PCs one look at the screen takes 2-2.4 s. The walk used to decide from a picture that was a whole look old: it called almost every walk 'blocked' (the picture it judged by was taken just as the keys went down) and ran 400-500px past rocks. Now it works out where the rock is *now* from the tracker, and the tracker lets go of the keys the moment we reach the rock, even in the middle of a look. Near a rock it holds the keys instead of tapping them. (Mining itself - turning to face the rock, pressing into it - still goes one look at a time.) To go back to the old walk: in config.json, add `"tracker": false,` on a new line right after `"topdown": {`.
- **'blocked' lines are true now.** 'we moved ...px' comes from the tracker (it always said 0px on slow PCs), and says when the tracker couldn't see.
- **The `[speed]` line says where a look's time goes** (finding rocks, the map, the stall, safety checks, screenshots...), how much of it the PC was actually busy, and how far off the tracker's guess of where a rock would be was. The first one comes after a minute, so short runs have one too.

## 2026-12-08 evening (main, new: please send logs if walking or tracking acts up)

- **Where you are is now tracked about 15 times a second, however slow your PC is.** A helper keeps taking pictures in the background and adds up how far the ground has slid. Before, the macro measured its steps only between its own looks, and on some testers' PCs one look takes 0.5-2 s: steps got lost, the position drifted, and walks were called 'blocked, moved 0px' while the character was moving. Close-ups and 'inside a rock' moments no longer throw away the step count either.

- **Fixed a small steady drift to the right.** The step measurer (OpenCV's phaseCorrelate) adds half a pixel to the right for some picture sizes, even when nothing moved: about 2 px per step on the way to every rock. It is now measured and taken off.

- **The macro asks Windows not to slow it down** (no power throttling, slightly higher priority), so it doesn't crawl when the game window isn't the only thing running.

- **The log says how long one look takes** (about every 10 minutes: `[speed] one look takes ...`), so slow PCs show in sent logs.

- *For testing:* `"slow_frame_s": 2` in config.json makes each look 2 s slower, to try the macro the way a slow PC runs it.

## 2026-12-07 and 2026-12-08 (main)

- **The orange waypoint marker ('64m') is no longer taken for a moon rock.** In the screen's corners and by the hotbar it sits too far in for the edge strip that ignored it, so the macro walked at it - and it never gets nearer: 'blocked, moved 0px', walking off toward nowhere. Its glow is a redder orange than a moon rock's ring (hue 13-16 against 18+ on 610 real ones); such patches are now ignored. On 343 saved frames only non-rocks were dropped (markers, the character's orange armour).

- **A boulder in shade no longer counts as 'inside a rock' either.** Its top is as dark as the character's head seen from right above, so the darkness test alone couldn't tell them apart; now the dark part must also be smooth like the head (a boulder is rough stone). Tested on the 9 real inside-rock pictures and 18 boulder ones from a tester; all of today's tester pictures now only flag real close-ups.

- **Standing on a big dark-grey boulder no longer counts as 'inside a rock'.** The boulder's top is almost as dark as the character's head seen from right above, so the macro saw no rocks, measured no steps, swung to 'dig out' and called every walk blocked after 0 px (a tester, 2026-12-08). The darkness test is now strict enough to tell the two apart (tested on the 9 real inside-rock pictures and 6 of the tester's boulder ones).

- **Grey rocks are reached again.** On the way to a grey rock, a half-mined yellow rock next to it was taken for the target, judged 'already half-mined' and the walk given up: 102 of a tester's 550 grey-rock walks (2026-12-08). A walk to a grey rock now only follows grey rocks (a fresh yellow one coming into view still wins).

- **Walk log: a 'blocked' line also says which keys actually went to the game** after the safety checks (`sent d`, or `sent none` if a safety check held them back).

- **Losing track of where you are is fixed sooner.** When the macro's idea of where your character is drifts more than 450 px, it only believed the stall again once 4 sightings in 20 s agreed; a tester drifted 1,700 px and was never fixed, so the macro walked toward a 'home' past the stall. Now 3 agreeing sightings within a minute re-sync it.

- **The boss-arena keep-away now allows for your screen size.** Its distances were in pixels of a 2880-wide screen, so on a bigger screen (4K) the character got about 25% closer to the boss than intended. The same goes for the brick-floor turn-back.

- **Send logs.bat: a note with quote marks in it no longer gets cut in half.**

- **Send logs sends far less: about 1-2 MB instead of 7-8.** It takes the 2 newest logs (not 5), 3 problems (not 8), smaller pictures, and from the rock-map records of your last 2 runs only the position fixes: where the macro thought your character was and every correction of it. A tester's macro lost track of where he was by about 1,700 px (2026-12-08) and then walked off toward a 'home' past the stall; these records show how that happens.

- **Walk log: when a walk gets 'blocked', the log now says how far the character actually moved** in those seconds and which keys were held, e.g. `blocked (gap 224px; we moved 0px in the last 2.1s, keys s)`. A tester's character stood still on almost every walk (2026-12-08); this tells a key that isn't reaching the game from a character that walks the wrong way. If yours mostly walks around without mining, press *Send logs* after a few minutes.

- **Send logs straight to the macro maker.** A new *Send logs* button in the launcher (and `Send logs.bat`) makes the usual log zip and posts it to the macro maker's Discord channel, with your name and what went wrong. Nothing is sent unless you press it. If the zip is over Discord's 10 MB it's made smaller first; if sending fails, the zip is still on your Desktop to send by hand.

- **Ore hunt: Fireatackkite is no longer taken for Aidaite.** The close-up called all 6 Fireatackkite rocks of 2026-12-08 Aidaite, so with Fireatackkite turned off they were still finished. Fireatackkite's hat has far more of the redder violet beside the purple and almost no blue-violet; the close-up now needs both to call it Fireatackkite, so no Aidaite seen so far (13) is ever skipped. Setting: `hunt_fire_ratio` (0 turns it off).

- **Ore hunt: Ewalkerite is spotted without zooming in, and plain white ores aren't zoomed on any more.** With *Detailed Textures* on, Ewalkerite is the only white ore with a touch of pink beside it: on 2026-12-08 the three real ones had 3-6 px of pink and the other 503 white blobs none. A yellow rock showing that is now simply finished. The close-up of every white blob (about 10 s each, 503 in one night) is gone; the close-up that tells Aidaite from Merfarukite stays.

- **Ore hunt: Ewalkerite was being left.** Three white ghosts with pink horns were left half-mined on the morning of 2026-12-08. Two reasons: when the zoom couldn't be measured (more than half the close-ups), the camera stopped zooming early and the ore came out too small to check, so it now zooms the usual 10 steps anyway; and with *Ewalkerite by its white alone* turned on, the horn check didn't run at all, so an Ewalkerite with less white than the cutoff was left. Now both checks run.

- **A reset no longer leaves the camera turned the wrong way.** After a reset the macro turns the camera until the spawn's brick tiles are level, then runs left to the rock field. It assumed every camera turns 6 px of mouse a degree. On a more sensitive camera a drag went too far, the macro took that for 'the wrong way' and turned further, so the run left went off in the wrong direction and the character got stuck on the tiles (a tester, 2026-12-08). It now learns from each drag how far and which way the camera turns, starts with a small drag, and if it still can't line up it puts the camera back as it was.

- **No more corner emergency stop.** Moving the mouse into the top-left corner used to stop the macro. It went off by accident (a tester's run, 2026-12-08), and then crashed on the way out with keys possibly still held down in Roblox. It's gone: F8 quits.

- **Another false "the camera zoom changed" warning fixed.** After every ore close-up the macro forgot the character's measured size, even though the zoom was back where it was. Its first new reading was taken standing in the rock being mined, read about 3x too big, and started the new list. The warning (and phone message) went off at 04:49 on 2026-12-08 with the camera at its normal zoom. The size is now only measured again when the zoom really changes.

- **Time spent zoomed in on an ore no longer counts as mining time.** A 10 s close-up made a normal rock look like a slow one. It set off "long_mine" problem screenshots, and made the macro back off and walk into a rock it was finishing, thinking it was swinging at the air (02:01 on 2026-12-08).

- **No more false "the camera zoom changed" warnings.** The zoom check compares the character's size against a reference taken at the start of the run. That reference came from a single reading, and one taken while standing in a rock read 54 px instead of about 20. After that, every check warned (and messaged the phone) that the zoom had changed, though it hadn't. The reference is now the middle of 3 readings, 5 minutes apart.

- **Ore hunt: a whole yellow rock is no longer taken for a half-mined one.** Walking in over a rock's golden ring can make it look broken. The macro then thought the rock was already half-mined and left it at about 60% health, before its ores showed (03:17 on 2026-12-08, its shell round in every picture). The check that catches this for a rock that 'breaks' while being mined now covers this case too. When the ring looks round and whole twice more, the macro mines on.

- **Ore hunt looks closer at more yellow rocks, so Aidaite and Ewalkerite aren't missed.** Every white blob on a half-mined yellow rock now gets a zoomed close-up, not only very bright ones; the close-ups are saved in `ghost_zoom`. That was about 1 in 5 yellow rocks on 2026-12-08, against 1 in 7 before. A little violet is enough for a close-up too: 10 px of anything from blue-violet to purple (before: 40 px of violet to purple), about 1 in 20 rocks. The close-up calls a rock Aidaite from 80 px (was 150). When it's unsure between Aidaite and Merfarukite, it now leans further toward Aidaite: Aidaite counts from a quarter of Merfarukite's colour (was 0.4). So a few more Merfarukite rocks get finished. Each zoom costs about 10 s. Turn the white zooms off with `"hunt_zoom_any_white": false`, and set the violet bar with `"hunt_violet_zoom_px"`.

- **Rocks away from the map's spots are mined again.** The macro ignored a rock when it lay more than 100 px from every spot on its rock map. Every case that was checked (5, two of them yellow rocks) was a real rock: the spots sit 50–100 px off from the real rocks near the screen's edges. The map still corrects your position and remembers half-mined rocks, but it no longer makes the macro skip rocks. Set `"map_ignore_off_spot": true` in `config.json` for the old behaviour.
- **New graphics advice in the README:** Roblox's graphics at the maximum, and in the game's own settings everything off except *Detailed Textures*. That makes the fossil ores tan instead of white, so Ewalkerite can be found by its white (see the ore hunt's `hunt_ewalk_white_only`).

- **Ore hunt: a yellow rock that goes out of sight still gets its ore check.** When a yellow rock's shell broke open before the macro saw it break, the broken shell stopped looking like a rock. The macro called it "gone" after 6 seconds and walked off without looking at its ores, so an Aidaite or Ewalkerite there would have been missed. Now, once a yellow rock has been out of sight for 1 s, the macro treats that as half health and looks at its ores. It doesn't call the rock gone until it has decided, or until the pop-up shows the rock's drops.

- **Swinging past a rock: it walks into it again.** The macro stood next to a whole rock without facing it and swung at the air for 45 s before giving up. Now, when a rock is still whole well past this run's usual mining time (1.3×, at least 15 s), it steps back and walks into the rock again, which is how it faces a rock normally. It does that every 10 s until the rock breaks or it gives up at 45 s. Not yet seen in the game.

- **Ewalkerite by its white alone (optional).** With Roblox's *Detailed Textures* setting on (in the game's settings), the fossils show tan and brown instead of white. A large white blob in the close-up is then the Ewalkerite ghost, even when its horns can't be seen. Turn this on with `"hunt_ewalk_white_only": true` in `config.json` under `"topdown"`, and only with Detailed Textures on. With it off, white fossils would make the macro finish most yellow rocks. It found all 3 known Ewalkerite close-ups. Not yet tried on a real one in the game.

- **The rock-spot map finds all the spots now.** It kept a spot only if a rock stood there 40% of the time it was in view. Spots the macro mines a lot are often empty, so it dropped about half of the real ones: 7 of 14 on one PC and 4 on a tester's. A spot with 3,699 sightings, 80% of them yellow rocks, was dropped. Now 5% is enough (the stall and pillar bases stay out), and two spots under 110 px apart count as one rock. The same data now gives 14 spots in two rows. A missing spot made the position fix snap rocks onto the wrong spot, which helped the macro get lost.
- **A starter map comes with the macro** (`rock_spots_starter.json`, 14 spots). A PC whose own map has fewer spots uses it until its own catches up, and the log says so at the start. The field is the same for everyone and the map is measured from the stall, so it fits any screen.
- **Home is the middle of the rock spots.** With a map, home is now the middle of the mapped spots. Before, it was the middle of a fixed box, which sat about 250 px left of and below the rocks and was measured on one screen size.
- **Fewer false "long mine" problems.** A rock counted as long after 20 s, but with a weaker pickaxe every grey rock takes 17–20 s (one tester got 6 of these in 15 minutes, pushing real problems out of the 25 kept). Now a rock counts as long only past 1.8× how long this run's rocks usually take, and never under 20 s.

- **The debug screenshots show home.** Each picture in `td_frames` now has a magenta cross where the macro thinks home is, with how far away it is. When home is off screen, the cross sits at the screen's edge in its direction, marked "off screen". Once the stall has been seen, home is the middle of the rock field, about 980 px left of and 400 px below the stall's door. A cross somewhere odd shows that the macro has lost track of where it is.

- **No more minutes of walking into the same wall.** A tester's macro lost track of where it was (it thought home was 2075 px away, through a wall). With no rocks in view it kept walking home and pushed into that wall 81 times, about 10 minutes. Stepping around doesn't help when the way home really goes through the wall. Now, after 6 pushes in a row, it resets the character and runs from the spawn to the rock field, the same as the last-resort reset. To change the number, set `"wall_reset_tries"` in `config.json`. Not yet tried in the game.

- **A rock kept for its Aidaite is really finished now.** Twice in one hour the macro decided to finish a rock and walked off a second later, leaving the rock standing with its ore. Two causes: what it saw and heard during the close-up zoom counted as the rock breaking, and a half-mined rock's broken-open shell often doesn't look like a rock to it. Now the zoom doesn't count, and a rock it's finishing keeps being hit until the pop-up shows its drops (or 15 s without seeing it: kept rocks take 4-14 s to break).

- **For testing: `python forge_topdown.py --label-ores`.** An ore hunt that zooms in on every yellow rock at half health and then finishes it, and keeps each rock's pictures with the pop-up that names its ores. That builds a set of close-ups whose ores are known, to measure and improve the colour check. It spends more time per rock than the normal hunt.

- **No more "No module named 'cv2'".** With two Pythons installed, the packages could go into one while the macro ran with the other. The macro now checks its own Python when it starts and installs any missing package into it (once, about a minute). If that install fails, the launcher's window prints the command to run.

- **Ewalkerite at the edge of the close-up is no longer missed.** One sat at the edge of the zoomed picture, and its red glasses cut the white ghost into pieces too small for the check, so the macro left it half-mined. The check now accepts smaller white pieces. On 400 saved close-ups that catches this Ewalkerite and nothing else.

- **Stuck in a rock next to the boss arena: it swings at it now.** A tester got stuck in a rock whose colours looked like the arena. The safety kept backing off, which went nowhere, and it overruled the step round the rock, so the macro pushed into the same spot until stopped. Now, when backing off from the arena gets it nowhere for 4 s, it swings at whatever blocks it for 4 s, then carries on. Not yet tried in the game.

- **The last-resort reset no longer stops short of the rock field.** On the run from the spawn, the orange bricks and sand edges looked like rocks, so it stopped after about 10 s and got stuck at a pillar. It now stops only where grey rocks are in view too, which only the rock field has. Tried in the game: it stopped in the rock field after 13 s.
- **After a reset the camera lines up with the brick tiles first.** If the camera was turned before the reset, running left would go off at an angle. It now measures the tiles' level edges at the spawn and turns the camera until they're level (within 3 degrees), then runs. Not yet tried in the game.
- **Discord messages.** The launcher's Tools tab has *Set up Discord messages*: paste a channel's webhook link and every phone message also goes there. It works without the ntfy app too, for example on a PC where the phone messages fail with "certificate has expired".
- **Ore hunt close-ups show the whole rock again.** They zoomed in so far (past 4x) that the ores were out of the picture, so Ewalkerite couldn't be seen and the close-up never named an ore. It now zooms 6 steps, then 1 at a time to about 2.3x.
- **Fewer Aidaites left behind.** Half of Aidaite's fox is the same blue-violet as Merfarukite, and a fox could be read as Merfarukite. When it's unclear which of the two it is, the rock is now finished. Clear Merfarukites are still left.

- **Stops at Roblox's "Disconnected" message.** When Roblox disconnects you (for example "Same account launched experience from different device"), the blurred, dark screen looked like being stuck inside a rock. The macro then swung at the Leave / Reconnect buttons, and after 10 minutes its watchdog pressed Enter on them. It now recognises the message, lets go of every key, sends an urgent phone message and quits. It never clicks Leave or Reconnect. Checked on 280 screenshots: all 5 with the message, none of the others.
- **One odd error no longer ends the night.** An unexpected error used to stop the macro (a missing counter did at 00:00 one night). It now logs it, saves a problem screenshot, sends a phone message and carries on. Three errors within 5 minutes still stop it, as something is then really broken.
- **"Stopped" phone messages arrive.** The emergency-stop and "quit with F8" messages were sent a split second before the program ended, which could cut them off. It now waits for them, at most 5 s.
- **Rock finding is quicker.** Three colour checks on every frame now use one OpenCV call each, with exactly the same result (checked on 613 screenshots).
- **Kept rocks are kept.** The ore pictures (`ore_shots`) keep the last 80 rocks, but now also the last 40 rocks that were finished, and their folder names say which ore the close-up saw (e.g. `_KEPT_aidaite`). They're the samples the checks in `tests/test_detect.py` use (run `python tests/test_detect.py`).
- **Tidied up.** The old third-person macro (its own walking, mining and selling) is gone from `forge_macro.py`, with its settings (`rocks`, `camera`, `sell_sequence` and the unused `mining` ones). Only the shared helpers are left.

- **Ore hunt: more yellow rocks, closer together.** Clearing a grey rock's spot lets a new rock spawn there, sometimes a yellow one, and with only 1–3 yellow rocks around there's too little to cycle between. Picking the next rock, a grey rock now counts 4 s cheaper than its mining time (the value of its spot), and the walk from it back to the nearest yellow rock counts against it. So the hunt clears grey rocks more often, mostly the ones near the yellow rocks, and new yellow ones spawn close to the others instead of across the field. A yellow rock that has reset still wins when it's at most about 550 px further than the grey one (it used to win up to ~1800 px further). The log shows a "score" for each choice instead of "about Ns all in". Both numbers can be changed in `config.json`: `hunt_grey_bonus_s` (4) and `hunt_cluster_w` (1).

- **Fixed: stuck inside a rock that spawned on the character.** Rocks spawn on fixed spots, and once one spawned right where the character stood. The camera then sits right on top of the character: everything looks 4–5 times bigger, the macro chased bits of its own rock, and the safety saw the "boss arena" and the "brick floor" in the rock's colours. Now it notices (the character's black head fills the middle of the screen: 77–95% of a circle around it is dark, never more than 30% on 528 normal screenshots) and mines its way out, turning now and then, until the view is back to normal (at most 30 s). A screenshot goes to `problems` as `inside_rock`. The safety checks ignore those frames.
- **Walking round rocks in the way.** On the way to a rock, another one (often a half-mined rock it isn't going to) could stand on the straight line. The macro walked into its side, waited 2 s to see it was blocked, and stepped aside: 43 of 441 walks took 2+ s longer, 161 s in all. Now it aims beside a rock in the way and goes round it, keeping to the same side while passing it ("a rock in the way - going round it" in the log). Not in the last 100 px, where bumping into the target is how it arrives.
- **A slightly faster loop.** The debug picture saved every second (`td_frames`) is now a JPG instead of a full-size PNG: 12 ms instead of ~150 ms, which was about a sixth of the mining loop's time.
- **Ore hunt: choose which ores to finish rocks for.** The launcher's Settings now has a tick box each for Aidaite, Fireatackkite, Ewalkerite, and "any other violet/pink ore". Untick the ones you don't want, for example only Aidaite and Ewalkerite. With every box ticked it works as before. With some unticked, a rock showing violet gets a zoomed-in close-up first, and the shade of purple says which ore it is. From the pop-ups and stash icons: Merfarukite's blue-violet sits around hue 122, Aidaite's purple around 129, Fireatackkite's hat around 136–142, and Invertite (Mythic, also a purple hat, which the hunt used to keep) at 143–165. If the close-up can't tell, the same check on the normal view decides. The log says which ore the close-up saw. No Aidaite has been seen up close yet, so this needs checking in the game.
- **Ore hunt: zooms in on more white ores, to catch Ewalkerite.** Neither Ewalkerite seen so far was finished: at 12:24 there was no horn check yet, and at 15:47 it fell just under the cutoff (now fixed). It now also zooms in on a slightly dimmer white ore (brightness 218, was 228) and on one with a few pink pixels beside it. A zoom only looks, so no extra ores get mined, but each one takes about 9 s. Every rock left half-mined now logs its brightest white ore, to see what the zooms cost.
- **Fixed: swinging with the stash open.** An open game window (the stash) is mostly dark in the middle, so the macro took it for being stuck inside a rock and swung for about 7 s with the window open (15:52). It now checks for the window's close X first. With a window open it never thinks it's inside a rock, and digging out stops at once.
- **Ore hunt: a half-hidden Ewalkerite was left (15:47).** The close-up showed the white ghost with its pink horn and red glasses, side-on and mostly behind the shell. It scored just under the pink cutoff (150 px), so the macro walked away. The cutoff is now 60 px. On the 57 other close-ups no pink touched white at all.
- **Ore hunt: when the wanted colour shows.** A kept rock's log line now says how soon after half health its violet/pink first showed, to see whether the 1.5 s look at each half-mined rock could be shorter.

- **Fixed: false "boss arena" alarms under a pillar's overhang.** Walking under an overhang makes the camera jump in close for a moment. The macro already ignores the screen then for rocks and walking, but the arena check still read it, and the blown-up glints passed for the arena ("boss arena only 73px away - backing off" in the middle of the field). While the camera is jumped in, the arena and brick-floor checks now keep what they saw just before. Checked on 309 saved screenshots: the same frames count as a jump as before.

## 2026-12-06, third update (main)

- **Fixed: mining the big pillar's base.** The base of the big pillar by the stall looks like a grey rock from above, and the macro swung at it for 20–45 s at a time (6 times in one afternoon). A grey "rock" standing against something big and dark brown (the pillar, or the edge of a big boulder) is now ignored. Real grey rocks have plain ground around them. On 181 saved screenshots it dropped 27 pillar bases and 6 boulder edges and no real rock. Yellow rocks are never dropped this way.
- **Ore hunt: back to a rock as soon as it resets.** A yellow rock left half-mined resets 33 s after you leave it (it used to be skipped for 45 s). The macro may set off for it from 30 s on, timed to arrive about when it resets, and waits the last moment there if it's early. Its shell still looks broken before then, so the "already half-mined" look doesn't stop it.
- **Ore hunt: the next rock is the one that takes the least time.** The macro adds up walking there (about 0.9 s + 3.2 s per 1000 px), any wait for a reset, and mining it: a grey rock all the way (12.8 s) or a yellow one to half health (7.0 s), measured from your logs. With those times a yellow rock in view almost always wins, unless it's about 1800 px further than the grey one.
- **Fixed: walking off across the field to a far yellow rock.** On its way to a nearby yellow rock, the macro could mistake a grey rock beside it for its target. It then saw "a yellow rock came into view" and switched to some other yellow rock, often on the far side of the field (one went from 212 px away to 872 px away). Heading for a yellow rock, it now only follows yellow rocks.
- **Fixed: the last-resort reset stopped right after respawning.** After resetting the character it runs left from the spawn to the rock field, but the orange brick floor at the spawn looked like the boss arena, so it stopped after 1.5 s. It now ignores that for the first 9 s; the real arena is past the rock field. Tried in the game: rocks in view after 11 s.
- **Timing notes in the log** (nothing changes yet): after each rock, a `[timing]` line says when a new line came up in the pick-up pop-up (bottom-left) compared with when the rock disappeared. If the pop-up comes first, it can tell the macro a rock broke sooner, without the break sound set up.
- **Fixed: a false "boss arena" alarm while walking up to Greedy Cey** (from a tester's log, 1920×1080 screen). After zooming the camera in below the stall, the safety reported the boss arena 552 px away and walked the character off. It then lost sight of Cey and took that to mean it was right under him, so it zoomed in on empty ground until it gave up. The arena test looks for big teal patches, and zoomed in everything looks bigger, so a rock's light-blue glints could pass. The size limits for the arena floor and the orange brick floor now grow with the zoom. If the safety moved the character just before Cey went out of view, the walk-up no longer counts that as being under Cey. At normal zoom nothing changes. Not tried in the game yet: the tester's export didn't keep the screenshot of the moment.

## 2026-12-06, second update (main)

- **Launcher window** (`launcher.pyw`, or `Forge Macro launcher.bat`): no more .bat files or typed commands. Pick a mode (Mine everything, Ore hunt, Moon rocks only, Mine + record ores), press Start, and Run / Pause brings Roblox to the front for you. What the macro prints shows in the window. F6 and F8 still work. The Tools tab has the tests, Export logs (the zip for whoever is helping you, shown in Explorer when it's made), Update, and a desktop shortcut. The Settings tab changes the main settings in `config.json` without touching anything else in it. Closing the window stops the macro.
- **Less walking past rocks.** It walks in 8 directions and keeps the one it's going in until the rock is 30° off, so the keys don't flicker. Close to a rock, that let it slide past the rock's side and then turn back (about 1 in 60 rocks). In the last 100 px it now always takes the direction closest to the rock.
- **Test selling at Greedy Cey** (`--test-sell --walk`, or in the launcher's Tools): one selling trip walking to Cey, even with the gamepass. Use it to check selling at Cey on your screen.
- **Fixed: gamepass selling on other screen sizes.** On a 1920×991 window the inventory opened, but the macro never found the SELL button, and then fell back to walking to Greedy Cey. The game doesn't shrink every button by the same amount compared with the pictures the macro looks for: there the Stash tab was 0.75× its picture, SELL 0.81× and the X 0.63×. The macro took the menus' size from the Stash tab and then only tried sizes close to it, and SELL was just outside them. Now, on a screen that isn't 2880×1800, a button it can't find at that size is searched for once more over a wide range of sizes. That search needs a surer match, so no button is "found" on a screen with no menu open. On a 2880×1800 screen nothing changes.
- **`Test selling.bat` now writes a log** (it used to save problem screenshots with no log to go with them).
- **Better: selling at Greedy Cey on smaller screens** (still being worked on: a tester on a 1920×1080 screen still has trouble there; *Test selling at Greedy Cey* and *Export logs* help find out why). On a 1920×976 window the macro walked to the stall, zoomed in further and further, and never sold. It then wandered off. The "Greedy Cey" name floats over the stall, so on a screen half as tall it looks half as big, and the macro only looked for it at the size it has on a 2880×1800 screen. It counted the name as readable only after zooming in too far, then lost it at the top of the screen. It took that to mean it was right under Cey, while it was still standing by the potion stand. It also looked for the E box at a size worked out from the name, but the E box keeps its own size whatever the zoom. Now the name is looked for at sizes that fit the screen's height, it's only trusted once it's big enough to read clearly, and the E box is also looked for at its own sizes. On a 2880×1800 screen nothing changes.
- **The pop-up reader knows Ewalkerite.** Its name is pink, which used to be read as Divine purple. Now a pink row is reported as Ewalkerite, with an "Ewalkerite!" phone message, even for a rock the hunt didn't keep for violet. A red row now says "Invertite or Merfarukite", since both are red.
- **Ore hunt: finds Ewalkerite.** Ewalkerite (a white ghost with violet-pink horns and red glasses) never got kept: from the normal camera height its horns are only a few pixels, too few for the violet rule. Now, when a half-mined rock shows a bright-white ore, or red right next to a white one, the hunt zooms the camera in 12 steps. It saves a sharp picture in `%LOCALAPPDATA%\ForgeMacro\ghost_zoom` and zooms back out by the same 12 steps. If the picture shows violet-pink horns touching a white body, it finishes the rock ("Ewalkerite: finishing it" in the log). That works even when a disk lies over most of the ghost. The first Ewalkerite caught this way had 498 horn pixels, and the macro needs 150. The white disks and round white ores it also zooms in on had none. Merfarukite (blue-violet with red, not wanted) doesn't pass: the horns have no blue-violet in them. Rocks it zoomed in on are tagged `_GHOST` in `ore_shots`. Turn the zooming off with `"hunt_ghost": false`.
- **Rock-spot map.** Rocks only spawn on fixed spots. Each time the stall is in view, the macro now notes where the rocks are, measured from the stall (in `%LOCALAPPDATA%\ForgeMacro\rock_map`). At every start it builds a map of the spots from those notes; on a new PC that takes a few runs. With the map it:
  - corrects where it thinks it is from the rocks in view, between stall sightings;
  - ignores "rocks" that sit far from every spot in a part of the field it knows well (the base of the big pillar used to look like one);
  - remembers which spot it left half-mined, even after walking around;
  - walks toward a spot out of view when there's nothing to mine on screen.
  Each ignored "rock" is saved as a picture in `map_shots`, so wrong calls can be checked. Turn the map off with `"use_map": false`.
- **Collect logs** (`Collect logs.bat`): when something doesn't work, double-click it and send the zip it puts on your Desktop. It holds the newest logs, problem screenshots and debug frames, your config.json and sell_spots.json, and your screen size and Windows scaling. Your phone-message settings are not included.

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

