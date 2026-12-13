"""Checks for vision_helper.py (the AHK side's eyes). No game needed. Run:  python tests/test_helper.py"""
import json
import os
import queue
import subprocess
import sys
import threading

import numpy as np

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
sys.path.insert(0, ROOT)

# ---- the real thing, over pipes (what AHK does) --------------------------------------------------
p = subprocess.Popen([sys.executable, "-u", os.path.join(ROOT, "vision_helper.py")], cwd=ROOT,
                     stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
lines = queue.Queue()
threading.Thread(target=lambda: [lines.put(l) for l in p.stdout], daemon=True).start()
seen = []


def get(timeout=90):
    raw = lines.get(timeout=timeout)
    seen.append(raw)
    return json.loads(raw)  # every stdout line must be JSON


def ask(text):
    p.stdin.write(text + "\n")
    p.stdin.flush()
    return get()


try:
    ready = get()
    assert ready == {"event": "ready", "version": 1}, ready
    assert ask('{"id":1,"cmd":"ping"}') == {"id": 1, "ok": True}
    assert ask("this is not json") == {"id": None, "ok": False, "error": "bad_json"}
    assert ask('[1,2]')["error"] == "bad_json"
    assert ask('{"id":2,"cmd":"nope"}') == {"id": 2, "ok": False, "error": "unknown_cmd"}
    r = ask('{"id":3,"cmd":"nearest_rock"}')  # the terminal is in front, so normally not Roblox
    assert r["id"] == 3 and (r["ok"] or r["error"] == "roblox_not_in_front"), r
    for i, c in enumerate(("rocks", "player", "step"), 10):
        r = ask('{"id":%d,"cmd":"%s"}' % (i, c))
        assert r["id"] == i and (r["ok"] or r["error"] == "roblox_not_in_front"), r
    assert ask('{"id":20,"cmd":"reset"}') == {"id": 20, "ok": True}
    r = ask('{"id":21,"cmd":"walk"}')  # (looks at Roblox if it happens to be in front - it presses nothing)
    assert r["id"] == 21 and (r["ok"] or r["error"] in ("roblox_not_in_front", "disconnected")), r
    assert ask('{"id":22,"cmd":"mine_check"}') == {"id": 22, "ok": False, "error": "no_mine_started"}
    assert ask('{"id":23,"cmd":"mine_start"}') == {"id": 23, "ok": True}
    assert ask('{"id":24,"cmd":"stop"}') == {"id": 24, "ok": True}
    assert ask('{"id":4,"cmd":"quit"}') == {"id": 4, "ok": True}
    assert p.wait(10) == 0
finally:
    if p.poll() is None:
        p.kill()
print(f"pipe protocol ok ({len(seen)} lines, all JSON)")

# ---- in this process: the rock mapping, and 'never sends input' ------------------------------------
import vision_helper as vh  # noqa: E402

vh._load()
td = vh.td
blank = np.zeros((900, 1600, 3), np.uint8)
assert vh.nearest(blank)["rock"] is None
real = td.find_rocks
try:
    td.find_rocks = lambda bgr: [(100.0, 50.0, 900.0, 12.34, True), (500.0, 500.0, 900.0, 40.0, False)]
    out = vh.nearest(blank, left=1000, top=200)
    assert out["rock"] == {"x": 1100, "y": 250, "kind": "yellow", "distance": 12.3}, out
    assert out["rocks"] == 2
    td.T["mine"] = "moon_only"  # yellow rocks are left alone: the grey one is the answer
    assert vh.nearest(blank)["rock"]["kind"] == "grey"
finally:
    td.find_rocks = real
    td.T["mine"] = "all"
# step: which keys to hold. The blank 1600x900 picture has the character at (800, 454.5).
try:
    td.find_rocks = lambda bgr: [(1200.0, 454.0, 900.0, 300.0, False)]
    out = vh.step(blank)
    assert out["keys"] == ["d"] and not out["arrived"], out  # rock straight to the right
    td.find_rocks = lambda bgr: [(800.0, 100.0, 900.0, 300.0, False)]
    assert vh.step(blank)["keys"] == ["w"]
    td.find_rocks = lambda bgr: [(1200.0, 454.0, 900.0, 10.0, False)]
    out = vh.step(blank)
    assert out["keys"] == [] and out["arrived"], out  # touching (gap <= touch_px)
    td.find_rocks = lambda bgr: []
    assert vh.step(blank)["keys"] == [] and not vh.step(blank)["arrived"]
    # the boss arena 100px to the right: not toward it - back off instead (the macro's safe_keys)
    td.find_rocks = lambda bgr: [(1200.0, 454.0, 900.0, 300.0, False)]
    td.DANGER.update(dist=100.0, dir=(1.0, 0.0))
    out = vh.step(blank)
    assert out["keys"] == ["a"] and out["danger"]["arena"] == 100.0, out
finally:
    td.find_rocks = real
    td.DANGER.update(dist=float("inf"), dir=(0.0, 0.0))
# ---- the walk/mine session, with made-up looks and a made-up clock ------------------------------------
class Clock:
    t = 1000.0

    @staticmethod
    def time():
        return Clock.t


gray = np.zeros((900, 1600), np.uint8)
looks = {"rocks": []}
saved = (vh.time, vh._session_look, td.stash_full, td.MINED[:])
vh.time = Clock
vh._session_look = lambda: (gray, blank, looks["rocks"], 0, 0)
td.stash_full = lambda g: False
td._prev["closeup"] = td._prev["inside_rock"] = 0


def fresh():
    vh.S.update(on=True, target=None, mine=None)
    td.MINED.clear()
    Clock.t += 100


try:
    # walk: pick yellow first, keep following the same rock, arrive when touching, nothing near home
    fresh()
    looks["rocks"] = [(1200.0, 454.0, 900.0, 100.0, False), (800.0, 100.0, 900.0, 400.0, True)]
    w = vh.walk()
    assert w["state"] == "walking" and w["rock"]["kind"] == "yellow" and w["keys"] == ["w"], w
    assert w["hold_ms"] == 0, w  # far away: keep holding the keys
    looks["rocks"] = [(1200.0, 454.0, 900.0, 50.0, False), (805.0, 110.0, 900.0, 390.0, True)]
    assert vh.walk()["rock"]["kind"] == "yellow"  # still the same one, though the grey is nearer now
    looks["rocks"] = [(805.0, 440.0, 900.0, 10.0, True)]
    w = vh.walk()
    assert w["arrived"] and w["state"] == "arrived" and w["keys"] == [], w
    fresh()
    looks["rocks"] = []
    assert vh.walk()["state"] == "none"
    # close: hold only as long as it takes to touch it (the picture is old by the time we answer); at it already: let go
    fresh()
    looks["rocks"] = [(1100.0, 454.0, 900.0, 60.0, False)]  # 1600 px wide: ~171 px/s, so 34 px to go = ~200 ms
    w = vh.walk()
    assert w["keys"] == ["d"] and 150 < w["hold_ms"] < 250 and w["gap"] == 60.0, w
    looks["rocks"] = [(1100.0, 454.0, 900.0, 27.0, False)]
    assert vh.walk()["hold_ms"] == 30
    looks["rocks"] = [(1100.0, 454.0, 900.0, 100.0, False)]
    vh.S["pic_t"] = Clock.t - 0.5  # a slow look: by the time we answer we'd be there - but never let go of the keys
    w = vh.walk()
    assert w["keys"] == ["d"] and w["hold_ms"] == 30, w
    vh.S["pic_t"] = None
    # no direction flicker near a diagonal: 5 degrees picks d, and 25 degrees stays d (fresh it would be d+s)
    fresh()
    looks["rocks"] = [(1100.0, 480.5, 900.0, 300.0, False)]
    assert vh.walk()["keys"] == ["d"]
    looks["rocks"] = [(1100.0, 594.5, 900.0, 300.0, False)]
    assert vh.walk()["keys"] == ["d"]
    looks["rocks"] = [(1000.0, 800.0, 900.0, 300.0, False)]  # now clearly below-right: it may turn
    assert vh.walk()["keys"] == ["d", "s"]
    # stuck: the same rock for longer than approach_timeout_s without arriving -> skipped
    fresh()
    looks["rocks"] = [(1200.0, 454.0, 900.0, 300.0, False)]
    assert vh.walk()["state"] == "walking"
    Clock.t += td.T["approach_timeout_s"] + 1
    assert vh.walk()["state"] == "stuck" and vh.S["target"] is None and len(td.MINED) == 1
    # pause keeps the run's memory (home, mined spots)
    vh.stop()
    assert vh.S["on"] and len(td.MINED) == 1 and not vh.fm.Ctl.running
    # ore hunt isn't ported: say so
    td.T["mine"] = "ore_hunt"
    assert vh.walk() == {"ok": False, "error": "ore_hunt_not_supported"}
    td.T["mine"] = "all"
    fresh()
    td.stash_full = lambda g: True
    assert vh.walk()["state"] == "full" and vh.mine_start()["ok"]
    assert vh.mine_check()["state"] == "mining"  # (the stash is only checked once a second)
    Clock.t += 2
    assert vh.mine_check()["state"] == "full"
    td.stash_full = lambda g: False
    td._prev["inside_rock"] = 1
    assert vh.walk()["state"] == "inside_rock"
    td._prev["inside_rock"] = 0

    # mine: a rock that shrinks to its base is mined (and its base is remembered, so it is hidden)
    fresh()
    vh.S["target"] = (800.0, 454.0, 900.0, 5.0, False)
    vh.mine_start()
    looks["rocks"] = [(800.0, 454.0, 900.0, 5.0, False)]
    m = vh.mine_check()
    assert m["swing"] and m["hold_ms"] == 80 and m["keys"], m  # the first look: a tiny step to face it
    for _ in range(5):
        m = vh.mine_check()
        assert m["state"] == "mining" and m["swing"] and not m["keys"], m
    looks["rocks"] = [(800.0, 454.0, 300.0, 5.0, False)]
    states = [vh.mine_check()["state"] for _ in range(3)]
    assert states == ["mining", "mining", "mined"], states
    assert len(td.MINED) == 1 and td.MINED[0][3] == 900.0
    assert vh.S["target"] is None and vh.S["mine"] is None  # done: the walk picks a new rock

    # mine: unseen for gone_checks looks and gone_min_s -> mined; stops swinging meanwhile
    fresh()
    vh.S["target"] = (800.0, 454.0, 900.0, 5.0, False)
    vh.mine_start()
    looks["rocks"] = [(800.0, 454.0, 900.0, 5.0, False)]
    vh.mine_check()
    looks["rocks"] = []
    seen = []
    for _ in range(3):
        Clock.t += 0.5
        seen.append(vh.mine_check())
    assert [m["state"] for m in seen] == ["mining", "mining", "mined"] and not seen[0]["swing"], seen

    # mine: gives up after max_mine_s; the camera inside the rock is not 'gone'; a rock not touching: step closer
    fresh()
    vh.S["target"] = (800.0, 454.0, 900.0, 5.0, False)
    vh.mine_start()
    looks["rocks"] = [(800.0, 454.0, 900.0, 5.0, False)]
    vh.mine_check()
    td._prev["closeup"] = 2
    looks["rocks"] = []
    for _ in range(4):
        m = vh.mine_check()
        assert m["state"] == "mining" and m["gone"] == 0 and not m["swing"], m
    td._prev["closeup"] = 0
    looks["rocks"] = [(1000.0, 454.0, 900.0, 40.0, False)]  # near, but not touching
    Clock.t += 2
    m = vh.mine_check()
    assert m["swing"] and m["keys"] == ["d"], m
    Clock.t += vh.fm.CFG["mining"]["max_mine_s"]
    assert vh.mine_check()["state"] == "gave_up"
finally:
    vh.time, vh._session_look, td.stash_full = saved[:3]
    td.MINED[:] = saved[3]
    td._prev["closeup"] = td._prev["inside_rock"] = 0
    vh.S.update(on=False, target=None, mine=None)
    vh.fm.Ctl.running = False
for call in (lambda: vh.fm.pydirectinput.press("a"), lambda: vh.fm.pydirectinput.click(),
             lambda: vh.fm.pydirectinput.moveTo(1, 1), lambda: vh.fm.keyboard.press("a"),
             lambda: vh.fm.press("a"), lambda: vh.fm.mouse_down()):
    try:
        call()
    except RuntimeError:
        continue
    raise AssertionError("an input call went through")
print("nearest mapping, step keys, walk/mine session and arena safety ok, input is blocked")
