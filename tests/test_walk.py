"""The walk to a rock, with a pretend character: it moves while W/A/S/D are held, the tracker follows
it 15 times a second, and one look takes as long as on a slow tester's PC (2.4 s) or a fast one.
No game and no pictures needed. Run:  python tests/test_walk.py"""
import math
import os
import sys
import threading
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import forge_topdown as td  # noqa: E402

SPEED = 300.0  # screen px a second (3.24 s per 1000 px, measured on 2880-wide screens)
R = 60.0  # the rock's radius plus the character's
VEL = {"d": (1, 0), "a": (-1, 0), "s": (0, 1), "w": (0, -1)}


class NoKeys:  # instead of pressing real keys
    @staticmethod
    def keyDown(k):
        pass

    @staticmethod
    def keyUp(k):
        pass


td.fm.pydirectinput = NoKeys
td.T["map_log"] = False
td.T["mine"] = "all"
td.T["sprint"] = False


def walk(look_s, rock_at, wall=False, blind_from=None, closeup=()):
    """Walk to one rock at rock_at (px from us). Returns (result, log lines, closest gap, last gap)."""
    W, H = 2880, 1800
    P = (td.T["player_xy"][0] * W, td.T["player_xy"][1] * H)
    me = [0.0, 0.0]  # where the character is
    lines = []
    td.log = lines.append
    td.Ctl.running = True
    td.TRACK = tr = td.Tracker(None)  # driven by hand below, not started
    td._prev.clear()
    td.DANGER.update(dist=float("inf"))
    td.MINED.clear()
    done = threading.Event()
    gaps = []

    def world():  # the character moves while keys are held; the tracker sees it 15x a second
        t0 = last = time.time()
        next_tr = t0
        lost = [0.0, 0.0]  # walking the tracker never saw (during a close-up it can't measure)
        while not done.is_set():
            t = time.time()
            if not wall:
                vx = sum(VEL[k][0] for k in td.fm.HELD_KEYS if k in VEL)
                vy = sum(VEL[k][1] for k in td.fm.HELD_KEYS if k in VEL)
                n = math.hypot(vx, vy) or 1
                me[0] += vx / n * SPEED * (t - last)
                me[1] += vy / n * SPEED * (t - last)
                if td._prev.get("closeup"):
                    lost[0] += vx / n * SPEED * (t - last)
                    lost[1] += vy / n * SPEED * (t - last)
            last = t
            gaps.append(math.hypot(rock_at[0] - me[0], rock_at[1] - me[1]) - R)
            if t >= next_tr:
                next_tr += 1 / 15
                if (blind_from is None or math.hypot(rock_at[0] - me[0], rock_at[1] - me[1]) - R > blind_from)                         and not td._prev.get("closeup"):  # (in a close-up the tracker can't measure either)
                    # (the ground slides the other way; blind: it stays put, and that walking is lost)
                    tr.cum = [-(me[0] - lost[0]), -(me[1] - lost[1])]
                    tr.good_t = t
                    tr.hist.append((t, tr.cum[0], tr.cum[1]))
                tr.check_stop(t)
                tr.guard(None, t)  # (wave 3's safety, as in the real tracker; no arena here)
            time.sleep(0.003)

    seen = {}

    def grab(scr):
        td._prev["tr"] = tuple(tr.cum)
        seen["me"] = tuple(me)
        return None, np.zeros((H, W, 3), np.uint8)

    def scan(bgr):
        seen["n"] = seen.get("n", 0) + 1
        if seen["n"] in closeup:  # the camera jumped in close: no rocks, nothing measured (as in scan)
            td._prev["closeup"] = td._prev.get("closeup", 0) + 1
            td._prev["shift"] = (0.0, 0.0)
            time.sleep(look_s)
            return []
        td._prev["closeup"] = 0
        tr_now, tr_old = td._prev["tr"], td._prev.get("tr_base")
        td._prev["shift"] = (tr_now[0] - tr_old[0], tr_now[1] - tr_old[1]) if tr_old else (0.0, 0.0)
        td._prev["tr_base"] = tr_now
        time.sleep(look_s)
        x, y = rock_at[0] - seen["me"][0] + P[0], rock_at[1] - seen["me"][1] + P[1]
        return [(x, y, math.pi * 40 ** 2, max(0.0, math.hypot(x - P[0], y - P[1]) - R), False)]

    for name, f in (("grab", grab), ("scan", scan), ("stash_full", lambda g: False), ("problem", lambda *a, **k: None),
                    ("snapshot", lambda *a: None), ("allowed_rock", lambda r, P: True),
                    ("half_mined_far", lambda b, r: False), ("remember_mined", lambda *a, **k: None),
                    ("wall_check", lambda k: k), ("from_home", lambda r, P: 0.0)):
        setattr(td, name, f)
    th = threading.Thread(target=world, daemon=True)
    th.start()
    try:
        res = td.approach(None)[0]
    finally:
        td.set_keys(set())
        time.sleep(0.1)
        done.set()
        th.join()
        td.TRACK = None
    return res, lines, min(gaps), gaps[-1]


for pace, look in (("slow PC", 2.4), ("fast PC", 0.24)):
    for rock in ((500, 0), (-300, 280), (60, -130)):
        res, lines, closest, last = walk(look, rock)
        blocked = [ln for ln in lines if "blocked" in ln or "can't get" in ln or "went past" in ln]
        assert res == "arrived" and not blocked, (pace, rock, res, lines)
        # stopped at the rock: not short of it, and not far into/past it
        assert last <= td.T["touch_px"] + 5 and closest > -SPEED / 15 - 15, (pace, rock, closest, last, lines)
    print(f"walk ({pace}, one look {look}s): gets to rocks, never 'blocked', stops at the rock")

# into a wall: blocked, and the line says we didn't move
res, lines, _, _ = walk(0.5, (500, 0), wall=True)
assert res == "stuck" and any("blocked (gap" in ln and "we moved 0px" in ln for ln in lines), lines
print("walk into a wall: blocked, 'we moved 0px'")

# the tracker goes blind near the rock (a close-up): it lets go rather than walk on blind
for look in (2.4, 0.24):
    res, lines, closest, _ = walk(look, (500, 0), blind_from=80)
    # (it walks on blind for track_blind_s; in the game the rock itself stops us)
    assert closest > -SPEED * (0.25 + 1 / 15) - 15 and res == "arrived", (look, res, closest, lines)
    assert not [ln for ln in lines if "blocked" in ln or "can't get" in ln], lines
print("tracker blind near the rock: lets go, then still gets there")

# the camera jumps in close (under an overhang) for 6 looks on the way: not 'lost track'
res, lines, _, _ = walk(0.24, (1200, 0), closeup=range(6, 10))  # (walking at full speed by then)
assert res == "arrived" and not [ln for ln in lines if "lost" in ln], (res, lines)
t0 = time.time()
res, lines, _, _ = walk(0.24, (1200, 0), closeup=range(3, 1000))  # a close-up that doesn't end
assert res == "lost" and time.time() - t0 < td.T.get("closeup_walk_s", 2.0) + 3, (res, time.time() - t0)
print("camera close-up on the way: keeps going for the rock, but not blind for long")

# a safety back-off (other keys than the ones chosen for the rock) is never let go of
tr = td.Tracker(None)
td._prev["sent_keys"] = {"a"}
td.fm.HELD_KEYS.add("a")
tr.stop_at((960.0, 909.0, 5000.0, 0.0, False), (960.0, 909.0), (0.0, 0.0), {"d"})
tr.good_t = time.time()
tr.check_stop(time.time())
assert "a" in td.fm.HELD_KEYS and td._prev["sent_keys"] == {"a"}
td.fm.HELD_KEYS.clear()
print("safety back-off keys: left alone")
# wave 3: the tracker's safety between looks - it only ever lets go of keys
def guarded(sent, held, keys_age=0.0, arena=None):
    td.fm.HELD_KEYS.clear()
    td.fm.HELD_KEYS.update(held)
    td._prev.clear()
    td._prev.update(sent_keys=set(sent), keys_t=time.time() - keys_age, screen_w=2880)
    td.WORLD.update(x=0.0, y=0.0)
    td.ZOOM["z"] = 1.0
    td.DANGER.update(dist=float("inf"), dir=(0.0, 0.0))
    if arena:
        td.DANGER.update(dist=arena, dir=(-1.0, 0.0))  # the arena is to our left
    td.Tracker(None).guard(None, time.time())
    return set(td.fm.HELD_KEYS), td._prev["sent_keys"]


keep = (td.T["arena_keep_px"] + td.T["arena_panic_px"]) / 2
assert guarded({"a", "w"}, {"a", "w"}, arena=keep) == ({"w"}, {"w"})  # toward it: let go of A only
assert guarded({"d"}, {"d"}, arena=keep) == ({"d"}, {"d"})  # away from it: left alone
assert guarded({"d", "s"}, {"d", "s", "shift"}, keys_age=9) == ({"shift"} - {"shift"}, set())  # hung walk
assert guarded(set(), {"a", "shift"}, keys_age=60, arena=keep) == ({"a", "shift"}, set())  # the reset run's own keys
td.fm.HELD_KEYS.clear()
print("tracker safety: lets go of keys toward the arena and of a hung walk's, leaves the rest")

# T: yours pauses the macro; the macro's own (opening the stash to sell) never does
td.Ctl.running = True
td.fm.SENT_AT["t"] = time.time()
td.inventory_pause()
assert td.Ctl.running
td.fm.SENT_AT["t"] = 0.0
td._prev["stashing"] = True
td.inventory_pause()
assert td.Ctl.running
td._prev["stashing"] = False
td.inventory_pause()
assert not td.Ctl.running
td.inventory_pause()
assert not td.Ctl.running  # (T again doesn't un-pause: F6 does)
print("T pauses; the macro's own T doesn't")
# watchers on another screen size (1920x1080): the wide search for the 'stash full' notice ran on
# every look (1 s of a tester's 2.2 s look). Now: at most every 15 s, and the size it was found
# at is remembered and tried first.
import cv2  # noqa: E402
fm = td.fm
fm.MENU.update(sizes=fm._menu_sizes(1920, 1080), ref=False)
fm.WATCH.clear()
rng = np.random.default_rng(1)
screen = rng.integers(0, 255, (1080, 1920), np.uint8)
plain = screen.copy()
note = cv2.cvtColor(fm.STASH[0][1], cv2.COLOR_GRAY2BGR) if fm.STASH[0][1].ndim == 2 else fm.STASH[0][1]
note = cv2.resize(cv2.cvtColor(note, cv2.COLOR_BGR2GRAY), None, fx=0.71, fy=0.71, interpolation=cv2.INTER_AREA)
screen[300:300 + note.shape[0], 700:700 + note.shape[1]] = note
assert fm.stash_full(screen)  # found by the wide search, its size remembered
t0 = time.perf_counter()
assert not fm.stash_full(plain)  # nothing there: no wide search again so soon - quick
quick = time.perf_counter() - t0
sizes = list(fm.MENU["sizes"])
assert fm.stash_full(screen)  # and it's found at the remembered size
assert fm.MENU["sizes"] == sizes, (fm.MENU["sizes"], sizes)  # a notice at 0.71x doesn't set the menus' size
fm.WATCH.clear()
t0 = time.perf_counter()
fm.stash_full(plain)  # (the wide search: what every look cost before)
wide = time.perf_counter() - t0
assert quick < wide / 4, (quick, wide)
print(f"stash-full watch on 1920x1080: {quick * 1000:.0f} ms a look instead of {wide * 1000:.0f} ms; still found")
fm.MENU.update(sizes=fm._menu_sizes(*fm._screen_size()), ref=fm._is_ref_screen(*fm._screen_size()))
fm.WATCH.clear()
print("all walk checks passed")
