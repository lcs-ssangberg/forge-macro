"""Checks for the parts of the macro that are risky to get wrong. Run:  python tests/test_detect.py

Most of them use real pictures from %LOCALAPPDATA%\\ForgeMacro\\known_ores (each PC's own
samples, never deleted by the macro; not in the repo). Without that folder only the checks that
need no pictures run."""
import glob
import math
import os
import sys
import time

import cv2
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import forge_topdown as td  # noqa: E402

td.T["map_log"] = False
KO = os.path.join(td.DATA_DIR, "known_ores")


def pics(*parts):
    return sorted(glob.glob(os.path.join(KO, *parts)))


def full(f):
    im = cv2.imread(f)
    return cv2.resize(im, (2880, 1800)) if im.shape[1] < 2000 else im  # (some were saved half size)


# --- ore hunt: keep / leave / zoom for each choice of wanted ores (no pictures needed)
ALL = dict(hunt_aidaite=True, hunt_fireatackkite=True, hunt_ghost=True, hunt_other=True)
TONIGHT = dict(hunt_aidaite=True, hunt_fireatackkite=False, hunt_ghost=True, hunt_other=False)
MERFB = {"merfarukite": 218, "aidaite": 39, "fireatackkite": 15, "other": 13}  # clearly Merfarukite
FIRE = {"merfarukite": 0, "aidaite": 30, "fireatackkite": 300, "other": 12}
AID = {"merfarukite": 10, "aidaite": 90, "fireatackkite": 20, "other": 5}
LITTLE = {"merfarukite": 5, "aidaite": 5, "fireatackkite": 0, "other": 0}
real_wanted_colour = td.wanted_colour


def verdict(settings, colour, bands, zoomed=False, kind=None):
    td.T.update(settings)
    td.wanted_colour = lambda b, t: colour
    h = td.Hunt(0.0)
    h.half_at, h.how, h.bands, h.zoomed, h.kind, h.colour = 0.0, "test", bands, zoomed, kind, colour
    return h.decide(None, (0, 0), 10.0)


td.T.update(TONIGHT)
assert td.hunt_wanted() == {"aidaite", "ewalkerite"}
assert verdict(ALL, 60, FIRE) == "keep" and verdict(ALL, 6, {**LITTLE, "aidaite": 1}) == "leave"
assert verdict(TONIGHT, 60, FIRE) == "zoom"                       # only some wanted: look closer
assert verdict(TONIGHT, 60, FIRE, True, "fireatackkite") == "leave"
assert verdict(TONIGHT, 60, AID, True, "aidaite") == "keep"
assert verdict(TONIGHT, 60, AID, True, "") == "keep"              # close-up saw nothing: far look decides
assert verdict(TONIGHT, 60, FIRE, True, None) == "leave"
assert verdict(TONIGHT, 6, {**LITTLE, "aidaite": 1}) == "leave"   # a speck: not worth a zoom
assert verdict(TONIGHT, 10, LITTLE) == "zoom"                       # a little blue-violet: look closer
assert verdict(TONIGHT, 10, LITTLE, True, "") == "leave"            # ... the close-up saw nothing wanted
assert verdict(TONIGHT, 10, AID) == "zoom"                        # fox mostly under hue_min: still looked at
assert verdict(TONIGHT, 60, MERFB, True, "merfarukite") == "leave"
assert verdict(TONIGHT, 60, MERFB, True, "") == "leave"           # (far look: clearly merfarukite)
# Aidaite vs Merfarukite bands, from the 2026-12-07 pop-up-confirmed Aidaites and the red-edged blue ones
assert td.violet_kind({"merfarukite": 326, "aidaite": 306, "fireatackkite": 11, "other": 3}, 25) == "aidaite"
assert td.violet_kind({"merfarukite": 427, "aidaite": 428, "fireatackkite": 34, "other": 19}, 25) == "aidaite"
assert td.violet_kind({"merfarukite": 163, "aidaite": 100, "fireatackkite": 29, "other": 22}, 25) == "aidaite"  # unsure
assert td.violet_kind({"merfarukite": 218, "aidaite": 39, "fireatackkite": 15, "other": 13}, 25) == "merfarukite"
# every rock finished 2026-12-07/08 (pop-ups: Fireatackkite at 02:01 03:46 08:11 08:48 09:57 11:00,
# the rest Aidaite): Fireatackkite is told apart, and no Aidaite is ever called something else
AIDS = [(940, 992, 46, 24), (513, 2053, 199, 55), (595, 1660, 120, 40), (257, 359, 45, 8), (683, 507, 30, 46),
        (223, 1225, 37, 6), (353, 828, 39, 18), (94, 442, 22, 0), (353, 796, 47, 23), (98, 353, 13, 5),
        (154, 700, 35, 2), (71, 251, 18, 3), (130, 549, 16, 3), (163, 100, 29, 22)]
FIRES = [(15, 635, 271, 1), (16, 274, 146, 3), (14, 657, 191, 2), (15, 675, 207, 5), (31, 750, 273, 1), (18, 329, 114, 4)]
KEYS = ("merfarukite", "aidaite", "fireatackkite", "other")
assert all(td.violet_kind(dict(zip(KEYS, b)), 25) == "aidaite" for b in AIDS)
assert all(td.violet_kind(dict(zip(KEYS, b)), 25) == "fireatackkite" for b in FIRES)
td.T["hunt_fire_ratio"] = 0  # off: as before
assert all(td.violet_kind(dict(zip(KEYS, b)), 25) == "aidaite" for b in FIRES)
td.T.pop("hunt_fire_ratio")
assert verdict({**TONIGHT, "hunt_label": True}, 0, FIRE) == "zoom"   # --label-ores: every rock looked at
assert verdict({"hunt_label": True}, 0, FIRE, True, "") == "keep"      # ... and finished
td.T.pop("hunt_label")
td.wanted_colour = real_wanted_colour
# Ewalkerite from the normal height: a white blob with pink beside it is finished, no zoom; a
# plain white blob is no reason to zoom (the 3 Ewalkerite on 2026-12-08: 3-6 px, 503 others 0)
td.wanted_colour = lambda b, t: 0
for pink, want in ((3, "keep"), (1, "keep"), (0, "leave")):
    h = td.Hunt(0.0)
    h.half_at, h.how, h.bands, h.colour = 0.0, "test", dict(LITTLE, aidaite=0, merfarukite=0), 0
    h.ghost = {"px": 73, "bright": 243, "round": 0.65, "red": 1, "pink": pink, "suspect": True}
    assert h.decide(None, (0, 0), 10.0) == want, (pink, want)
    assert (want == "keep") == bool(getattr(h, "ewalk", False))
td.wanted_colour = real_wanted_colour
print("ewalkerite from the normal height (white + pink): ok")

# 'already half-mined' but the ring is round and whole (03:17:53, 2026-12-08): back to mining
saved_shape, saved_log = td.shell_shape, td.log
td.shell_shape, td.log = (lambda b, t: (30.0, 0.95)), (lambda m: None)
try:
    h = td.Hunt(0.0)
    h.half_at, h.how = 2.0, "it was already half-mined when we got there"
    assert h.decide(None, (0, 0), 2.1) == "wait" and h.half_at is not None
    assert h.decide(None, (0, 0), 2.2) == "wait" and h.half_at is None and h.base == [30.0]
finally:
    td.shell_shape, td.log = saved_shape, saved_log
print("'already half-mined' false alarm: ok")

# the zoom check's reference: the middle of 3 readings, so one odd one (54px for ~20) can't set it
saved_sizes, saved_stats, saved_problem = list(td.SELF_SIZES), td.STATS, td.problem
td.STATS = type("S", (), {"n": {"yellow": 3, "grey": 0}})()
fired = []
td.problem, td.log = (lambda *a, **k: fired.append(a)), (lambda m: None)
try:
    for k in ("ref_self", "self_reads", "zoom_off"):
        td._prev.pop(k, None)
    for size in (54.0, 20.0, 21.0):
        td.SELF_SIZES[:] = [size]
        td.check_zoom(None)
    assert td._prev["ref_self"] == 21.0, td._prev
    for _ in range(3):
        td.check_zoom(None)
    assert not fired
    # zooming back to the same zoom after a close-up keeps the sizes; a real zoom change drops them
    td.SELF_SIZES[:] = [20.0, 21.0]
    td.set_zoom(1.0)
    assert td.SELF_SIZES == [20.0, 21.0]
    td.set_zoom(2.5)
    assert td.SELF_SIZES == []
    td.set_zoom(1.0)
finally:
    td.SELF_SIZES[:], td.STATS, td.problem, td.log = saved_sizes, saved_stats, saved_problem, saved_log
    for k in ("ref_self", "self_reads", "zoom_off"):
        td._prev.pop(k, None)
print("zoom check reference: ok")
td.T.update(ALL)
print("ore hunt choices: ok")

# --- Discord messages: what a webhook receives (a local fake one; no network)
import http.server, json, threading  # noqa: E401,E402
got = []


class Hook(http.server.BaseHTTPRequestHandler):
    def do_POST(self):
        got.append((self.headers.get("User-Agent"), json.loads(self.rfile.read(int(self.headers["Content-Length"])))))
        self.send_response(204)
        self.end_headers()

    def log_message(self, *a):
        pass


srv = http.server.HTTPServer(("127.0.0.1", 0), Hook)
threading.Thread(target=srv.serve_forever, daemon=True).start()
real_notify_cfg = td.notify_cfg
td.notify_cfg = lambda: {"discord_webhook": f"http://127.0.0.1:{srv.server_port}/api/webhooks/1/x"}
td.notify("Forge macro: stopped", "x" * 3000, "urgent")
td.notify_wait(5)
srv.shutdown()
td.notify_cfg = real_notify_cfg
assert got and got[0][0] != "" and "urllib" not in got[0][0]  # (Discord turns away urllib's User-Agent)
assert got[0][1]["content"].startswith(":warning: **Forge macro: stopped**") and len(got[0][1]["content"]) == 2000
print("discord messages: ok")

# --- boss arena / brick floor safety: their size limits grow with the zoom (no pictures needed)
img = np.full((991, 1920, 3), (90, 90, 100), np.uint8)
img[300:340, 400:460] = (200, 190, 60)  # a teal glint
for z, want in ((1.0, True), (1.39, False)):
    td.ZOOM["z"] = z
    td.check_danger(img)
    assert (td.DANGER["dist"] < float("inf")) == want, z
img[150:650, 200:1100] = (200, 190, 60)  # a real arena floor, zoomed in: still counts
td.check_danger(img)
assert td.DANGER["dist"] < float("inf")
brick = np.full((991, 1920, 3), (90, 90, 100), np.uint8)
brick[100:500, 300:1100] = (60, 120, 210)
for z, want in ((1.0, True), (3.0, False)):
    td.ZOOM["z"] = z
    td.check_danger(brick)
    assert (td.BRICK["dist"] < float("inf")) == want, z
td.ZOOM["z"] = 1.0
print("arena / brick safety: ok")

# --- after a reset: how far the spawn's brick tiles are turned (a drawn tile grid, turned on purpose)
tiles = np.full((1800, 2880, 3), (150, 190, 215), np.uint8)  # sand
for y in range(0, 1800, 170):
    for x in range(0, 2880, 170):
        tiles[y + 8:y + 162, x + 8:x + 162] = (80, 120, 190)   # orange-brown brick
assert abs(td.tile_angle(tiles)) < 1
for rot in (5, -8, 15):
    M = cv2.getRotationMatrix2D((1440, 900), rot, 1.0)
    got = td.tile_angle(cv2.warpAffine(tiles, M, (2880, 1800), borderValue=(150, 190, 215)))
    assert abs(got + rot) < 1.5, (rot, got)  # (screen y points down: turned +rot reads -rot)
assert td.tile_angle(np.full((1800, 2880, 3), (90, 90, 100), np.uint8)) is None  # no tiles
print("tile angle: ok")

# --- blocked while the arena safety backs us off (stuck in a rock that reads as arena): swing
did = []
saved = {n: getattr(td, n) for n in ("mouse_down", "mouse_up", "key_up", "wait", "log")}
td.mouse_down, td.mouse_up = (lambda b: did.append("down")), (lambda b: did.append("up"))
td.key_up, td.wait, td.log = (lambda k: None), (lambda s: did.append("wait")), (lambda m: None)
try:
    for arena_push in (True, False):
        did.clear()
        now = time.time()
        td.DANGER["dist"] = 1.0 if arena_push else float("inf")
        td._prev.update(safety_moved=now if arena_push else 0, detour=None, selling=False,
                        wall_track=[(now - 4.5, 0.0, 0.0), (now - 0.5, 0.0, 0.0)])  # not moving
        td.wall_check({"d"})
        assert (did == ["down", "wait", "up"]) == arena_push, (arena_push, did)
finally:
    for n, f in saved.items():
        setattr(td, n, f)
    td.DANGER["dist"] = float("inf")
    td._prev.clear()
print("stuck while backing off from the arena: swings")

# --- walked into a wall over and over: reset the character, don't walk home (into it again)
did = []
names = ("problem", "release_all", "close_potion_prompt", "right_drag", "wait", "respawn_and_run_left",
         "reequip_pickaxe", "walk_home")
saved = {n: getattr(td, n) for n in names + ("STATS",)}
for n in names:
    setattr(td, n, (lambda name: lambda *a, **k: did.append(name))(n))
td.STATS = type("Stats", (), {"count": lambda self, k: None, "t": {}})()
try:
    for respawn in (True, False):
        did.clear()
        td._prev.clear()
        td.recover(None, "test", respawn=respawn)
        assert ("respawn_and_run_left" in did) == respawn and ("walk_home" in did) != respawn, did
finally:
    for n, f in saved.items():
        setattr(td, n, f)
    td._prev.clear()
print("lost against a wall: resets the character")

# --- no map of its own yet: the shipped starter map, and home in the middle of its spots
m = td.rock_map.load(os.path.join(os.path.dirname(__file__), "no_such_map.json"))
assert m and m.get("starter") and len(m["xy"]) >= 12, m and len(m["xy"])
saved = dict(td.MAPS), dict(td.SHED), dict(td.ZOOM)
try:
    td.MAPS.update(m=m, turn=90.0, scale=2.0)
    td.SHED.update(x=100.0, y=50.0)
    td.ZOOM["z"] = 1.0
    mid = (m["xy"].min(axis=0) + m["xy"].max(axis=0)) / 2  # camera turned 90: (x, y) -> (-y, x)
    hx, hy = td.home_point()
    assert abs(hx - (100 - 2 * mid[1])) < 1 and abs(hy - (50 + 2 * mid[0])) < 1, (hx, hy, mid)
finally:
    for d, v in zip((td.MAPS, td.SHED, td.ZOOM), saved):
        d.clear()
        d.update(v)
print("starter map: ok")

# --- a rock far from every map spot is still mined (the spots were off; it ignored real rocks)
saved = {n: getattr(td, n) for n in ("map_trusted", "map_spot", "map_seen", "map_snapshot", "log")}
saved_m = dict(td.MAPS)
td.map_trusted, td.map_spot, td.map_seen = (lambda: True), (lambda r: (0, 500.0)), (lambda r: True)
td.map_snapshot, td.log = (lambda r, note: None), (lambda m: None)
td.MAPS.update(any_scr=np.array([[5000.0, 5000.0]]), scale=1.0)
try:
    flag = td.T.pop("map_ignore_off_spot", None)
    assert td.map_allows((100, 100, 3000, 0, False))
    td.T["map_ignore_off_spot"] = True  # the old rule, still there to turn on
    assert not td.map_allows((100, 100, 3000, 0, False))
finally:
    td.T.pop("map_ignore_off_spot", None)
    if flag is not None:
        td.T["map_ignore_off_spot"] = flag
    for n, f in saved.items():
        setattr(td, n, f)
    td.MAPS.clear()
    td.MAPS.update(saved_m)
print("rocks off the map's spots: still mined")

# --- a rock the ore hunt is finishing goes unseen (its broken-open shell isn't seen as a rock):
# keep swinging, and only call it gone after kept_gone_s. A normal rock: gone after gone_min_s
did = []
names = ("press_into", "grab", "scan", "stash_full", "mouse_down", "mouse_up", "set_keys", "wait",
         "log", "snapshot", "remember_mined")
saved = {n: getattr(td, n) for n in names}
saved_t = {k: td.T.get(k) for k in ("gone_min_s", "gone_checks", "kept_gone_s")}
blank = np.zeros((1800, 2880, 3), np.uint8)
td.press_into = lambda scr, t, px: (t, None, time.time())
td.grab, td.scan, td.stash_full = (lambda scr: (None, blank)), (lambda bgr: []), (lambda g: False)
td.mouse_down, td.mouse_up = (lambda b: did.append("down")), (lambda b: did.append("up"))
td.set_keys, td.log, td.snapshot = (lambda k: None), (lambda m: None), (lambda *a: None)
td.remember_mined, td.wait = (lambda *a, **k: None), (lambda s: time.sleep(0.02))
td.T.update(gone_min_s=0.1, gone_checks=3, kept_gone_s=0.8)
try:
    for kept in (False, True):
        did.clear()
        td._ore.pop("kept_px", None)
        if kept:
            td._ore["kept_px"] = 50
        t0 = time.time()
        assert td._mine(None, (1440, 900, 2000, 40, False)) == "mined"
        took = time.time() - t0
        assert (took >= 0.8) == kept, (kept, took)
        assert ("down" in did) == kept, (kept, did)  # swings on at a rock we're finishing
finally:
    for n, f in saved.items():
        setattr(td, n, f)
    for k, v in saved_t.items():  # (a setting that wasn't there is taken out again)
        td.T.pop(k, None) if v is None else td.T.__setitem__(k, v)
    td._ore.pop("kept_px", None)
print("a rock we're finishing isn't given up on when its shell goes unseen")

# --- touching a whole rock that never breaks (not facing it): walk into it again before giving up
steps = []
saved = {n: getattr(td, n) for n in names + ("step_toward",)}
saved_t = {k: td.T.get(k) for k in ("redo_min_s", "redo_every_s", "reface_every_s")}
saved_max = td.CFG["mining"]["max_mine_s"]
P = td.player_px(blank.shape)
rock = (P[0] + 60, P[1], 4000, 0, False)  # touching (gap 0), whole the whole time
td.press_into = lambda scr, t, px: (t, None, time.time())
td.grab, td.scan, td.stash_full = (lambda scr: (None, blank)), (lambda bgr: [rock]), (lambda g: False)
td.mouse_down, td.mouse_up, td.set_keys = (lambda b: None), (lambda b: None), (lambda k: None)
td.log, td.snapshot, td.remember_mined = (lambda m: None), (lambda *a: None), (lambda *a, **k: None)
td.wait, td.step_toward = (lambda s: time.sleep(0.02)), (lambda dx, dy, s: steps.append((dx > 0, s)))
td.T.update(redo_min_s=0.3, redo_every_s=0.3, reface_every_s=0.05)
td.CFG["mining"]["max_mine_s"] = 1.2
td._prev["mine_times"] = [0.1] * 5  # (a run whose rocks break fast: redo after redo_min_s)
try:
    assert td._mine(None, rock) == "gave_up"
    redo = [i for i in range(len(steps) - 1) if not steps[i][0] and steps[i + 1][0]]  # back, then in
    assert len(redo) >= 2, steps
finally:
    for n, f in saved.items():
        setattr(td, n, f)
    for k, v in saved_t.items():  # (a setting that wasn't there is taken out again)
        td.T.pop(k, None) if v is None else td.T.__setitem__(k, v)
    td.CFG["mining"]["max_mine_s"] = saved_max
print("swinging at a whole rock for too long: walks into it again")

# --- ore hunt: a yellow rock goes out of sight before its shell was seen breaking - its ores are
# still looked at (left half-mined here: nothing wanted on a blank screen), not 'rock gone'
saved = {n: getattr(td, n) for n in names + ("remember_left",)}
saved_t = {k: td.T.get(k) for k in ("mine", "gone_min_s", "gone_checks", "hunt_unseen_half_s", "hunt_look_s",
                                     "hunt_settle_s")}
td.press_into = lambda scr, t, px: (t, None, time.time())
td.grab, td.scan, td.stash_full = (lambda scr: (None, blank)), (lambda bgr: []), (lambda g: False)
td.mouse_down, td.mouse_up, td.set_keys = (lambda b: None), (lambda b: None), (lambda k: None)
td.log, td.snapshot, td.remember_mined = (lambda m: None), (lambda *a: None), (lambda *a, **k: None)
td.wait, td.remember_left = (lambda s: time.sleep(0.02)), (lambda r: None)
td.T.update(mine="ore_hunt", gone_min_s=0.1, gone_checks=3, hunt_unseen_half_s=0.1, hunt_look_s=0.2,
            hunt_settle_s=0.05)
try:
    assert td._mine(None, (1440, 900, 4000, 0, True)) == "half_left"
finally:
    for n, f in saved.items():
        setattr(td, n, f)
    for k, v in saved_t.items():  # (a setting that wasn't there is taken out again)
        td.T.pop(k, None) if v is None else td.T.__setitem__(k, v)
print("a yellow rock out of sight still gets its ore check")

# --- a sale through the inventory: what the tracker measured on the menu is not walking (sold, failed or paused)
look = np.full((1080, 1920, 3), (150, 190, 215), np.uint8)  # sand
td.TRACK, td.ZOOM["z"] = td.Tracker(None), 1.0  # (not started: scan only reads what grab() noted)
saved = td.TS.get("method"), td.TS.get("stash_fallback_walk"), td.sell_from_stash, td.stash_for_app
td.TS.update(method="stash", stash_fallback_walk=False)
td.stash_for_app = lambda scr: None
for sold in (True, False, td.Paused):
    td._prev.update(small="tracker", tr=(100.0, 50.0), tr_base=(100.0, 50.0), rocks=None)
    before = dict(td.WORLD)

    def menu(scr):
        td._prev["tr"] = (160.0, 990.0)
        if sold is td.Paused:
            raise td.Paused
        return sold
    td.sell_from_stash = menu
    try:
        assert td.sell(None) == sold
    except td.Paused:
        assert sold is td.Paused
    td.scan(look)
    assert td.WORLD == before, (sold, td.WORLD, before)
    td._prev["tr"] = (150.0, 990.0)  # and walking counts again from there
    td.scan(look)
    assert td.WORLD["x"] == before["x"] + 10.0, (sold, td.WORLD, before)
td.TS["method"], td.TS["stash_fallback_walk"], td.sell_from_stash, td.stash_for_app = saved
td.TRACK = None
print("a sale moves nothing: ok")

# a smooth grey rock right beside the character (inside the light glow) is seen too: it was left as a
# thin outline, so a tester's macro walked past the nearest moon rocks (2027-01-02)
ground = np.full((1250, 2000, 3), (78, 84, 90), np.uint8)
cv2.circle(ground, (1000, 631), 12, (20, 200, 20), -1)  # the character
cv2.circle(ground, (1110, 631), 30, (32, 36, 34), -1)   # 110 px beside it, with a faint grain
for r in range(4, 30, 8):
    cv2.circle(ground, (1110, 631), r, (56, 60, 58), 2)
found = td.find_rocks(ground)
assert len(found) == 1 and math.hypot(found[0][0] - 1110, found[0][1] - 631) < 15, found
print("a smooth grey rock close to the character is seen")

if not os.path.isdir(KO):
    sys.exit(f"no {KO} - the checks with pictures were skipped")

normal = [f for f in pics("*", "*", "full_*.jpg")]
inside = pics("screens", "inside_rock", "*.png")
stash = pics("screens", "stash_open", "*.jpg")
disc = pics("screens", "disconnected", "*.jpg")
assert len(normal) >= 10 and len(inside) == 11 and stash and disc, "known_ores is missing pictures"

# --- Roblox's 'Disconnected' message: the macro must stop there, and only there
for f in disc:
    assert td.disconnected(cv2.imread(f, 0)), f
for f in normal + inside + stash:
    assert not td.disconnected(cv2.cvtColor(full(f), cv2.COLOR_BGR2GRAY)), f
print(f"disconnected: {len(disc)} of {len(disc)} found, 0 of {len(normal + inside + stash)} other screens")

# --- inside a rock that spawned on us (it digs out) vs. a game window open (it must not click)
for f in inside:
    im = cv2.imread(f)
    want = not os.path.basename(f).startswith(("12", "13"))  # 12, 13: just before the spawn
    assert td.inside_rock(im) == want, f
    if want:
        assert not td.menu_open(im), f
for f in normal:
    assert not td.inside_rock(full(f)), f
for f in stash:
    im = full(f)
    assert not td.inside_rock(im) or td.menu_open(im), f  # looks 'inside' only with the window seen
for f in pics("screens", "on_boulder", "*.jpg"):  # standing ON a big dark-grey boulder (a tester, 2026-12-08)
    assert not td.inside_rock(full(f)), f
print("inside a rock / game window open: ok")

# --- the game's orange waypoint marker ('64m') is not a rock, wherever on screen it sits
marker = pics("screens", "waypoint_marker", "*.jpg")
assert marker
for f in marker:
    im = cv2.imread(f)
    glow = cv2.inRange(cv2.cvtColor(im, cv2.COLOR_BGR2HSV), (12, 150, 150), (16, 215, 255))
    n, _, st, cen = cv2.connectedComponentsWithStats(glow)
    i = 1 + int(np.argmax(st[1:, 4]))
    near = [r for r in td.find_rocks(im) if math.hypot(r[0] - cen[i][0], r[1] - cen[i][1]) < 0.05 * im.shape[1]]
    assert not near, (f, near)
print(f"waypoint marker: not a rock in {len(marker)} pictures")

# --- Ewalkerite on the zoomed close-ups: the two real ones, and nothing else
white_only = td.T.pop("hunt_ewalk_white_only", None)  # (the horn rule; white-only is checked below)
yes = pics("closeups", "ewalkerite", "*.jpg")
assert yes and all(td.ewalkerite_seen(cv2.imread(f)) for f in yes)
no = pics("closeups", "not_ewalkerite", "*.jpg")
bad = [f for f in no if td.ewalkerite_seen(cv2.imread(f))]
assert not bad, bad
for f in pics("merfarukite_by_colour", "*", "0*.jpg")[-8:]:  # Merfarukite blown up as if zoomed in
    for z in (2.0, 3.0):
        assert td.ewalkerite_seen(cv2.resize(cv2.imread(f), None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC)) is None, f
print(f"ewalkerite: {len(yes)} of {len(yes)} found, 0 of {len(no)} other close-ups, Merfarukite never")
# white only (Detailed Textures on): every real one by its white, and a plain rock isn't one
td.T["hunt_ewalk_white_only"] = True
assert all(td.ewalkerite_seen(cv2.imread(f)) for f in yes)
assert td.ewalkerite_seen(np.full((900, 1267, 3), (90, 95, 100), np.uint8)) is None
td.T.pop("hunt_ewalk_white_only")
if white_only is not None:
    td.T["hunt_ewalk_white_only"] = white_only
print("ewalkerite by its white alone: ok")


# --- which violet ore: each known rock's most violet frame, far and as a close-up
def most_violet(folder):
    best, bb = None, -1
    for f in sorted(glob.glob(os.path.join(folder, "0*.jpg"))):
        im = cv2.imread(f)
        b = td.violet_bands(cv2.cvtColor(im, cv2.COLOR_BGR2HSV))
        if sum(b.values()) > bb:
            best, bb, far = im, sum(b.values()), b
    return best, far


for ore, want in (("fireatackkite", "fireatackkite"), ("invertite", "other"),
                  ("merfarukite_by_colour", "merfarukite")):
    for folder in pics(ore, "*"):
        im, far = most_violet(folder)
        if ore == "merfarukite_by_colour" and td.violet_kind(far, 25) is None:
            continue  # too little showing from afar to say
        # (unsure counts as Aidaite on purpose: 2 of 4 of these, at 0.31 and 0.37)
        unsure = ore == "merfarukite_by_colour" and far["aidaite"] >= 0.25 * far["merfarukite"]
        assert td.violet_kind(far, 25) == ("aidaite" if unsure else want), (folder, far)
        if ore != "merfarukite_by_colour":
            big = cv2.resize(im, None, fx=2.3, fy=2.3, interpolation=cv2.INTER_CUBIC)
            big = cv2.copyMakeBorder(big, 0, max(0, 760 - big.shape[0]), 0, max(0, 1267 - big.shape[1]),
                                     cv2.BORDER_CONSTANT)
            kind, bands = td.closeup_kind(big, (big.shape[1] / 2, big.shape[0] / 2))
            assert kind == want, (folder, bands)
print("violet ore kinds: ok")


# after a reset, lining the camera up on the spawn's brick tiles never leaves it worse than it was,
# whatever the player's camera sensitivity and drag direction (a fixed 6 px a degree left a
# tester's camera turned far off; 62 of these 238 cases ended worse). Simulated camera: the tiles
# are square, so 90 degrees apart looks the same, and edges past 30 degrees can't be read.
def tiles_after(start, px_per_deg, drag_sign):
    cam = {"r": float(start)}

    def reading(_):
        w = (cam["r"] + 45) % 90 - 45
        return w if abs(w) <= 30 else None

    def drag(scr, dx, dy):
        cam["r"] -= drag_sign * dx / px_per_deg

    saved = td.grab, td.tile_angle, td.right_drag, td.wait, td.log
    td.grab, td.tile_angle, td.right_drag = (lambda s: (None, None)), reading, drag
    td.wait, td.log = (lambda *a: None), (lambda m: None)
    try:
        td.straighten_on_tiles(None)
    finally:
        td.grab, td.tile_angle, td.right_drag, td.wait, td.log = saved
    return cam["r"]


levelled = 0
for drag_sign in (1, -1):
    for px_per_deg in (2, 3, 4, 6, 9, 12, 20):
        for start in range(-40, 41, 5):
            end = tiles_after(start, px_per_deg, drag_sign)
            assert abs(end) <= 3.5 or abs(end - start) < 0.01, (drag_sign, px_per_deg, start, end)
            levelled += abs(end) <= 3.5
assert levelled >= 150, levelled
print("camera lined up on the tiles after a reset: ok")
# --- 'blocked' walk lines: how far we moved since the gap last shrank
slid = [(10.0, 0.0), (10.5, 40.0), (11.0, 40.0), (12.0, 40.0)]
assert td.screen_moved(slid, 10.6) == 0.0  # stood still after 10.5 s
assert td.screen_moved(slid, 10.0) == 40.0
assert td.screen_moved(slid, 99.0) == 0.0 and td.screen_moved([], 0.0) == 0.0
print("blocked walks: screen moved: ok")
# --- safety: never toward the boss arena, never off the field (every key press goes through this)
inf = float("inf")
td.ZOOM["z"], td._prev["selling"] = 1.0, False
td.SHED.update(x=None, y=None)
td.BRICK.update(dist=inf, dir=(0.0, 0.0))
td.WORLD.update(x=0.0, y=0.0)
td._prev["screen_w"] = 2880
td.DANGER.update(dist=400.0, dir=(1.0, 0.0))  # arena close on the right: back away left
assert td.safe_keys({"d"}) == {"a"}
td.DANGER.update(dist=700.0)  # in the keep-away zone: no step toward it, other keys pass
assert td.safe_keys({"d", "s"}) == {"s"}
td.DANGER.update(dist=600.0)
assert td.safe_keys({"d"}) == set()  # 600 px on a 2880-wide screen: keep away, no panic
td._prev["screen_w"] = 3840
assert td.safe_keys({"d"}) == {"a"}  # the same 600 px on a 4K screen is closer: back away
td._prev["screen_w"] = 2880
td.DANGER.update(dist=inf)
td.WORLD.update(x=-1300.0)  # 300 px past the left limit: no further left, step back in
assert td.safe_keys({"a"}) == {"d"}
td.WORLD.update(x=0.0)
print("safety keys: ok")
# --- the tracker thread: adds up how far the picture slid, whatever the pace of rock finding
def slid(im, dx, dy):
    return cv2.warpAffine(im, np.float32([[1, 0, dx], [0, 1, dy]]), im.shape[1::-1], borderMode=cv2.BORDER_REFLECT)


class FakeScr:
    mon = {"left": 0, "top": 0, "width": 800, "height": 500}

    def update_area(self):
        pass


field = cv2.cvtColor(full(normal[0]), cv2.COLOR_BGR2BGRA)
orange = np.zeros_like(field)
orange[:] = (0, 120, 255, 255)  # the camera right under an overhang
for name, steps in (("fast PC", [(9, 3)] * 30), ("slow PC", [(250, -90), (-180, 200), (300, 120)]),
                    ("creeping", [(1, 0)] * 40), ("standing still", [(0, 0)] * 20)):
    tr = td.Tracker(FakeScr())
    x = y = 0
    tr.step(field, 0.0)
    for i, (dx, dy) in enumerate(steps):
        x, y = x + dx, y + dy
        tr.step(slid(field, x, y), 0.1 * (i + 1))
    assert abs(tr.cum[0] - x) < 4 + 0.03 * abs(x) and abs(tr.cum[1] - y) < 4 + 0.03 * abs(y), (name, tr.cum, x, y)
# a close-up in the middle of a walk: the walking during it still counts (it was lost before)
tr = td.Tracker(FakeScr())
tr.step(field, 0.0)
tr.step(slid(field, 40, 0), 0.1)
for i in range(5):
    tr.step(orange, 0.2 + 0.1 * i)
tr.step(slid(field, 240, 60), 0.8)
assert abs(tr.cum[0] - 240) < 8 and abs(tr.cum[1] - 60) < 8, tr.cum
# ...but not across a zoom or camera jump, and not from a picture too old to compare with
tr.reset()
tr.step(slid(field, 500, 300), 0.9)
assert abs(tr.cum[0] - 240) < 8, tr.cum
tr.step(slid(field, 600, 300), 9.0)
assert abs(tr.cum[0] - 240) < 8, tr.cum

# scan() turns the tracker's numbers into our position: the difference between two looks
td.TRACK = td.Tracker(FakeScr())  # (not started: scan only reads what grab() noted)
td.ZOOM["z"] = 1.0
td._prev.update(small=None, tr=(100.0, 50.0), tr_base=None, rocks=None)
td.WORLD.update(x=0.0, y=0.0)
look = full(normal[0])
td.scan(look)
assert (td.WORLD["x"], td.WORLD["y"]) == (0.0, 0.0)  # the first look only sets the start
td._prev["tr"] = (130.0, 10.0)
td.scan(look)
assert (td.WORLD["x"], td.WORLD["y"]) == (-30.0, 40.0) and td._prev["shift"] == (30.0, -40.0)
td._prev["tr"] = None  # a look the tracker had no picture for: no step, nothing lost
td.scan(look)
td._prev["tr"] = (140.0, 10.0)
td.scan(look)
assert td.WORLD["x"] == -40.0
td._prev.update(small=None, tr=(900.0, 900.0))  # the view jumped (zoom): start again from here
td.scan(look)
assert td.WORLD["x"] == -40.0 and td.TRACK.drop_ref
td.TRACK = None
td.WORLD.update(x=0.0, y=0.0)
td._prev.update(small=None, rocks=None)

# the thread itself: pictures of this screen keep coming, and it survives being asked for one
import mss  # noqa: E402
with mss.MSS() as sct0:
    FakeScr.mon = dict(sct0.monitors[1])
front, td.fm.roblox_in_front = td.fm.roblox_in_front, lambda: True
live = td.Tracker(FakeScr())
live.start()
got = [live.get(2.0) for _ in range(5)]
td.fm.roblox_in_front = front
assert all(g is not None for g in got) and not live.dead, live.dead
assert got[-1][1] > got[0][1] and got[0][0].shape[2] == 4
assert live.danger_ok > 0  # it looked for the arena on its own pictures, without an error
print(f"tracker: steps add up at any pace, close-ups lose nothing, {live.n} live pictures ok")
print("all checks passed")
