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
for call in (lambda: vh.fm.pydirectinput.press("a"), lambda: vh.fm.pydirectinput.click(),
             lambda: vh.fm.pydirectinput.moveTo(1, 1), lambda: vh.fm.keyboard.press("a"),
             lambda: vh.fm.press("a"), lambda: vh.fm.mouse_down()):
    try:
        call()
    except RuntimeError:
        continue
    raise AssertionError("an input call went through")
print("nearest mapping, step keys and arena safety ok, input is blocked")
