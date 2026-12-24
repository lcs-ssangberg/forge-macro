"""The raids macro's messages about loot, and the "stop when I have these ores" goal. ahk/raids.ahk starts it; it never looks at the screen.

    raid_report.py raid                     after a raid: a message right away for a rare drop
    raid_report.py summary TITLE TEXT SINCE every hour or so: raids, gold and the best drops since then ("yyyy-MM-dd HH:mm:ss")
    raid_report.py goal                     after each round of raids, only when a goal is set in the app: exit code 10 = everything is there

Messages go through forge_topdown.py --notify (Discord and/or phone; nothing if neither is set up)."""
import ctypes
import datetime
import json
import os
import re
import subprocess
import sys
import time

import loot

HERE = os.path.dirname(os.path.abspath(__file__))
RARE = ["Gargantuan", "Galaxite", "Frost Star", "Singularity", "Supermassive Black Hole", "Matter", "Anti Matter"]  # each in 6% of raids or fewer
GOOD = ["Rune Enhancer", "Resurrection Stone", "Weapon Mold", "Armor Mold"]


def path(name):
    return os.path.join(loot.DATA, name)


def read(name):
    try:
        with open(path(name), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def write(name, value):
    with open(path(name) + ".new", "w", encoding="utf-8") as f:
        json.dump(value, f, ensure_ascii=False)
    os.replace(path(name) + ".new", path(name))


def notify(title, text, priority):
    subprocess.run([sys.executable, "-W", "ignore", os.path.join(HERE, "forge_topdown.py"), "--notify", title, text, priority],
                   cwd=HERE, creationflags=0x08000000, timeout=60)


def total(rows):
    """{item: amount}; an amount that couldn't be read counts as one."""
    out = {}
    for r in rows:
        for name, n in r["items"]:
            out[name] = out.get(name, 0) + (n or 1)
    return out


def listed(items):
    return ", ".join(f"{name} x{n}" if n > 1 else name for name, n in items)


def rare_news(raids, told):
    """(title, text) for the rare drops of the raids after `told`, or None."""
    new = [r for r in raids if r["t"] > told]
    got = {n: k for n, k in total(new).items() if n in RARE}
    if not got:
        return None
    gold = sum(r["gold"] or 0 for r in new)
    return "Rare drop: " + listed(got.items()), f"Raid of {new[-1]['t'][11:16]}, +${gold:,}"


def summary(raids, text, since, now):
    rows = [r for r in raids if r["t"] >= since]
    if not rows:
        return text
    gold, hours, got = sum(r["gold"] or 0 for r in rows), (now - loot.when(since)).total_seconds() / 3600, total(rows)
    lines = [text, f"Gold from the raids: ${gold:,}" + (f" (${gold / hours:,.0f} an hour)" if hours > 0.25 else "")]
    rare, good = [(n, got[n]) for n in RARE if n in got], [(n, got[n]) for n in GOOD if n in got]
    runes = sum(k for n, k in got.items() if re.search(r" III$", n))
    if rare:
        lines.append("Rare: " + listed(rare))
    if good or runes:
        lines.append("Also: " + listed(good + ([("Rune III", runes)] if runes else [])))
    return "\n".join(lines)


def goal_left(goal, s):
    """{ore: how many are still missing}. Counted from the newest reading of the stash (or from "My ores" when the goal was set), plus what dropped since."""
    stash = s.get("stash") if goal.get("follow") else None
    if stash and stash["t"] >= goal["at"]:
        since, have = stash["t"], {n: k or 0 for n, k in stash["items"]}
    else:
        since, have = goal["at"], goal["have"]
    # (only amounts that were read: better one round too many than stopping too early)
    drops = [(n, k) for r in s["raids"] + s["eclipse"] if r["t"] > since for n, k in r["items"] if k]
    left = {}
    for ore, need in goal["need"].items():
        more = need - have.get(ore, 0) - sum(k for n, k in drops if n == ore)
        if more > 0:
            left[ore] = more
    return left


def main():
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    ctypes.windll.kernel32.SetPriorityClass(ctypes.c_void_p(-1), 0x40)  # idle: the fight goes on beside this
    if what == "raid":
        time.sleep(12)  # the picture has to be 5 s old, and its line in raid_wins.log comes after it
        s, state = loot.update(), read("report.json")
        told = state.get("told") or (s["raids"][-2]["t"] if len(s["raids"]) > 1 else "")
        news = rare_news(s["raids"], told)
        if s["raids"]:
            write("report.json", {"told": s["raids"][-1]["t"]})
        if news:
            notify(*news, "low")
    elif what == "summary":
        title, text, since = sys.argv[2:5]
        try:
            text = summary(loot.update()["raids"], text, since, datetime.datetime.now())
        except (RuntimeError, OSError) as ex:
            print(f"no loot in this message: {ex}")  # (the message itself still goes out)
        notify(title, text, "low")
    elif what == "goal":
        goal = read("goal.json")
        if not goal.get("need"):
            return 0
        time.sleep(6)
        left = goal_left(goal, loot.update())
        print("still missing: " + (listed(left.items()) or "nothing"))
        if not left:
            os.remove(path("goal.json"))  # (or the next run would stop after its first round)
            return 10
    else:
        sys.exit(__doc__)
    return 0


if __name__ == "__main__":
    sys.exit(main())
