# Forge Calculator

A damage calculator and build optimizer for the Roblox game "The Forge". It never touches the game: you fill in your gear, it does the numbers.

- **Calculator**: damage a second, EHP and gear score of your setup, with where every stat comes from and a simulated fight.
- **Optimizer**: finds the best build for a goal, or the best ores, race, weapon or armor for what you wear.
- **Ranking**: the best build of every weapon type (damage, one big hit, tank, balanced, gear score), ready-made or worked out with your own settings, and every weapon by damage a second in the same build: endgame, without the rarest ores, the bare weapon, or with your own gear.
- **Gear**: your pieces, setups and ores, what to upgrade next and what is still to be farmed.
- **Guide**: every ore, weapon, armor, race, rune and skill with its numbers.

## Run it

Unzip `Forge-Calculator.zip` and open `Forge Calculator.exe`. Nothing has to be installed. Windows may say it doesn't know the program the first time: *More info*, *Run anyway*.
It gets the newest version of this branch each time it opens; without internet it opens the one it has.

From source: `pip install -r requirements.txt`, then `python forge_calculator.py`. The download is made with `python tools/build_app.py`.

Your gear is kept in `%LOCALAPPDATA%\ForgeCalculator`.

## Work on it

This branch has only the calculator. The macro is on `main` and `dev`, and so are the numbers: they are changed there first. To take the newest ones over:

    git checkout dev -- app/calc.js app/engine.js app/sim.js app/worker.js app/data.json app/caps.json app/builds.json tests/test_engine.js

**A push to this branch reaches everybody who has the exe** the next time they open it. A new download is only needed when `forge_exe.py` or a package changes.

Tests: `python tests/test_app.py`, and `node tests/test_engine.js 1` to `5` (beside each other).

Game data and damage formulas: [The Forge Official Roblox Wiki](https://forgewiki.org), CC BY-SA 4.0.
