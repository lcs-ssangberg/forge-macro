"""
Forge mining macro - TOP-DOWN mode.

Set the camera zoomed out and looking straight down, shift lock OFF. Your character stays in
the middle of the screen and W/A/S/D move it up/left/down/right on screen, so no camera
turning is needed.

Loop: find the nearest rock (an "island" in the plain ground) -> walk to it with WASD while
swinging -> stop when touching its edge -> keep swinging while leaning into it until it's
gone -> next rock. No sound needed (from this high up the game's sounds are too quiet).

    python forge_topdown.py          run (F6 start/pause, F8 quit); saves debug screenshots to
                                     %LOCALAPPDATA%\\ForgeMacro\\td_frames
    python forge_topdown.py --moon-only   mine only the grey Moon rocks (leave yellow ones alone)
    python forge_topdown.py --record-ores save close-ups of each yellow rock while it's mined
    python forge_topdown.py --label-ores  ore hunt that zooms in on EVERY yellow rock at half health,
                                     then finishes it: the pop-up names its ores (labelled pictures)
    python forge_topdown.py --test   show what it detects (writes topdown_debug.png), no inputs
    python forge_topdown.py --learn-break   learn the 'rock broke' sound (mine one rock by hand)
    python forge_topdown.py --label "note"  name this run in runs.csv (the stats of each run)

Settings: config.json, "topdown" section.
"""
import collections
import contextlib
import cProfile
import csv
import ctypes
import hashlib
import json
import math
import os
import sys
import threading
import time

import packages  # noqa: F401 - installs a missing package into this Python first
import cv2
import keyboard
import numpy as np

import forge_macro as fm
import rock_map
from forge_macro import (CFG, Ctl, Paused, key_down, key_up, log, mouse_down, mouse_up,
                         release_all, wait)

T = CFG["topdown"]
REF_W = 2000  # detection runs on the screen scaled to this width (settings are tuned for it)
BREAK_PROFILE = os.path.join(fm.HERE, "break_profile.npz")
BREAK_LISTENER = None  # hears the single 'rock broke' sound, if learned with --learn-break
PROF = {}  # seconds spent in each part of a look (main thread), for the [speed] line


@contextlib.contextmanager
def timed(name):
    """Adds the time spent inside to PROF[name] (also works as a decorator)."""
    t = time.perf_counter()
    try:
        yield
    finally:
        PROF[name] = PROF.get(name, 0.0) + time.perf_counter() - t


wait = timed("waiting")(wait)  # (sleeping between looks: in a look's time, not its busy part)


# --------------------------------------------------------------------------- break sound
def learn_break():
    """Record while YOU mine a rock until it breaks (camera at your top-down zoom). From up here
    the normal hits are too quiet, but the break sound comes through: it should be the loudest
    sound in the recording. Learn a level just under it."""
    lis = fm.HitListener()
    lis.start()
    lis.ready.wait(5)
    if lis.error:
        print(f"[sound] can't listen to game audio: {lis.error}")
        return
    done = threading.Event()
    fm.bind_key("f7", done.set)
    lis.raw = []
    print("[sound] Recording. In Roblox, mine a rock by hand until it BREAKS (one or two rocks is "
          "fine), then press F7.")
    done.wait()
    raw = np.concatenate(lis.raw) if lis.raw else np.zeros(1, np.float32)
    lis.stop_flag = True
    fm.save_wav(os.path.join(fm.HERE, "learn_break.wav"), [raw])
    make_break_profile(raw)


def make_break_profile(raw):
    levels = fm.clink_levels(raw)
    if len(levels) < 50:
        print("[sound] recording too short - try again")
        return
    step = fm.HOP / fm.SR
    peak_i = int(np.argmax(levels))
    peak = float(levels[peak_i])
    rest = levels.copy()
    rest[max(0, peak_i - int(0.4 / step)):peak_i + int(0.4 / step)] = -99  # everything but the break
    # if more than one rock broke, the other breaks are also loud: ignore the top few peaks
    background = float(np.percentile(rest[rest > -99], 99))
    # a third of the way up from the other sounds: breaks vary in loudness in-game, so stay
    # well under the learned one while still clearly above everything else
    threshold = background + T["break_threshold_frac"] * (peak - background)
    np.savez(BREAK_PROFILE, threshold=np.float64(threshold))
    print(f"[sound] saved break_profile.npz: break sound {peak:.2f}, other sounds up to "
          f"{background:.2f}, threshold {threshold:.2f} (also saved learn_break.wav)")
    if peak - background < 0.4:
        print("[sound] WARNING: the break is barely louder than everything else - turn Roblox "
              "music off / game volume up and try again")


def start_break_listener():
    if not os.path.exists(BREAK_PROFILE):
        print("[sound] no break_profile.npz - noticing broken rocks by sight only "
              "(teach it the break sound with: python forge_topdown.py --learn-break)")
        return None
    prof = dict(np.load(BREAK_PROFILE))
    lis = fm.HitListener(prof)
    lis.start()
    lis.ready.wait(5)
    if lis.error:
        print(f"[sound] can't listen to game audio ({lis.error}) - noticing broken rocks by sight only")
        return None
    print("[sound] listening for the rock-break sound")
    return lis


# --------------------------------------------------------------------------- detection
FIELD = {"on": True}  # are we standing on the rock field? (set by find_rocks)
SELF_SIZES = []  # recent measurements of the character's radius (2000-wide px)
SELF_RAW = []    # every raw measurement (used to match the zoom after selling)


def update_self_size(strong, px, py):
    """Measure our character's radius on screen from the strong-contrast blob where it stands
    (zoom changes it; the soft glow around it isn't strong-contrast, so it's left out). Uses the
    median of recent measurements, so a rock we're touching (which merges with the blob)
    doesn't blow it up."""
    n, lab = cv2.connectedComponents(strong)
    under = lab[max(0, py - 4):py + 5, max(0, px - 4):px + 5]
    ids, counts = np.unique(under[under > 0], return_counts=True)
    if len(ids):
        ys, xs = np.nonzero(lab == ids[np.argmax(counts)])
        if len(xs) < 40000:
            r = float(np.percentile(np.hypot(xs - px, ys - py), 95))
            SELF_RAW.append(r)
            del SELF_RAW[:-20]
            r = min(max(r, T["self_min_px"]), T["self_max_px"])
            # a sudden jump means a rock is touching us and merged into our blob: ignore it
            if not SELF_SIZES or r <= 1.4 * float(np.median(SELF_SIZES)):
                SELF_SIZES.append(r)
                del SELF_SIZES[:-9]
    if not SELF_SIZES:
        return T["self_px"]
    return float(np.median(SELF_SIZES)) + 4


@timed("rocks")
def find_rocks(bgr):
    """Rocks seen from above: islands of 'not ground' surrounded by the plain ground.
    Returns [(x, y, area, gap)] in screen pixels, nearest first. gap = how far the rock's
    nearest pixel is from the edge of the area ignored around the character (~0 = touching)."""
    H0, W0 = bgr.shape[:2]
    s = REF_W / W0
    f = cv2.resize(bgr, (REF_W, int(round(H0 * s))), interpolation=cv2.INTER_AREA)
    H, W = f.shape[:2]
    g = cv2.cvtColor(f, cv2.COLOR_BGR2GRAY).astype(np.float32)
    k = 9
    # colour strength, smoothed like the brightness: per pixel it's noisy, and in some lighting
    # a third of the plain floor failed the colour test, so the floor fell apart into holes and
    # the rocks merged with it
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    sat = cv2.blur(hsv[..., 1].astype(np.float32), (k, k))
    mean = cv2.blur(g, (k, k))
    std = cv2.sqrt(cv2.max(cv2.subtract(cv2.blur(cv2.multiply(g, g), (k, k)), cv2.multiply(mean, mean)), 0.0))

    # ground colour = what's around the character (it always stands on ground)
    px, py = int(T["player_xy"][0] * W), int(T["player_xy"][1] * H)
    ring = np.zeros((H, W), np.uint8)
    cv2.circle(ring, (px, py), int(0.13 * W), 1, int(0.02 * W))
    ring = ring.astype(bool)
    g_ground, s_ground = np.median(mean[ring]), np.median(sat[ring])
    # the rock field's ground is a dull grey-brown (colour strength ~35-41); anywhere else (e.g.
    # the orange buildings far to the right) is off the field: nothing to mine there
    FIELD["on"] = bool(s_ground <= T["field_max_sat"])
    if not FIELD["on"]:
        return []

    # near the character there's a light glow on the ground: there, judge ground by its smooth
    # texture only (not brightness), or a rock we're touching merges into the glow
    glow = np.zeros((H, W), np.uint8)
    cv2.circle(glow, (px, py), T["glow_zone_px"], 1, -1)
    # (cv2 compares: the same masks as numpy's, much faster on a whole frame)
    glow255 = glow * 255
    bright_ok = cv2.compare(cv2.absdiff(mean, float(g_ground)), T["ground_tol"], cv2.CMP_LT) | glow255
    sat_ok = cv2.compare(cv2.absdiff(sat, float(s_ground)), T["sat_tol"], cv2.CMP_LT) | glow255  # the glow is orange-tinted
    ground = (bright_ok & cv2.compare(std, T["ground_std"], cv2.CMP_LT) & sat_ok) // 255
    ground = cv2.morphologyEx(ground, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    # the yellow arrow (points to the boss) floats beside the character: treat it as ground
    # (cv2.inRange: the same as the numpy comparisons, ~4x faster - this runs on every frame)
    yellow = cv2.inRange(hsv, (15, 111, 161), (35, 255, 255)) > 0
    near_me = np.zeros((H, W), np.uint8)
    if T["arrow_at_feet"]:  # only needed if the game shows the yellow arrow at your feet
        cv2.circle(near_me, (px, py), T["arrow_zone_px"], 1, -1)
    # only SMALL yellow shapes near us are the arrow; an Eclipse rock's ball is much bigger and
    # must stay part of the rock (or the rock seems to 'shrink' as we walk up to it)
    yellow = (yellow & (near_me > 0)).astype(np.uint8)
    yn, ylab, ystats, _ = cv2.connectedComponentsWithStats(yellow)
    for i in range(1, yn):
        if ystats[i][4] > T["arrow_max_px"]:
            yellow[ylab == i] = 0
    yellow = cv2.dilate(yellow, np.ones((7, 7), np.uint8))
    ground[yellow > 0] = 1
    notg = cv2.morphologyEx(1 - ground, cv2.MORPH_CLOSE, np.ones((11, 11), np.uint8))
    # how big is our character on screen right now (depends on zoom)?
    strong = (((std > 22) | (np.abs(g - g_ground) > 45)) & (yellow == 0)).astype(np.uint8)
    strong = cv2.morphologyEx(strong, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    self_r = update_self_size(strong, px, py)
    # blank out our own character, so a rock we're standing against stays a separate island
    # (self_r includes the pickaxe, which reaches past the body: blank a bit less than that, and
    # measure 'touching' from the body, or we stop a body-width short of the rock)
    body_r = T["body_frac"] * self_r
    cv2.circle(notg, (px, py), int(T["blank_frac"] * self_r), 0, -1)
    er = T["erode_px"]
    before_cut = notg
    notg = cv2.erode(notg, np.ones((er, er), np.uint8))  # cut thin bridges to walls/pillars
    pre = {}  # shapes before the cut, worked out only if a small shape needs checking

    n, lab, stats, cent = cv2.connectedComponentsWithStats(notg)
    top, bottom = T["hud_top"] * H, T["hud_bottom"] * H
    # bright yellow/orange (the Eclipse rocks' ball), anywhere except right at our character
    ball = cv2.inRange(hsv, (8, T["ball_min_sat"] + 1, 141), (35, 255, 255)) // 255
    ball[near_me > 0] = 0
    # nothing yellow right at our own body counts: mining sparks, hit numbers, yellow ore drops
    cv2.circle(ball, (px, py), int(T["body_yellow_frac"] * self_r), 0, -1)
    # a real Eclipse ball is a small patch (~900 px here); big orange areas are walls/buildings
    # the seller's stall has orange lanterns: no 'balls' right at its pink roof
    hh = hsv[..., 0]
    pink = (cv2.inRange(hsv, (160, 51, 91), (255, 255, 255)) | cv2.inRange(hsv, (0, 51, 91), (6, 255, 255))) // 255
    roof = cv2.morphologyEx(pink, cv2.MORPH_OPEN, np.ones((9, 9), np.uint8))
    roof = cv2.dilate(roof, np.ones((T["roof_keepout_px"], T["roof_keepout_px"]), np.uint8))
    ball[roof > 0] = 0
    bn0, blab0, bst0, _ = cv2.connectedComponentsWithStats(ball)
    gray8 = g.astype(np.uint8)
    marks = []  # the game's orange waypoint marker ("64m"): not a rock, and never gets nearer
    for i in range(1, bn0):
        x, y, w, h, a = bst0[i]
        # (each shape is worked on inside its own box: same result, far less work than whole-screen masks)
        if a > T["ball_max_px"]:
            ball[y:y + h, x:x + w][blab0[y:y + h, x:x + w] == i] = 0
            continue
        # the marker's glow is a redder orange than an Eclipse ball: median hue 13-16 against 18+
        # on 610 real ones. Off the screen edge (in the corners, by the hotbar) it got taken for a
        # moon rock and walked at forever: 'blocked, moved 0px' (a tester, 2026-12-08)
        # (only big patches: specks at a real ball's rim are reddish too)
        if a >= T["ball_min_px"] and np.median(hh[y:y + h, x:x + w][blab0[y:y + h, x:x + w] == i]) < T.get("marker_max_hue", 16.5):
            ball[y:y + h, x:x + w][blab0[y:y + h, x:x + w] == i] = 0
            marks.append((x + w / 2, y + h / 2))
            continue
        # ...and it sits on the rock's near-black crystals; orange walls have no such dark base
        R = max(w, h)
        win = gray8[max(0, y - R):y + h + R, max(0, x - R):x + w + R]
        if (win < 55).sum() < T["ball_dark_ratio"] * a:
            ball[y:y + h, x:x + w][blab0[y:y + h, x:x + w] == i] = 0

    def judge(x, y, w, h, a, cx, cy, mask):
        """A rock, as (x, y, area, gap, eclipse) in screen px - or None. mask = the shape's pixels
        inside its own box (x, y, w, h)."""
        if x <= 2 or y <= top or x + w >= W - 2 or y + h >= bottom:
            return None  # touches the screen edge / HUD: a wall, sand, a building...
        if cx < T["hud_side"] * W or cx > (1 - T["hud_side"]) * W:
            return None  # the left/right edge strip: where the waypoint marker (boss) sits
        if (not (T["min_area"] <= a <= T["max_area"]) or max(w, h) > T["max_side"]
                or min(w, h) < T["min_side"]):
            return None
        if std[y:y + h, x:x + w][mask].mean() < T["min_contrast"]:
            return None  # plain ground speckle, rocks are high-contrast
        ys, xs = np.nonzero(mask)
        xs, ys = xs + x, ys + y
        nearest = float(np.sqrt(((xs - px) ** 2 + (ys - py) ** 2).min()))
        if math.hypot(cx - px, cy - py) < self_r + 8 and a < T["min_area"] * 2:
            return None  # small leftover bits of our own character just outside the ignored area
        gap_px = max(0.0, nearest - body_r - er / 2) / s  # the erosion shrank it a bit
        # yellow Eclipse rock? (its glowing yellow/orange ball sits on top of it)
        x0, y0 = max(0, x - 12), max(0, y - 12)
        yellow_here = int(ball[y0:y + h + 12, x0:x + w + 12].sum())
        eclipse = yellow_here >= T["eclipse_yellow_px"]
        return (cx / s, cy / s, a / s / s, gap_px, eclipse)

    out = []
    rejected = np.zeros(n, bool)
    for i in range(1, n):
        x, y, w, h, a = stats[i]
        mask = lab[y:y + h, x:x + w] == i
        r = judge(x, y, w, h, a, cent[i][0], cent[i][1], mask)
        if r and a < T.get("sliver_max_px", 700):
            # a small shape that was part of something huge before the thin-bridge cut is a
            # sliver off a terrain boulder's or a wall's edge (once mined for 45 s), not a rock
            if not pre:
                _, pre["lab"], pre["st"], _ = cv2.connectedComponentsWithStats(before_cut)
            ys, xs = np.nonzero(mask)
            if pre["st"][pre["lab"][y + ys[0], x + xs[0]]][4] > T.get("sliver_parent_px", 20000):
                r = None
        if r:
            out.append(r)
        else:
            rejected[i] = a > T["min_area"]
    # a rock right against a pillar/wall can be joined to it by a thin strip and get thrown out
    # with it: cut thin strips off those shapes (only) and look again for rock-sized pieces
    k = T.get("split_neck_px", 15)
    rej = np.nonzero(rejected)[0]
    if len(rej):
        # only the part of the screen those shapes cover (plus a margin, so the result is the same)
        bx0 = max(0, int(stats[rej, 0].min()) - k)
        by0 = max(0, int(stats[rej, 1].min()) - k)
        bx1 = min(W, int((stats[rej, 0] + stats[rej, 2]).max()) + k)
        by1 = min(H, int((stats[rej, 1] + stats[rej, 3]).max()) + k)
        big = rejected[lab[by0:by1, bx0:bx1]].astype(np.uint8)
        opened = cv2.morphologyEx(big, cv2.MORPH_OPEN,
                                  cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        n2, lab2, st2, ce2 = cv2.connectedComponentsWithStats(opened)
        for i in range(1, n2):
            lx, ly, w, h, a = st2[i]
            m2 = lab2[ly:ly + h, lx:lx + w] == i
            x, y = lx + bx0, ly + by0  # back to whole-screen pixels
            if sat[y:y + h, x:x + w][m2].mean() > T.get("split_max_sat", 110):
                continue  # too colourful for a grey rock: the brown pillar's base, a wall...
            r = judge(x, y, w, h, a, ce2[i][0] + bx0, ce2[i][1] + by0, m2)
            if r and not any(math.hypot(r[0] - q[0], r[1] - q[1]) < T["ball_merge_px"] / s
                             for q in out):
                out.append(r)
    # Eclipse rocks also by their big yellow-orange ball alone: next to walls the ground is
    # patchy and the rock can merge into the wall's shape and be thrown out with it
    bn, blab, bstats, bcent = cv2.connectedComponentsWithStats(ball)
    for i in range(1, bn):
        x, y, w, h, a = bstats[i]
        if a < T["ball_min_px"] or y <= top or y + h >= bottom:
            continue
        bx, by = bcent[i]
        if bx < T["hud_side"] * W or bx > (1 - T["hud_side"]) * W:
            continue  # the orange waypoint marker at the screen edge
        if any(math.hypot(bx - r[0] * s, by - r[1] * s) < T["ball_merge_px"] for r in out):
            continue  # already found as a rock
        ys, xs = np.nonzero(blab[y:y + h, x:x + w] == i)
        xs, ys = xs + x, ys + y
        nearest = float(np.sqrt(((xs - px) ** 2 + (ys - py) ** 2).min()))
        gap_px = max(0.0, nearest - body_r) / s
        out.append((bx / s, by / s, 3.0 * a / s / s, gap_px, True))
    # the potion stands (and their E pop-ups) stand right against the seller's pink roof: nothing
    # that close to the roof on screen is a rock. Judged from the roof as seen in THIS frame, so
    # it works even when our idea of where we are has drifted, and also while mining.
    # Not roof: our own character (red gear / red glow is the same pink-red) and the HUD bands
    # (the red area title at the top, the health bar at the bottom) - otherwise every rock we
    # walk up to vanishes the moment we get close to it
    roof_src = None
    if out:
        roof_src = pink.copy()
        roof_src[:int(top)] = 0
        roof_src[int(bottom):] = 0
        cv2.circle(roof_src, (px, py), int(T.get("stand_ignore_self", 3.5) * self_r), 0, -1)
    roof_raw = cv2.morphologyEx(roof_src, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8)) if out else None
    rn, rlab, rst, _ = cv2.connectedComponentsWithStats(roof_raw) if out else (0, None, None, None)
    big_roof = [i for i in range(1, rn) if rst[i][4] >= T.get("stand_roof_min_px", 2500)]
    if big_roof:
        keep = T.get("stand_keepout_px", 110)
        R = int(keep * 1.2) + 2  # roof farther than this (in x or y) is always past 'keep'

        def roof_dist(r):
            """Distance from the rock's centre to the nearest big pink roof (same measure as a
            whole-screen distance map, worked out only in a window around the rock)."""
            cx, cy = min(W - 1, int(r[0] * s)), min(H - 1, int(r[1] * s))
            x0, y0 = max(0, cx - R), max(0, cy - R)
            win = np.isin(rlab[y0:cy + R + 1, x0:cx + R + 1], big_roof)
            if not win.any():
                return float("inf")
            d = cv2.distanceTransform((~win).astype(np.uint8), cv2.DIST_L2, 3)
            return float(d[cy - y0, cx - x0])
        out = [r for r in out if roof_dist(r) >= keep]
    # the marker's grey diamond can still pass as a grey rock on its own
    out = [r for r in out if not any(math.hypot(r[0] * s - mx, r[1] * s - my) < T["ball_merge_px"] for mx, my in marks)]
    out.sort(key=lambda r: r[3])
    return out


MINED = []  # spots of rocks we just mined, [x, y, expires]: their leftover base is ignored
_prev = {"rocks": None, "shift": (0.0, 0.0)}
WORLD = {"x": 0.0, "y": 0.0}  # where we are relative to home (where F6 was pressed), screen px
# How far zoomed in we are compared with the normal mining zoom (character size now / before).
# WORLD and SHED are always kept in NORMAL-zoom screen px: anything seen on screen while zoomed
# in is divided by this, and distances like 'stay this far from the arena' are multiplied by it.
ZOOM = {"z": 1.0}


def set_zoom(z, shape=None):
    """The camera zoom just changed: z = how many times bigger things look than at normal zoom.
    Remembered mined spots (screen px) are scaled around the character to match, and the
    frame-to-frame tracking starts afresh (the view jumped - that's not walking)."""
    old = ZOOM["z"]
    ZOOM["z"] = float(z)
    if shape is not None and old > 0:
        px, py = player_px(shape)
        f = ZOOM["z"] / old
        for m in MINED:
            m[0] = px + (m[0] - px) * f
            m[1] = py + (m[1] - py) * f
    if ZOOM["z"] != old:
        # the character's size changed: measure it again. Not for the same zoom (after every
        # close-up): the first new reading, inside the rock we mine, then had no check and the
        # list read ~3x - 'zoom changed' at 04:49, 2026-12-08
        SELF_SIZES.clear()
    _prev.update(rocks=None, small=None, shift=(0.0, 0.0), last_shift=(0.0, 0.0))


def reset_home():
    WORLD["x"] = WORLD["y"] = 0.0
    SHED["x"] = SHED["y"] = None  # the stall's place is measured afresh from this home
    MINED.clear()
    _prev.update(rocks=None, shift=(0.0, 0.0), last_shift=(0.0, 0.0), small=None,
                 last_move=time.time())
    _prev.pop("home_blocked", None)
    _prev.pop("home_unsure", None)
    log("[home] home set here")


def from_home(r, P):
    """How far rock r (on screen, with the character at P) is from home."""
    hx, hy = home_point()
    return math.hypot(WORLD["x"] + r[0] - P[0] - hx, WORLD["y"] + r[1] - P[1] - hy)


def wanted(r):
    """Does the mining mode want this kind of rock? 'all' (default): every rock, yellow Eclipse
    rocks first. 'moon_only': only the grey Moon rocks - yellow ones are left alone completely,
    for you to mine yourself (set with "mine" in config.json or the --moon-only switch)."""
    return not (r[4] and T.get("mine", "all") == "moon_only")


def allowed_rock(r, P):
    """May we go for this rock? Within the leash of home, not near the boss arena, not past the
    left-of-home limit. (One rule, used both for picking and for 'is there anything to mine'.)"""
    if not wanted(r):
        return False
    if not map_allows(r):
        return False
    # home not trusted (just moved away from the arena): any rock in view that's safely away
    # from the arena will do - mining it is what sets the new home
    rb = stall_box("rock_box")
    if rb is not None:
        # the stall is known: the rock field is a fixed box next to it - only rocks inside it
        # (nothing past the stall, nothing out by the boss arena)
        wx = WORLD["x"] + (r[0] - P[0]) / ZOOM["z"]
        wy = WORLD["y"] + (r[1] - P[1]) / ZOOM["z"]
        return (rb[0] <= wx <= rb[2] and rb[1] <= wy <= rb[3]
                and danger_at(r[0], r[1]) > safe_px("arena_keep_px")
                and not near_stall(r, P))
    unsure = _prev.get("home_unsure")
    return ((unsure or from_home(r, P) <= T["leash_px"])
            and danger_at(r[0], r[1]) > safe_px("arena_keep_px")
            and (unsure or inside_bounds(WORLD["x"] + (r[0] - P[0]) / ZOOM["z"],
                                         WORLD["y"] + (r[1] - P[1]) / ZOOM["z"]))
            and not near_stall(r, P))


def stall_seen(door, P):
    """The stall's door is at screen point `door` (we're at P). The stall never moves, so it's
    a landmark: the first sighting after F6 notes where it is compared with home; every later
    sighting corrects OUR position from it - so small tracking errors can't add up into
    'home' drifting somewhere random."""
    # the roof is high up: seen from the camera above us it looks pushed outward from the screen
    # centre (~15% at normal zoom), so its door estimate is too far out - pull it back in
    par = 1.0 + T.get("roof_parallax", 0.15)
    ox, oy = (door[0] - P[0]) / par / ZOOM["z"], (door[1] - P[1]) / par / ZOOM["z"]
    if SHED["x"] is None:
        SHED["x"], SHED["y"] = WORLD["x"] + ox, WORLD["y"] + oy
        log(f"[home] seller's stall noted as a landmark ({SHED['x']:.0f}, {SHED['y']:.0f} from home)")
        return
    fx, fy = SHED["x"] - ox, SHED["y"] - oy  # where we must be, judging by the stall
    off = math.hypot(fx - WORLD["x"], fy - WORLD["y"])
    if off > T.get("landmark_max_fix_px", 450):
        # far too different. One such sighting is more likely something else pink read as the
        # stall (a 2200px 'correction' once sent us toward the boss arena) - but if several
        # sightings in a row agree, it's real drift: re-sync to them (else drift past the
        # limit could never be fixed again, and we wander off)
        now = time.time()
        map_log("bigfix", f"{WORLD['x'] - SHED['x']:.0f},{WORLD['y'] - SHED['y']:.0f},"
                          f"{fx - WORLD['x']:.0f}:{fy - WORLD['y']:.0f}")
        # the error itself (not our position - we keep walking between sightings)
        big = ([b for b in _prev.get("big_fix", []) if now - b[2] < T.get("landmark_agree_s", 60)]
               + [(fx - WORLD["x"], fy - WORLD["y"], now)])
        _prev["big_fix"] = big[-6:]
        need = T.get("landmark_agree", 3)
        last = big[-need:]
        if len(last) >= need:
            mx = sum(b[0] for b in last) / need
            my = sum(b[1] for b in last) / need
            if all(math.hypot(b[0] - mx, b[1] - my) < 150 for b in last):
                log(f"[home] {need} stall sightings agree we're {off:.0f}px off - re-syncing position")
                WORLD["x"] += mx
                WORLD["y"] += my
                _prev["big_fix"] = []
        return
    _prev["big_fix"] = []
    map_log("fix", f"{WORLD['x'] - SHED['x']:.0f},{WORLD['y'] - SHED['y']:.0f},{fx - WORLD['x']:.0f}:{fy - WORLD['y']:.0f}")
    k = T.get("landmark_blend", 0.5)  # smooth it a bit (the door spot jitters a little)
    WORLD["x"] += (fx - WORLD["x"]) * k
    WORLD["y"] += (fy - WORLD["y"]) * k
    if off > 150 and time.time() - _prev.get("fix_log", 0) > 10:
        _prev["fix_log"] = time.time()
        log(f"[home] position corrected by {off:.0f}px using the stall")


def near_stall(r, P):
    """Is this 'rock' really one of the potion stands (or their E pop-ups) in front of the
    seller's stall? Nothing near the stall's front is ever mined."""
    if SHED["x"] is None:
        return False
    wx = WORLD["x"] + (r[0] - P[0]) / ZOOM["z"]
    wy = WORLD["y"] + (r[1] - P[1]) / ZOOM["z"]
    return math.hypot(wx - SHED["x"], wy - SHED["y"]) < T.get("stall_keepout_px", 350)


_MAP = {"f": None, "t": 0.0}


def map_log(kind, data):
    """Rock-map data (map_log in config.json): where every rock is seen, relative to the
    seller's stall (it never moves, unlike 'home', which can be reset), so the fixed spawn spots
    can be worked out afterwards; plus each stall-based position fix (= how far the tracking had
    drifted). One CSV per run in rock_map/. Never stops the mining."""
    if not T.get("map_log", True) or _MAP["f"] is False:
        return
    try:
        if _MAP["f"] is None:
            d = os.path.join(DATA_DIR, "rock_map")
            os.makedirs(d, exist_ok=True)
            _MAP["f"] = open(os.path.join(d, time.strftime("%Y-%m-%d_%H-%M-%S") + ".csv"), "a",
                             encoding="utf-8", newline="\n")
            _MAP["f"].write("time,kind,x,y,data\n")
        _MAP["f"].write(f"{time.time():.2f},{kind},{data}\n")
        _MAP["f"].flush()
    except Exception as ex:  # (a full disk etc.) - stop logging the map, keep mining
        _MAP["f"] = False
        log(f"[map] couldn't write the rock-map file: {ex} - not logging it any more")


@timed("map")
def map_log_rocks(rocks, P, W):
    """About once a second: our place and every rock in view, in normal-zoom px from the stall."""
    if SHED["x"] is None or ZOOM["z"] != 1.0 or time.time() - _MAP["t"] < T.get("map_log_every_s", 1.0):
        return
    _MAP["t"] = time.time()
    if time.time() - _MAP.get("self_t", 0) > 60 and SELF_SIZES:
        # a second ruler (if no sale happens in the run): our character's size on screen
        _MAP["self_t"] = time.time()
        map_log("self", f"0,0,{float(np.median(SELF_SIZES)) * W / REF_W:.1f}")
    me = (WORLD["x"] - SHED["x"], WORLD["y"] - SHED["y"])
    rs = ";".join(f"{me[0] + r[0] - P[0]:.0f}:{me[1] + r[1] - P[1]:.0f}:{r[2]:.0f}:{int(bool(r[4]))}"
                  for r in rocks)
    map_log("rocks", f"{me[0]:.0f},{me[1]:.0f},{rs}")


def stall_ground(door, P):
    """The door's spot on the ground: the roof is high up, so seen from the camera above us it
    looks pushed out from the screen centre - pull it back in (same as stall_seen)."""
    par = 1.0 + T.get("roof_parallax", 0.15)
    return P[0] + (door[0] - P[0]) / par, P[1] + (door[1] - P[1]) / par


def map_log_from_stall(rocks, door, P, W):
    """Rocks measured straight from the stall's door in the SAME picture (no walking drift at
    all), in map units: 2000-wide px at normal zoom. These make the spot map (--build-map)."""
    if ZOOM["z"] != 1.0 or not rocks:
        return
    g = stall_ground(door, P)
    u = REF_W / W
    rs = ";".join(f"{(r[0] - g[0]) * u:.0f}:{(r[1] - g[1]) * u:.0f}:{r[2] * u * u:.0f}:{int(bool(r[4]))}"
                  for r in rocks)
    me = f"{(P[0] - g[0]) * u:.0f},{(P[1] - g[1]) * u:.0f}"
    geo = _shed_geo.get("last")
    if geo is None:
        return
    # the ruler for the zoom: the roof's width (the character's measured size jumps when it
    # touches a rock, which once halved a whole survey); and which way the roof points: the
    # camera's turn differs a little after each sale, and a rock 1000px away moves ~17px per
    # degree - the map builder turns every look back by this
    ang = math.degrees(math.atan2(geo["out"][1], geo["out"][0]))
    map_log("srocks2", f"{me},{geo['width'] * u:.1f};{ang:.1f}|{rs}")


# --- the rock-spot map (rock_map.py, rock_spots.json): where rocks can spawn, from the stall
MAPS = {"m": None, "ang": None, "fix_t": 0.0, "scr": None, "scale": 1.0, "left": {}}


def map_load():
    if not T.get("use_map", True):
        return
    try:  # rebuilt from everything logged so far: the map grows with every run
        rock_map.build(os.path.join(DATA_DIR, "rock_map"), log=log)
    except Exception as ex:  # (never stops the mining: the last good map is used)
        log(f"[map] couldn't rebuild the rock-spot map: {ex}")
    MAPS["m"] = rock_map.load()
    if MAPS["m"]:
        log(f"[map] {'the starter map (this PC has fewer spots so far)' if MAPS['m'].get('starter') else 'rock-spot map'}"
            f" loaded: {len(MAPS['m']['xy'])} spots "
            f"(built {MAPS['m'].get('built', '?')} from {MAPS['m'].get('looks', '?')} looks)")


def map_trusted():
    """Is our place pinned down well enough to judge rocks by the map? Only right after the map
    was matched to map_pin_rocks+ rocks in view (then the spots are fitted to the very rocks on
    screen). 'Within 20s of a stall sighting' wasn't enough: the place drifted 260px in that time
    and real rocks were ignored as 'off every spot'."""
    return MAPS["scr"] is not None and time.time() - MAPS["fix_t"] < T.get("map_trust_s", 1.5)


@timed("map")
def map_update(rocks, P, W):
    """Once a frame: where every spot is on screen now (MAPS['scr']), and - when at least
    map_fix_min_rocks full-size rocks in view sit on spots after one small shift - correct our
    place by it. That keeps the place right between stall sightings."""
    m = MAPS["m"]
    MAPS["scr"] = None
    if m is None or SHED["x"] is None or MAPS["ang"] is None or not MAPS.get("roof_w") or ZOOM["z"] != 1.0:
        return
    u = REF_W / W
    # screen px per map unit: map units are 2000-wide px at the map's zoom; the roof only tells
    # us when the zoom is clearly different (it varies ~10% with where we stand)
    scale = rock_map.zoom_ratio(MAPS["roof_w"], m["unit_roof_px"]) / u
    turn = rock_map.wrap180(MAPS["ang"] - m["ref_angle"])
    z = ZOOM["z"]
    me_map = rock_map.to_map(m, [((WORLD["x"] - SHED["x"]) * z, (WORLD["y"] - SHED["y"]) * z)], scale, turn)[0]
    scr = rock_map.to_screen(m, me_map, P, scale, turn)
    any_scr = rock_map.any_to_screen(m, me_map, P, scale, turn)
    MAPS.update(scr=scr, any_scr=any_scr, scale=scale, me_map=me_map, turn=turn, P=P)
    # only rocks in parts of the field the map has seen well: one from a part it hasn't seen
    # got matched to the nearest known spot and pulled our place 240px the wrong way
    big = [r for r in rocks if r[2] >= T.get("map_min_area", 1000) * scale ** 2 and not near_stall(r, P)
           and map_seen(r)]
    if len(big) < T.get("map_fix_min_rocks", 3):
        return
    shift, n, tot = rock_map.match(scr, [(r[0], r[1]) for r in big],
                                   T.get("map_max_shift", 350) * scale, T.get("map_tol", 35) * scale)
    if n < T.get("map_fix_min_rocks", 3) or n < 0.7 * tot:
        return
    if np.hypot(*shift) > T.get("map_far_shift", 120) * scale and n < T.get("map_far_min_rocks", 4):
        return  # a big jump from only 3 rocks could be the pattern locking on one spot over
    if n >= 0.8 * tot and time.time() - _MAP.get("m_t", 0) > T.get("map_log_every_s", 1.0):
        # this picture's place is pinned down by its own rocks: log every rock in it in map units,
        # so the map can grow past where the stall is in view (the far end of the field)
        _MAP["m_t"] = time.time()
        me_true = me_map + rock_map.to_map(m, [shift], scale, turn)[0]
        rel = rock_map.to_map(m, [(r[0] - P[0], r[1] - P[1]) for r in rocks], scale, turn) + me_true
        rs = ";".join(f"{x:.0f}:{y:.0f}:{r[2] / scale ** 2:.0f}:{int(bool(r[4]))}" for (x, y), r in zip(rel, rocks))
        map_log("mrocks", f"{me_true[0]:.0f},{me_true[1]:.0f},{m['unit_roof_px']};{m['ref_angle']}|{rs}")
    # the rocks show up shifted from where the map says: we're somewhere else by that much
    k = T.get("map_blend", 0.5)
    WORLD["x"] += shift[0] * k / z
    WORLD["y"] += shift[1] * k / z
    # this frame's spots: fitted to its own rocks (our remembered place moves only part way,
    # to smooth out one-frame jitter, but this picture is pinned by the full shift)
    MAPS["scr"] = scr - shift
    MAPS["any_scr"] = any_scr - shift
    MAPS["me_map"] = me_map + rock_map.to_map(m, [shift], scale, turn)[0]
    if n >= T.get("map_pin_rocks", 4):
        MAPS["fix_t"] = time.time()
    off = float(np.hypot(*shift))
    if off > 4:
        map_log("mapfix", f"{WORLD['x'] - SHED['x']:.0f},{WORLD['y'] - SHED['y']:.0f},"
                          f"{shift[0] / z:.0f}:{shift[1] / z:.0f}:{n}:{tot}")
    if off > 120 and time.time() - _prev.get("mapfix_log", 0) > 10:
        _prev["mapfix_log"] = time.time()
        log(f"[map] position corrected by {off:.0f}px from {n} rocks on their spots")


def map_seen(r):
    """Has the map looked at this rock's part of the field often enough to judge it?"""
    if MAPS["scr"] is None:
        return False
    xy = MAPS["me_map"] + rock_map.to_map(MAPS["m"], [(r[0] - MAPS["P"][0], r[1] - MAPS["P"][1])],
                                          MAPS["scale"], MAPS["turn"])[0]
    return rock_map.seen_count(MAPS["m"], xy) >= T.get("map_min_seen", 20)


def map_spot(r):
    """(spot index, how far the rock is from it in map units) - or (None, None) without a map."""
    if MAPS["scr"] is None:
        return None, None
    i, d = rock_map.nearest(MAPS["scr"], (r[0], r[1]))
    return i, d / MAPS["scale"]


def map_allows(r):
    """False for a 'rock' the map says can't be one (off every spot) or that sits on a spot we
    left half-mined a moment ago. Only while our place is trusted; else everything goes."""
    if not map_trusted():
        return True
    i, d = map_spot(r)
    if i is None:
        return True
    if d > T.get("map_off_spot", 100):
        if not T.get("map_ignore_off_spot", False):
            # off by default: every 'off every spot' rock looked at (5, 2026-12-07/08) was a real
            # rock - 2 of them yellow. The spots sit 50-100px from the rocks at the screen's edges
            return True
        # in a part of the field the map hasn't seen well? It may have spots the map doesn't
        # know about: no opinion
        if not map_seen(r):
            return True
        # near a place where a rock has been seen a few times (a rarer spot that didn't make the
        # map)? Then it's a rock too
        da = rock_map.nearest(MAPS["any_scr"], (r[0], r[1]))[1] / MAPS["scale"]
        if da <= T.get("map_off_spot", 100):
            return True
        if time.time() - _prev.get("offspot_log", 0) > 30:
            _prev["offspot_log"] = time.time()
            log(f"[map] ignoring a 'rock' that isn't on any rock spot ({da:.0f} from the nearest)")
            map_snapshot(r, f"off every spot ({da:.0f})")
        return False
    if MAPS["left"].get(i, 0) > time.time():
        return False  # left half-mined: healing, tried again later
    return True


def map_snapshot(r, note):
    """A picture of what the map just decided about (the 'rock' circled red, the map's spots in
    yellow), so wrong calls can be checked. Keeps the newest 40."""
    bgr = MAPS.get("frame")
    if bgr is None or MAPS["scr"] is None:
        return
    try:
        img = bgr.copy()
        s = MAPS["scale"]
        for x, y in MAPS["scr"]:
            cv2.circle(img, (int(x), int(y)), int(40 * s), (0, 255, 255), 3)
        cv2.circle(img, (int(r[0]), int(r[1])), int(55 * s), (0, 0, 255), 5)
        cv2.putText(img, note, (40, 160), cv2.FONT_HERSHEY_SIMPLEX, 1.6, (0, 0, 255), 4)
        d = os.path.join(DATA_DIR, "map_shots")
        os.makedirs(d, exist_ok=True)
        cv2.imwrite(os.path.join(d, time.strftime("%Y-%m-%d_%H-%M-%S") + ".jpg"),
                    cv2.resize(img, None, fx=0.5, fy=0.5), [cv2.IMWRITE_JPEG_QUALITY, 80])
        keep_newest(d, 40)
    except (OSError, cv2.error):
        pass


def map_unseen_spot(shape, P):
    """The nearest rock spot that's out of view (screen point), not left half-mined a moment ago
    and inside the rock field box - or None (no map, place not trusted, all in view)."""
    if not map_trusted():
        return None
    H, W = shape[:2]
    now = time.time()
    best = None
    for i, (x, y) in enumerate(MAPS["scr"]):
        inside = 0.12 * W < x < 0.88 * W and T["hud_top"] * H < y < T["hud_bottom"] * H
        if inside or MAPS["left"].get(i, 0) > now:
            continue
        if not allowed_rock((x, y, 1e9, 0.0, False), P):
            continue  # outside the rock field / by the arena / by the stall
        d = math.hypot(x - P[0], y - P[1])
        if best is None or d < best[0]:
            best = (d, (x, y))
    return best[1] if best else None


def map_remember_left(r, secs):
    i, d = map_spot(r)
    if i is not None and map_trusted() and d <= T.get("map_off_spot", 100):
        MAPS["left"][i] = time.time() + secs


def camera_closeup(small_bgr):
    """True when the camera has jumped in close (under an overhang: a pillar, the stall's eaves).
    The picture is then nearly all one strongly coloured surface. Normal top-down pictures have a
    median saturation of 41-79 (348 checked); the close-up under a pillar had 253."""
    s = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2HSV)[..., 1]
    return float(np.median(s)) > T.get("closeup_sat", 150)


def inside_rock(bgr):
    """True when we're standing INSIDE a rock (one spawned right where we stood): the camera then
    sits right on top of the character, and its black head fills the middle of the screen. Share
    of a circle around the character (100 px on a 2000-wide screen) that's dark (brightness under
    55): 0.55-0.88 on the 9 frames of the first time (2026-12-06 15:16), at most 0.10 on normal
    screens and on top of the big dark-grey boulders. (Under 75 was the line before: a boulder's top
    is ~70, so a tester standing on one read as inside a rock - no rocks seen, no steps measured,
    every walk 'blocked' after 0px, 2026-12-08.) A boulder in shade is darker still: see the
    texture check below."""
    H, W = bgr.shape[:2]
    R = max(4, int(T.get("inside_rock_r", 100) * W / 2000))
    px, py = int(T["player_xy"][0] * W), int(T["player_xy"][1] * H)
    if py - R < 0 or px - R < 0 or py + R > H or px + R > W:
        return False
    patch = cv2.resize(bgr[py - R:py + R + 1, px - R:px + R + 1], (201, 201), interpolation=cv2.INTER_AREA)
    yy, xx = np.ogrid[-100:101, -100:101]
    disk = xx * xx + yy * yy <= 100 * 100
    dark = disk & (patch.max(axis=2) < T.get("inside_rock_v", 55))
    if dark.sum() < T.get("inside_rock_dark", 0.4) * disk.sum():
        return False
    # the head is smooth (median Laplacian 0.0-0.2, also after Send logs' shrink + JPEG); the top
    # of a boulder in shade is as dark but rough stone (1.5-2.4) - a tester stood on one, 2026-12-08
    g = cv2.GaussianBlur(cv2.cvtColor(patch, cv2.COLOR_BGR2GRAY).astype(np.float32), (3, 3), 0)
    return float(np.median(np.abs(cv2.Laplacian(g, cv2.CV_32F))[dark])) < T.get("inside_rock_rough", 0.8)


_MENU_X = {}


def menu_open(bgr):
    """A game window (the stash, the shop...) is open: its close X is on screen. Its dark panel in
    the middle of the screen reads like our character's head seen from right on top (inside a
    rock) - and digging out swings, i.e. clicks, into the window. Only looked for when needed."""
    if "find" not in _MENU_X:
        _MENU_X["find"] = fm.template_finder(TS["stash"]["close"]) if TS.get("stash", {}).get("close") else None
    if _MENU_X["find"] is None:
        return False
    return bool(_MENU_X["find"](cv2.cvtColor(bgr, cv2.COLOR_BGR2GRAY)))


_DISC = {}


@timed("disconnect check")
def disconnected(gray):
    """Roblox's 'Disconnected' message (kicked, or the account started on another device). Its
    blurred dark screen reads as standing inside a rock: digging out would swing at its Leave /
    Reconnect buttons, and the watchdog's reset would press Enter on them."""
    if "find" not in _DISC:
        _DISC["find"] = fm.template_finder(T.get("disconnected", {
            "templates": "templates/disconnected*.png", "region": [0.3, 0.2, 0.7, 0.6],
            "threshold": 0.8, "scales": [0.85, 0.92, 1.0, 1.08, 1.16]}))
    return bool(_DISC["find"](gray))


def dig_out(scr):
    """Stuck inside a rock that spawned on us: walking doesn't get out, and nothing on screen can be
    trusted (the camera sits right on us - the first time the 'arena' and the brick floor showed
    up in the rock's colours, and the macro chased bits of its own rock for 15 s). Mine our way
    out: swing until the view is back to normal, turning now and then so we face some of it."""
    log("[mine] standing inside a rock (it spawned on us) - mining our way out")
    problem("inside_rock", scr, "stuck inside a rock that spawned on us", phone=False)
    start, clear, turn = time.time(), 0, 0
    set_keys(set())
    mouse_down("left")
    try:
        while time.time() - start < T.get("dig_out_max_s", 30.0):
            _, bgr = grab(scr)
            if menu_open(bgr):  # a game window came up: never click into it
                log("[mine] a game window is open - stopped swinging")
                return False
            scan(bgr)
            if not _prev.get("inside_rock"):
                clear += 1
                if clear >= 3:
                    log(f"[mine] out of the rock after {time.time() - start:.1f}s")
                    return True
            else:
                clear = 0
            if time.time() - start > T.get("dig_out_turn_s", 3.0) * (turn + 1):
                # face another way (a tap): some of the rock is all around us
                step_toward(*((1, 0), (0, 1), (-1, 0), (0, -1))[turn % 4], T["nudge_s"])
                turn += 1
            wait(0.1)
        log(f"[mine] still inside the rock after {time.time() - start:.0f}s - carrying on")
        return False
    finally:
        mouse_up("left")
        set_keys(set())


def dark_ring(bgr, r):
    """How much of the ring around a 'rock' (1.5-3x its radius) is dark brown. The big pillar's
    base looks like a grey rock, but it stands against the pillar's dark-brown body: 0.29-0.63,
    and the edges of the big boulders 0.29-0.38. Real grey rocks have ground around them: at most
    0.17 on 400+ of them (a yellow rock under a cliff reached 0.27, so yellow rocks aren't judged)."""
    H, W = bgr.shape[:2]
    rad = max(rock_radius(r), 8.0)
    R = int(3 * rad) + 1
    x0, y0 = max(0, int(r[0]) - R), max(0, int(r[1]) - R)
    x1, y1 = min(W, int(r[0]) + R + 1), min(H, int(r[1]) + R + 1)
    if x1 <= x0 or y1 <= y0:
        return 0.0
    hsv = cv2.cvtColor(bgr[y0:y1, x0:x1], cv2.COLOR_BGR2HSV)
    yy, xx = np.ogrid[y0:y1, x0:x1]
    d = np.hypot(xx - r[0], yy - r[1])
    ring = (d > 1.5 * rad) & (d < 3.0 * rad)
    if not ring.any():
        return 0.0
    dark = (hsv[..., 2] < 75) & (hsv[..., 1] > 60)
    return float(dark[ring].mean())


@timed("pillar")
def not_by_pillar(bgr, rocks):
    """Drop grey 'rocks' standing against something big and dark (the pillar's base): it never
    breaks, and up to 45 s went into swinging at it, several times an hour."""
    out = []
    for r in rocks:
        if not r[4] and dark_ring(bgr, r) >= T.get("dark_ring_max", 0.25):
            if time.time() - _prev.get("pillar_log", 0) > 60:
                _prev["pillar_log"] = time.time()
                log("[look] ignoring a grey 'rock' against something big and dark (the pillar's base)")
            continue
        out.append(r)
    return out


def profile_note(now):
    """Now and then (after 2 minutes, then every 30), profile the main thread for 20 s and log
    which functions took the time. On a tester's PC a look took 2.3 s, 1.6 s of it busy, yet
    everything timed in the [speed] line came to 0.35 s - and here a look is 0.3 s (2026-12-08)."""
    pr = _prev.get("prof")
    if pr is None:
        if now >= _prev.setdefault("prof_next", now + T.get("profile_after_s", 120.0)):
            p = cProfile.Profile()
            try:
                p.enable()
            except ValueError:  # (another profiler is already running)
                _prev["prof_next"] = now + 1800
                return
            _prev["prof"] = (p, now, _prev.get("n", 0), time.thread_time())
        return
    p, t0, n0, c0 = pr
    if now - t0 < T.get("profile_s", 20.0):
        return
    p.disable()
    _prev["prof"], _prev["prof_next"] = None, now + T.get("profile_every_s", 1800.0)
    if now - t0 > T.get("profile_s", 20.0) + 10:  # paused in the middle (a tester's ran 160 s): try again later
        _prev["prof_next"] = now + 120
        return
    looks = max(1, _prev.get("n", 0) - n0)
    st = p.getstats()
    def name(e):
        c = e.code
        return c if isinstance(c, str) else f"{c.co_name} ({os.path.basename(c.co_filename)}:{c.co_firstlineno})"
    own = sorted(st, key=lambda e: e.inlinetime, reverse=True)[:8]
    ours = sorted((e for e in st if not isinstance(e.code, str) and "forge" in e.code.co_filename),
                  key=lambda e: e.totaltime, reverse=True)[:8]
    log(f"[speed] profile of {now - t0:.0f}s ({looks} looks, busy {time.thread_time() - c0:.1f}s): own time per look: "
        + ", ".join(f"{name(e)} {e.inlinetime / looks:.3f}s" for e in own))
    log("[speed] profile, ours with what they call, per look: "
        + ", ".join(f"{name(e)} {e.totaltime / looks:.3f}s" for e in ours))


def speed_note():
    """Now and then, a line in the log: how long one look (rock finding and all) takes on this PC
    and how fast the tracker runs. Everything time-based depends on it."""
    now, cpu = time.time(), time.thread_time()
    n = TRACK.n if tracking() else 0
    sp = _prev.get("speed")
    if sp is None:  # (the first line comes after a minute: short runs get one too)
        sp = _prev["speed"] = {"t": now, "dts": [], "log": now - 540, "n": n, "nt": now, "cpu": cpu}
        PROF.clear()
    if now - sp["t"] < 10:
        sp["dts"].append(now - sp["t"])
    sp["t"] = now
    try:
        profile_note(now)
    except Exception as ex:  # a note must never stop the mining
        _prev["prof"], _prev["prof_next"] = None, now + 1800
        log(f"[speed] couldn't profile ({ex!r})")
    if now - sp["log"] > 600 and len(sp["dts"]) >= 20:
        looks = len(sp["dts"])
        wall = float(np.mean(sp["dts"]))
        parts = sorted(((v / looks, k) for k, v in PROF.items()), reverse=True)
        rest = wall - sum(v for v, _ in parts)
        errs = _prev.pop("pred_err", [])
        log(f"[speed] one look takes {float(np.median(sp['dts'])):.2f}s (slowest {max(sp['dts']):.1f}s; "
            f"busy {(cpu - sp['cpu']) / looks:.2f}s of it): "
            + ", ".join([f"{k} {v:.2f}s" for v, k in parts[:6] if v >= 0.005] + [f"rest {rest:.2f}s"])
            + (f"; tracker {(n - sp['n']) / (now - sp['nt']):.0f} pictures/s" if tracking() else "")
            + (f", its guess of where the rock would be was off by {float(np.median(errs)):.0f}px"
               f" (median of {len(errs)} looks)" if errs else ""))
        sp.update(dts=[], log=now, n=n, nt=now, cpu=cpu)
        PROF.clear()


def scan(bgr):
    """find_rocks + forget leftover bases of rocks we've mined. Also measures how far everything
    shifted on screen since the last frame (= how far we walked), kept in _prev['shift']; the
    remembered mined spots move along with it."""
    if T.get("slow_frame_s"):
        time.sleep(T["slow_frame_s"])  # (testing: act like a slow PC)
    speed_note()
    rocks = not_by_pillar(bgr, find_rocks(bgr))
    _prev["screen_w"] = bgr.shape[1]
    prev = _prev["rocks"]
    _prev["shift"] = (0.0, 0.0)
    _prev["n"] = _prev.get("n", 0) + 1
    if _prev["n"] % 10 == 0:  # now and then: look for the seller's stall (our landmark)
        door = find_shed(bgr)
        if door:
            stall_seen(door, player_px(bgr.shape))
            map_log_from_stall(rocks, door, player_px(bgr.shape), bgr.shape[1])
            geo = _shed_geo.get("last")
            if geo is not None:  # the camera's turn and zoom right now; our place is known from the stall
                # (medians of recent readings: one reading depends a little on where we stand)
                a = math.degrees(math.atan2(geo["out"][1], geo["out"][0]))
                angs = MAPS.setdefault("angs", [])
                angs.append(a if not angs else angs[-1] + rock_map.wrap180(a - angs[-1]))
                del angs[:-T.get("map_readings", 30)]
                MAPS["ang"] = float(np.median(angs))
                ws = MAPS.setdefault("roof_ws", [])
                ws.append(geo["width"] * REF_W / bgr.shape[1])
                del ws[:-T.get("map_readings", 30)]
                MAPS["roof_w"] = float(np.median(ws))
    # 1st choice: how the whole picture (mostly the ground's texture) slid since last frame -
    # works even with no rocks in view
    H0, W0 = bgr.shape[:2]
    k = 0.25
    small_bgr = cv2.resize(bgr[int(0.12 * H0):int(0.85 * H0), int(0.08 * W0):int(0.92 * W0)],
                           None, fx=k, fy=k, interpolation=cv2.INTER_AREA)
    if camera_closeup(small_bgr):
        # the camera jumped in (walking under a pillar's overhang): the screen is a blur of orange
        # rock. Nothing on it can be trusted - no rocks, and no measuring how far we walked (it
        # read as a big jump, and the remembered spots of left rocks went with it)
        if not _prev.get("closeup"):
            log("[look] the camera jumped in close (under an overhang) - ignoring the screen until it's back")
        _prev["closeup"] = _prev.get("closeup", 0) + 1
        if not tracking():
            _prev["small"] = None
        MAPS["scr"] = None
        return []
    if _prev.get("closeup"):
        log(f"[look] the camera is back to normal (after {_prev['closeup']} close-up frames)")
    _prev["closeup"] = 0
    if inside_rock(bgr) and not menu_open(bgr):
        # a rock spawned on us and the camera sits right on top of us: nothing here is a rock
        # we could walk to, and nothing measures how far we walked (dig_out gets us out)
        _prev["inside_rock"] = _prev.get("inside_rock", 0) + 1
        if not tracking():
            _prev["small"] = None
        MAPS["scr"] = None
        return []
    _prev["inside_rock"] = 0
    if tracking():
        # the tracker thread measured the slide; ours is the difference between the last picture
        # we looked at and this one. _prev['small'] = None is how the rest of the code says 'the
        # view jumped' (zoom, camera, new home): then this picture is the new start
        tr = _prev.get("tr")
        if _prev.get("small") is None:
            TRACK.reset()
            _prev["tr_base"] = None
        _prev["small"] = "tracker"
        base = _prev.get("tr_base")
        if tr is not None:
            _prev["tr_base"] = tr
            if base is not None and (tr[0] != base[0] or tr[1] != base[1]):
                sx, sy = tr[0] - base[0], tr[1] - base[1]
                _prev["shift"] = _prev["last_shift"] = (sx, sy)
                WORLD["x"] -= sx / ZOOM["z"]
                WORLD["y"] -= sy / ZOOM["z"]
                for m in MINED:
                    m[0] += sx
                    m[1] += sy
        _prev["rocks"] = rocks
        now = time.time()
        MINED[:] = [m for m in MINED if m[2] > now]
        map_log_rocks(rocks, player_px(bgr.shape), bgr.shape[1])
        MAPS["frame"] = bgr
        map_update(rocks, player_px(bgr.shape), bgr.shape[1])
        return [r for r in rocks if not hidden(r)]
    small = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
    prev_small = _prev.get("small")
    if isinstance(prev_small, str):
        prev_small = None  # (the tracker's mark: it has just stopped)
    _prev["small"] = small
    if prev_small is not None and prev_small.shape == small.shape:
        dx, dy, resp = slide(prev_small, small)
        # ignore sub-pixel jitter: when standing still it would otherwise add up to a drift
        dx = 0.0 if abs(dx) < T["odo_deadband"] else dx
        dy = 0.0 if abs(dy) < T["odo_deadband"] else dy
        if resp > T["odo_min_response"]:
            sx, sy = dx / k, dy / k
            _prev["shift"] = _prev["last_shift"] = (sx, sy)
            WORLD["x"] -= sx / ZOOM["z"]
            WORLD["y"] -= sy / ZOOM["z"]
            for m in MINED:
                m[0] += sx
                m[1] += sy
            _prev["rocks"] = rocks
            now = time.time()
            MINED[:] = [m for m in MINED if m[2] > now]
            map_log_rocks(rocks, player_px(bgr.shape), bgr.shape[1])
            MAPS["frame"] = bgr
            map_update(rocks, player_px(bgr.shape), bgr.shape[1])
            return [r for r in rocks if not hidden(r)]
    # 2nd choice: match rocks between frames
    if prev:
        # guess the shift from the previous one first (we keep walking the same way), then
        # match each rock to the previous rock nearest that guess
        gx, gy = _prev.get("last_shift", (0.0, 0.0))
        shifts = []
        for r in rocks:
            q = min(prev, key=lambda p: math.hypot(p[0] + gx - r[0], p[1] + gy - r[1]))
            if math.hypot(q[0] + gx - r[0], q[1] + gy - r[1]) < T["odo_match_px"]:
                shifts.append((r[0] - q[0], r[1] - q[1]))
        if len(shifts) >= 2:
            sx = float(np.median([s[0] for s in shifts]))
            sy = float(np.median([s[1] for s in shifts]))
            _prev["shift"] = _prev["last_shift"] = (sx, sy)
            # the scene slid by (sx, sy) because WE moved the other way: keep a running total of
            # where we are compared with home (where F6 was pressed), in screen pixels
            WORLD["x"] -= sx / ZOOM["z"]
            WORLD["y"] -= sy / ZOOM["z"]
            for m in MINED:
                m[0] += sx
                m[1] += sy
    _prev["rocks"] = rocks
    now = time.time()
    MINED[:] = [m for m in MINED if m[2] > now]
    map_log_rocks(rocks, player_px(bgr.shape), bgr.shape[1])
    MAPS["frame"] = bgr
    map_update(rocks, player_px(bgr.shape), bgr.shape[1])
    return [r for r in rocks if not hidden(r)]


def remember_mined(rock, secs=None, size=None, hide_all=False):
    """Remember a spot. Mined: hide only things there that are much SMALLER than the rock was
    (its leftover base, drops) - a rock that respawns in the same spot is full size again and
    gets mined. Blocked (hide_all): skip anything there for a while."""
    MINED.append([rock[0], rock[1], time.time() + (secs or T["mined_memory_s"]),
                  None if hide_all else (size or rock[2])])


def remember_left(rock):
    """Ore hunt: a yellow rock left half-mined resets (heals, with new ores) hunt_reset_s after we
    leave it (33 s, from the user). It's hidden until hunt_head_early_s before that, so we can
    already be on our way, and arrive about when it resets."""
    now = time.time()
    reset = now + T.get("hunt_reset_s", 33.0)
    MINED.append([rock[0], rock[1], reset + 20.0, None, reset])
    map_remember_left(rock, T.get("hunt_reset_s", 33.0) - T.get("hunt_head_early_s", 3.0))


def reset_in(r):
    """Seconds until this rock (one we left half-mined) resets: < 0 = it has; None = not one of ours."""
    best = None
    for m in MINED:
        if len(m) > 4 and math.hypot(r[0] - m[0], r[1] - m[1]) < T["mined_radius_px"]:
            s = m[4] - time.time()
            best = s if best is None else min(best, s)
    return best


def hidden(r):
    for m in MINED:
        if math.hypot(r[0] - m[0], r[1] - m[1]) < T["mined_radius_px"]:
            if len(m) > 4:  # left half-mined: hidden until shortly before it resets
                if time.time() < m[4] - T.get("hunt_head_early_s", 3.0):
                    return True
                continue
            if m[3] is None or r[2] < T["base_area_frac"] * m[3]:
                return True
    return False


def wait_for_reset(target):
    """Got to a yellow rock we left half-mined before it reset: hitting it now would only mine it
    further. Wait the last moment (at most hunt_head_early_s and a bit), then it's whole again."""
    if not target or not target[4] or T.get("mine") != "ore_hunt":
        return
    left = reset_in(target)
    if left is not None and left > 0:
        log(f"[hunt] here {left:.1f}s before this rock resets - waiting for it")
        wait(min(left, T.get("hunt_head_early_s", 3.0) + 2.0) + T.get("hunt_reset_margin_s", 0.3))


def walk_s(edge_px):
    """About how long walking to a rock this far away (edge, screen px) takes. Measured on 3386
    walks on a 2880-wide screen: 0.94 s + 3.24 s per 1000 px (scaled for other screen sizes)."""
    W = _prev.get("screen_w") or 2880
    return T.get("walk_base_s", 0.94) + T.get("walk_s_per_px", 0.00324) * edge_px * 2880.0 / W


def yellow_spots(rocks):
    """Where the yellow rocks we know of are (screen px): the ones in view, and the ones we left
    half-mined (hidden from view until they reset, but still there)."""
    return [(r[0], r[1]) for r in rocks if r[4]] + [(m[0], m[1]) for m in MINED if len(m) > 4]


def rock_cost(r, yellows=None):
    """Ore hunt: about how long going to this rock and mining it takes - walking there, waiting for
    it to reset (one we left half-mined), and mining it: a grey rock all the way (12.8 s median),
    a yellow one to half health and a look at its ores (7.0 s). None = don't go yet (it won't
    have reset by the time we get there).
    A grey rock is worth more than its time, though (from the user): clearing its spot lets a new
    rock spawn there, maybe a yellow one, and with only 1-3 yellow rocks around there's nothing to
    cycle between. So a grey rock's cost is lowered by hunt_grey_bonus_s, and raised by the walk
    from it back to the nearest yellow rock (yellows): clearing spots near the yellow ones makes
    new yellow ones spawn close together, instead of across the field."""
    w = walk_s(gap(r, None))
    mine = T.get("yellow_half_s", 7.0) if r[4] else T.get("grey_mine_s", 12.8)
    left = reset_in(r) if r[4] else None
    if left is not None and left > 0:
        if left > w + 0.5:
            return None
        w = max(w, left)
    if not r[4]:
        mine -= T.get("hunt_grey_bonus_s", 4.0)
        if yellows:
            W = _prev.get("screen_w") or 2880
            d = min(math.hypot(r[0] - x, r[1] - y) for x, y in yellows)
            mine += T.get("hunt_cluster_w", 1.0) * T.get("walk_s_per_px", 0.00324) * d * 2880.0 / W
    return w + mine


def player_px(shape):
    H, W = shape[:2]
    return T["player_xy"][0] * W, T["player_xy"][1] * H


class Tracker(threading.Thread):
    """Takes the screenshots and measures how far the picture slides (= how far we walk), about
    15 times a second, on its own thread - so tracking no longer runs at the pace of rock
    finding. On testers' PCs one frame of rock finding took 0.5-2.2s (0.24s on the maker's): every
    skipped frame lost up to 2s of walking and 'home' ended up 1000px off (2026-12-08).
    It only adds up screen px in `cum`; scan() turns the difference between two frames it looked
    at into our position, exactly where it used to measure that itself."""

    def __init__(self, scr):
        super().__init__(daemon=True)
        self.scr = scr
        self.cv = threading.Condition()
        self.want = threading.Event()
        self.frame = None  # (picture BGRA, time taken, cum x, cum y)
        self.cum = [0.0, 0.0]  # how far the picture has slid in all, screen px
        self.key = [0.0, 0.0]  # ...up to the reference picture
        self.ref = None  # (small grey picture, time) the newest one is compared with
        self.drop_ref = False
        self.dead = False
        self.n = 0  # pictures taken (for the speed line in the log)
        self.good_t = 0.0  # when the slide was last measured (not during a close-up or a blur)
        self.danger_t = self.danger_ok = 0.0  # when it last looked for the boss arena / brick floor
        self.hist = collections.deque(maxlen=150)  # (time, cum x, cum y) of the last ~10 s
        self.stop = None  # see stop_at

    def stop_at(self, rock, P, seen_at, keys):
        """Let go of `keys` as soon as the rock (seen at screen spot rock[:2] when the picture had
        slid seen_at) is within touching range - between looks, which take 2+ s on slow PCs: keys
        held through a whole look ran 400-500px past rocks (a tester, 2026-12-08). Also let go when
        near it and the slide can't be measured for a moment (walking blind into a rock)."""
        self.stop = None if rock is None or seen_at is None else (rock, P, seen_at, frozenset(keys))

    def moved_since(self, t0):
        """How far the picture slid from time t0 until now (screen px; None: not measured)."""
        old = next((h for h in list(self.hist) if h[0] >= t0), None)  # (list: it grows meanwhile)
        if old is None or self.good_t < t0:
            return None
        return math.hypot(self.cum[0] - old[1], self.cum[1] - old[2])

    def guard(self, img, t):
        """The safety rules between looks (a look takes 2+ s on slow PCs: a sprinting character
        covers 700px in that time). Looks for the boss arena and the brick floor ~5 times a
        second, and lets go of any key set_keys holds that now heads toward them (or out of the
        walk box), and of keys the walk hasn't decided on for keys_stale_s (it hung). It only
        ever lets go of keys: backing off stays the walk's job, at its next look."""
        if img is not None and t - self.danger_t >= T.get("track_danger_s", 0.2) and not _prev.get("zooming"):
            self.danger_t = t
            _danger(np.ascontiguousarray(img[..., :3]))
            self.danger_ok = t
        held = set(_prev.get("sent_keys") or ()) & fm.HELD_KEYS  # (a pause let go of them all)
        if not held:
            return
        drop = held - safe_keys(held)  # (safe_keys may also add keys: only what it drops counts)
        stale = t - _prev.get("keys_t", t) > T.get("keys_stale_s", 8.0)
        if stale:
            drop = held
        if not drop or not KEYS_LOCK.acquire(blocking=False):
            return
        try:
            if set(_prev.get("sent_keys") or ()) & fm.HELD_KEYS == held:  # (unchanged meanwhile)
                for k in drop:
                    key_up(k)
                _prev["sent_keys"] = held - drop
                if stale:
                    key_up("shift")
                    log(f"[safety] keys {'+'.join(sorted(held))} held {t - _prev['keys_t']:.0f}s "
                        "without the walk deciding again - letting go")
        finally:
            KEYS_LOCK.release()

    def check_stop(self, t):
        s = self.stop
        if s is None:
            return
        rock, P, seen_at, keys = s
        d = (self.cum[0] - seen_at[0], self.cum[1] - seen_at[1])
        g = gap_now(rock, P, d)
        blind = t - self.good_t > T.get("track_blind_s", 0.25)
        # the rock now behind us (the way the keys walk): we went past it between two pictures
        # (a stalled tracker on a slow PC, or a fast character)
        kx, ky = sum(KEY_DIR[k][0] for k in keys), sum(KEY_DIR[k][1] for k in keys)
        past = kx * (rock[0] + d[0] - P[0]) + ky * (rock[1] + d[1] - P[1]) < 0
        if g > T.get("stop_px", T["touch_px"]) and not (blind and g < T["slow_zone_px"]) and not past:
            return
        if not KEYS_LOCK.acquire(blocking=False):
            return  # the main thread is changing the keys right now: next picture
        try:
            # only keys we chose for this rock: never a safety back-off or a step round a wall
            if self.stop is s and _prev.get("sent_keys") == keys:
                for k in MOVE_KEYS:
                    key_up(k)
                key_up("shift")  # (sprinting stops only between looks otherwise)
                _prev["sent_keys"] = set()
                _prev["tracker_stop"] = (t, g, blind)
            if self.stop is s:  # (not one the walk set again meanwhile)
                self.stop = None
        finally:
            KEYS_LOCK.release()

    def reset(self):
        """The view jumped (zoom, camera turn): don't measure across it."""
        self.drop_ref = True
        self.stop = None

    def get(self, timeout=0.5):
        """A picture taken just now (never an older one), or None if none comes."""
        t0 = time.time()
        self.want.set()
        with self.cv:
            if self.cv.wait_for(lambda: self.frame is not None and self.frame[1] >= t0 - 0.03, timeout):
                return self.frame
        return None

    def step(self, img, t):
        """Add this picture's slide since the reference picture to `cum`."""
        H0, W0 = img.shape[:2]
        k = 0.25
        small_bgr = cv2.cvtColor(cv2.resize(img[int(0.12 * H0):int(0.85 * H0), int(0.08 * W0):int(0.92 * W0)],
                                            None, fx=k, fy=k, interpolation=cv2.INTER_AREA), cv2.COLOR_BGRA2BGR)
        if self.drop_ref:
            self.drop_ref, self.ref = False, None
        if camera_closeup(small_bgr):
            return  # nothing to measure on - but the reference stays, so the walking in between counts
        bgr = img[..., :3]
        if inside_rock(bgr) and not menu_open(np.ascontiguousarray(bgr)):
            return
        small = cv2.cvtColor(small_bgr, cv2.COLOR_BGR2GRAY).astype(np.float32)
        ref = self.ref
        if ref is None or ref[0].shape != small.shape or t - ref[1] > T.get("track_ref_max_s", 4.0):
            # (too old: we may have walked further than one comparison can see)
            self.key, self.ref = list(self.cum), (small, t)
            return
        dx, dy, resp = slide(ref[0], small)
        if resp <= T["odo_min_response"]:
            if t - ref[1] > 0.5:  # nothing in common any more: start again from here
                self.key, self.ref = list(self.cum), (small, t)
            return
        far = max(abs(dx), abs(dy))
        if far < T["odo_deadband"]:
            dx = dy = 0.0  # standing still: sub-pixel jitter is not a step
        self.cum = [self.key[0] + dx / k, self.key[1] + dy / k]
        self.good_t = t
        self.hist.append((t, self.cum[0], self.cum[1]))
        # the reference picture moves on only every ~32 screen px (or second): each move adds a
        # little rounding error, and 15 a second of them added up (7px in 30 small steps)
        if far >= T.get("track_key_px", 8) or t - ref[1] > 1.0:
            self.key, self.ref = list(self.cum), (small, t)

    def run(self):
        try:
            sct = (getattr(fm.mss, "MSS", None) or fm.mss.mss)()  # (mss: one per thread)
            period = 1.0 / T.get("track_fps", 15)
            while True:
                t = time.time()
                asked = self.want.is_set()
                self.want.clear()
                if (Ctl.running or asked) and fm.roblox_in_front():
                    img = np.array(sct.grab(dict(self.scr.mon)))
                    self.step(img, t)
                    self.n += 1
                    with self.cv:
                        self.frame = (img, t, self.cum[0], self.cum[1])
                        self.cv.notify_all()
                    try:
                        self.check_stop(t)
                        self.guard(img, t)
                    except Exception as ex:  # never let these take the tracking down with them
                        self.stop = None
                        if time.time() - getattr(self, "err_t", 0) > 60:
                            self.err_t = time.time()
                            print(f"[walk] the tracker's stop/safety failed ({ex!r})")
                self.want.wait(max(0.005, period - (time.time() - t)))
        except Exception as ex:  # tracking falls back to the old way (measured in scan)
            self.dead = True
            print(f"[look] the tracker stopped ({ex!r}) - measuring our steps the old way")


TRACK = None
_HANN = {}


def slide(a, b):
    """How far picture b has slid from picture a: (dx, dy, how sure). cv2.phaseCorrelate minus
    its own offset: OpenCV 5.1 reads a picture against itself as (0.5, 0) - every moving frame
    then added 2 screen px to the right (our place drifted ~8px a second while walking sideways;
    the stall's corrections averaged +57px in x, +2 in y over 8271 of them). Measured once per
    picture size, so it's right whatever this PC's OpenCV does."""
    if a.shape not in _HANN:
        win = cv2.createHanningWindow(a.shape[::-1], cv2.CV_32F)
        noise = np.random.default_rng(0).random(a.shape, np.float32)
        _HANN[a.shape] = (win, cv2.phaseCorrelate(noise, noise, win)[0])
    win, (ox, oy) = _HANN[a.shape]
    (dx, dy), resp = cv2.phaseCorrelate(a, b, win)
    return dx - ox, dy - oy, resp


def tracking():
    """Is the tracker thread measuring our steps (else scan does, the old way)?"""
    return TRACK is not None and not TRACK.dead


def grab(scr):
    global TRACK
    if not fm.roblox_in_front():
        raise Paused  # never act on (or look at) another window; resumes when Roblox is back
    if _prev.get("zoom_debt") and not _prev.get("zooming"):
        pay_zoom_debt()  # a pause cut an ore close-up short: zoom back out before looking
    if TRACK is None and T.get("tracker", True):
        TRACK = Tracker(scr)
        TRACK.start()
    with timed("picture"):
        fr = TRACK.get() if tracking() else None
        _prev["tr"] = fr and (fr[2], fr[3])  # scan: how far the picture had slid when this one was taken
        if fr is None:
            gray = scr.grab()
        else:
            scr.update_area()
            fm.LAST_FRAME = fr[0]
            gray = cv2.cvtColor(fr[0], cv2.COLOR_BGRA2GRAY)
    if time.time() - _prev.get("disc_t", 0) > 1.0:  # every action looks through here: once a second is enough
        _prev["disc_t"] = time.time()
        if disconnected(gray):
            release_all()
            Ctl.running, Ctl.quit = False, True
            _prev["stop_told"] = True
            problem("disconnected", None, "Roblox says Disconnected - the macro has stopped "
                    "(it never clicks Leave or Reconnect)", priority="urgent")
            raise Paused
    bgr = np.ascontiguousarray(fm.LAST_FRAME[..., :3])
    if not tracking() or time.time() - TRACK.danger_ok > 1.0:
        check_danger(bgr)  # (the tracker checks ~5 times a second between looks - unless it can't)
    return gray, bgr


# --------------------------------------------------------------------------- boss-area safety
# Walking onto the boss arena (teal-and-white tiled floor, to the left of the rock field) ends
# the mining run for good. Every frame we look for that floor; every movement goes through
# set_keys, which refuses to move toward it (and backs away if we're close).
DANGER = {"dist": float("inf"), "dir": (0.0, 0.0), "dt": None, "s": 1.0}


BRICK = {"dist": float("inf"), "dir": (0.0, 0.0)}


def check_brick(f, s):
    """The previous area (orange brick floor, to the right past the stall) - a hard stop. Never
    seen on the rock field (largest orange patch there ~4600 px at this size; the brick floor
    is ~140000), so a big patch means we're heading out of the field."""
    H = f.shape[0]
    hsv = cv2.cvtColor(cv2.blur(f, (5, 5)), cv2.COLOR_BGR2HSV)
    m = ((hsv[..., 0] >= 6) & (hsv[..., 0] <= 14) & (hsv[..., 1] >= 95) & (hsv[..., 1] <= 205)
         & (hsv[..., 2] >= 120)).astype(np.uint8)
    m[:int(0.05 * H)] = 0
    m[int(T["hud_bottom"] * H):] = 0
    m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(m)
    # zoomed in (selling), everything looks z^2 bigger: so must the patch
    big = [i for i in range(1, n) if st[i][4] >= T.get("brick_min_px", 12000) * ZOOM["z"] ** 2]
    if not big:
        BRICK.update(dist=float("inf"), dir=(0.0, 0.0))
        return
    ys, xs = np.nonzero(np.isin(lab, big))
    px, py = T["player_xy"][0] * f.shape[1], T["player_xy"][1] * H
    d = np.hypot(xs - px, ys - py)
    i = int(np.argmin(d))
    near = d < d[i] + 40
    vx, vy = xs[near].mean() - px, ys[near].mean() - py
    nv = math.hypot(vx, vy) or 1.0
    if BRICK["dist"] == float("inf") and time.time() - _prev.get("brick_seen_log", 0) > 10:
        _prev["brick_seen_log"] = time.time()
        log(f"[safety] the previous area's brick floor is in view ({d[i] / s:.0f}px away) - not going that way")
    BRICK.update(dist=float(d[i] / s), dir=(vx / nv, vy / nv))


@timed("danger")
def check_danger(bgr):
    _danger(bgr)


def _danger(bgr):
    """Looks for the boss arena and the previous area's brick floor; sets DANGER and BRICK.
    With the tracker running it does this on its own pictures, ~5 times a second (Tracker.guard)."""
    H0, W0 = bgr.shape[:2]
    s = 1000 / W0  # a quarter-ish resolution is plenty for a big floor
    f = cv2.resize(bgr, (1000, int(round(H0 * s))), interpolation=cv2.INTER_AREA)
    H, W = f.shape[:2]
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    # the camera jumped in close (under a pillar's overhang): everything on screen looks several
    # times bigger, and glints passed for the arena ('73px away' while mining, 2026-12-06). Keep
    # the readings from before the jump until the view is back (the same test scan() uses)
    mid = hsv[int(0.12 * H):int(0.85 * H), int(0.08 * W):int(0.92 * W), 1]
    if float(np.median(mid)) > T.get("closeup_sat", 150) or (inside_rock(bgr) and not menu_open(bgr)):
        return  # (inside a rock that spawned on us: the same - its colours read as arena and brick)
    check_brick(f, s)
    teal = ((hsv[..., 0] >= 78) & (hsv[..., 0] <= 105) & (hsv[..., 1] > 35)
            & (hsv[..., 2] > 110)).astype(np.uint8)
    teal[int(T["hud_bottom"] * H):] = 0  # the item bar has teal icons
    teal[: int(0.05 * H)] = 0
    raw = teal
    teal = cv2.dilate(teal, np.ones((9, 9), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(teal)
    arena = np.zeros_like(teal)
    # how much REAL teal is in each area (the enlarging above makes rock glints look bigger)
    real = np.bincount(lab.ravel(), weights=raw.ravel(), minlength=n)
    # zoomed in (selling), glints look z^2 bigger: on a tester's screen a rock's glints by the
    # stall passed for the arena at 1.39x and the safety walked them away from Cey
    z2 = ZOOM["z"] ** 2
    for i in range(1, n):
        # only big teal areas; glints on rocks' edges don't count
        if stats[i][4] >= T["arena_min_px"] * z2 and real[i] >= T.get("arena_min_raw_px", 500) * z2:
            arena[lab == i] = 1
    DANGER["s"] = s
    if not arena.any():
        DANGER.update(dist=float("inf"), dir=(0.0, 0.0), dt=None)
        return
    px, py = T["player_xy"][0] * W, T["player_xy"][1] * H
    ys, xs = np.nonzero(arena)
    d = np.hypot(xs - px, ys - py)
    i = int(np.argmin(d))
    near = d < d[i] + 40  # the closest stretch of arena floor
    vx, vy = xs[near].mean() - px, ys[near].mean() - py
    nv = math.hypot(vx, vy) or 1.0
    DANGER.update(dist=float(d[i] / s), dir=(vx / nv, vy / nv),
                  dt=cv2.distanceTransform((1 - arena).astype(np.uint8), cv2.DIST_L2, 3))


def danger_at(x, y):
    """How far (screen px) a screen point is from the boss arena floor (inf if none in view)."""
    dt = DANGER["dt"]
    if dt is None:
        return float("inf")
    s = DANGER["s"]
    yi = min(dt.shape[0] - 1, max(0, int(y * s)))
    xi = min(dt.shape[1] - 1, max(0, int(x * s)))
    return float(dt[yi, xi] / s)


KEY_DIR = {"w": (0, -1), "s": (0, 1), "a": (-1, 0), "d": (1, 0)}


def safe_px(name):
    """A keep-away distance from config (tuned on a 2880-wide screen) in this screen's px."""
    return T[name] * ZOOM["z"] * (_prev.get("screen_w") or 2880) / 2880


def safe_keys(wanted):
    """Drop any key that would move us toward the boss arena; if it's close, back away. Also a
    backstop by position: never further left of home than left_limit_px."""
    wanted = set(wanted)
    d, (ax, ay) = DANGER["dist"], DANGER["dir"]
    if d < safe_px("arena_panic_px"):
        away = SECTOR_KEYS[sector_toward(-ax, -ay)]
        if wanted != away and time.time() - _prev.get("arena_log", 0) > 2:
            _prev["arena_log"] = time.time()
            log(f"[safety] boss arena only {d:.0f}px away - backing off")
        if wanted != away:
            _prev["safety_moved"] = time.time()
        return set(away)
    if d < safe_px("arena_keep_px"):
        wanted = {k for k in wanted if KEY_DIR[k][0] * ax + KEY_DIR[k][1] * ay <= 0.3}
    # the previous area's brick floor (right, past the stall): never toward it; close = go left
    if BRICK["dist"] < float("inf"):
        bx, by = BRICK["dir"]
        if BRICK["dist"] < safe_px("brick_turn_px"):
            if wanted != {"a"} and time.time() - _prev.get("brick_log", 0) > 5:
                _prev["brick_log"] = time.time()
                log(f"[safety] previous area only {BRICK['dist']:.0f}px away - turning back left")
            if wanted != {"a"}:
                _prev["safety_moved"] = time.time()
            return {"a"}
        wanted = {k for k in wanted if KEY_DIR[k][0] * bx + KEY_DIR[k][1] * by <= 0.3}
    # stay inside the box: at an edge, refuse to go further out; well past it, step back in.
    # Once the stall is known that's the walk box around the rock field (measured from the
    # stall); before that, the old box around home.
    x, y = WORLD["x"], WORLD["y"]
    if _prev.get("selling"):
        return wanted  # the sell walk steers by the stall itself
    wb = stall_box("walk_box")
    if wb:
        left, up, right, down = -wb[0], -wb[1], wb[2], wb[3]
    else:
        left, right, up, down = bounds()
    for over, out_key, in_key in ((-left - x, "a", "d"), (x - right, "d", "a"),
                                  (-up - y, "w", "s"), (y - down, "s", "w")):
        if over > 0:
            wanted.discard(out_key)
            if over > 200:
                wanted.add(in_key)
    return wanted


def stall_box(name):
    """A box from config measured from the stall's door (x0, y0, x1, y1, world px), or None
    until the stall has been seen. 'rock_box' = where rocks spawn, 'walk_box' = where we may go."""
    if SHED["x"] is None or name not in T:
        return None
    x0, y0, x1, y1 = T[name]
    return SHED["x"] + x0, SHED["y"] + y0, SHED["x"] + x1, SHED["y"] + y1


def home_point():
    """Where 'home' is (world px): the middle of the rock spots once the stall is known (the
    middle of rock_box until the rock-spot map lines up), else where F6 was pressed."""
    b = stall_box("rock_box")
    if b is None:
        return 0.0, 0.0
    m = MAPS["m"]
    if m is not None and MAPS.get("turn") is not None:
        # the middle of the spots' box (map units, from the stall's door) -> world px. rock_box's
        # middle was 250px off it, and rock_box is in one PC's screen px
        mid = (m["xy"].min(axis=0) + m["xy"].max(axis=0)) / 2
        c = rock_map.rot(mid, MAPS["turn"])[0] * MAPS["scale"] / ZOOM["z"]
        return SHED["x"] + c[0], SHED["y"] + c[1]
    return (b[0] + b[2]) / 2, (b[1] + b[3]) / 2


def bounds():
    """How far from home we may go: (left, right, up, down) in world px. Only used until the
    seller's stall has been seen - after that the rock_box / walk_box measured from it take over."""
    return T["left_limit_px"], T["right_limit_px"], T["up_limit_px"], T["down_limit_px"]


def inside_bounds(wx, wy):
    left, right, up, down = bounds()
    return -left < wx < right and -up < wy < down


def inventory_pause():
    """You opened the game's inventory (T) while the macro runs: pause, as with F6. Left running,
    it walked and swung (= clicked) into the open window, and the window hid the ground the
    tracker measures our steps on (a tester, 2026-12-08). The macro's own T (opening the stash
    to sell) doesn't count."""
    key = CFG["hotkeys"].get("inventory", "t")
    if Ctl.running and not _prev.get("stashing") and time.time() - fm.SENT_AT.get(key, 0.0) > 1.0:
        fm.toggle()
        print(f"[macro] you opened the inventory ({key.upper()}) - paused; "
              f"close it and press {CFG['hotkeys']['toggle'].upper()} to carry on")


# --------------------------------------------------------------------------- movement
MOVE_KEYS = ("w", "a", "s", "d")
KEYS_LOCK = threading.Lock()  # set_keys vs the tracker letting go of keys (Tracker.check_stop)


def set_keys(wanted):
    wanted = safe_keys(wanted)  # every movement goes through the boss-area check
    if wanted:
        _prev["last_move"] = time.time()
        wanted = wall_check(wanted)
    with KEYS_LOCK:
        _prev["sent_keys"] = wanted
        _prev["keys_t"] = time.time()
        for k in MOVE_KEYS:
            if k in wanted:
                key_down(k)
            else:
                key_up(k)


def wall_check(wanted):
    """Walking into a wall or a column: keys held for a few seconds, but the picture doesn't slide
    (we aren't actually moving). Then back off and go round it: a short step back, then a step to
    the side (the other side each time), before carrying on. Returns the keys to press.
    Not while selling: the sell walk has its own way of stepping round things."""
    now = time.time()
    for until, keys in _prev.get("detour") or ():
        if now < until:
            return safe_keys(keys) or wanted
    _prev["detour"] = None
    tr = _prev.setdefault("wall_track", [])
    if _prev.get("selling"):
        tr.clear()
        return wanted
    if tr and now - tr[-1][0] > 1.0:
        tr.clear()  # we stopped walking for a while (mining, a menu): start counting again
    tr.append((now, WORLD["x"], WORLD["y"]))
    win = T.get("wall_stuck_s", 4.0)
    while len(tr) > 1 and now - tr[1][0] >= win:
        tr.pop(0)
    if now - tr[0][0] < win:
        return wanted
    moved = math.hypot(tr[-1][1] - tr[0][1], tr[-1][2] - tr[0][2]) * ZOOM["z"]
    if moved >= T.get("wall_move_px", 60):
        return wanted
    tr.clear()
    if now - _prev.get("safety_moved", 0) < 1.5 and DANGER["dist"] < safe_px("arena_panic_px"):
        # backing off from the 'arena' gets nowhere, and the safety would overrule any detour: a
        # tester stood stuck in a rock whose colours read as the arena (1, 110, 4, 63px away
        # without moving, 2026-12-07). We face what blocks us: swing at it instead
        log("[walk] backing off from the boss arena gets nowhere - stuck in a rock? swinging at it")
        for k in MOVE_KEYS:
            key_up(k)
        mouse_down("left")
        try:
            wait(T.get("wall_dig_s", 4.0))
        finally:
            mouse_up("left")
        return wanted
    vx = sum(KEY_DIR[k][0] for k in wanted)
    vy = sum(KEY_DIR[k][1] for k in wanted)
    # the same side twice (the second time further), then the other side twice: switching every
    # time just walks back and forth in front of the obstacle
    if now - _prev.get("detour_at", 0) > T.get("wall_forget_s", 30):
        _prev["detour_n"] = 0  # a new obstacle: start over
    n = _prev["detour_n"] = _prev.get("detour_n", 0) + 1
    _prev["detour_at"] = now
    side = 1 if ((n - 1) // 2) % 2 == 0 else -1  # +1, +1, -1, -1, +1, ...
    side_s = T.get("wall_side_s", 1.0) * (2 if n % 2 == 0 else 1)
    back = set(SECTOR_KEYS[sector_toward(-vx, -vy)])
    sideways = set(SECTOR_KEYS[sector_toward(-vy * side, vx * side)])
    log(f"[walk] walking into something for {win:.0f}s without moving (a wall or a column?) - "
        f"backing off and going round it ({'/'.join(sorted(sideways)).upper()}, try {n})")
    t_back = now + T.get("wall_back_s", 0.6)
    _prev["detour"] = [(t_back, back), (t_back + side_s, sideways)]
    return safe_keys(back) or wanted


def keys_toward(dx, dy):
    """W/A/S/D (one or two keys) that move the character toward screen offset (dx, dy)."""
    n = math.hypot(dx, dy) or 1
    keys = set()
    if abs(dx) > 0.38 * n:
        keys.add("d" if dx > 0 else "a")
    if abs(dy) > 0.38 * n:
        keys.add("s" if dy > 0 else "w")
    return keys


# 8 walking directions, 45 degrees apart (screen y points down, so +y = S)
SECTOR_KEYS = [{"d"}, {"d", "s"}, {"s"}, {"a", "s"}, {"a"}, {"a", "w"}, {"w"}, {"d", "w"}]


def sector_toward(dx, dy, current=None):
    """Which of the 8 directions to walk in, sticking with the current one until the target is
    clearly in another direction (stops W/A/S/D flickering when it's near a diagonal)."""
    ang = math.degrees(math.atan2(dy, dx)) % 360
    if current is not None:
        diff = abs((ang - current * 45 + 180) % 360 - 180)
        if diff < T["dir_keep_deg"]:
            return current
    return int(round(ang / 45)) % 8


def hold_toward(keys, rock, P, seen_at):
    """Hold the keys that walk to this rock; the tracker lets go of them once we're there (or if
    a safety or a detour changed them, it leaves them alone)."""
    set_keys(keys)
    if tracking():
        TRACK.stop_at(rock if _prev.get("sent_keys") == keys else None, P, seen_at, keys)


def stop_off():
    if TRACK is not None:
        TRACK.stop = None


def step_toward(dx, dy, secs):
    set_keys(keys_toward(dx, dy))
    wait(secs)
    set_keys(set())


def rock_radius(rock):
    return math.sqrt(rock[2] / math.pi)


def gap(rock, P):
    """Distance from the character to the rock's EDGE (screen px)."""
    return rock[3]  # measured from the rock's nearest pixel (see find_rocks)


def gap_now(rock, P, d):
    """gap() once the picture has slid by d since the rock was seen (it moved on screen with it)."""
    c0 = math.hypot(rock[0] - P[0], rock[1] - P[1])
    c1 = math.hypot(rock[0] + d[0] - P[0], rock[1] + d[1] - P[1])
    return max(0.0, gap(rock, P) + c1 - c0)


def since_seen(seen_at):
    """How far the picture slid since the one we looked at (taken when the tracker's total was
    seen_at). A look takes 2+ s on slow PCs: deciding from where things were then walked into
    walls and past rocks. (0, 0) without the tracker."""
    if seen_at is None or not tracking():
        return 0.0, 0.0
    c = TRACK.cum
    return c[0] - seen_at[0], c[1] - seen_at[1]


def steer_around(rocks, target, P, screen_w):
    """Another rock (a half-mined one we're not going to, say) on the straight line to the target:
    a point beside it to walk toward instead, so we go round it rather than into its side (that
    cost 43 walks out of 441 about 4 s each: 'blocked', then a sidestep). Returns
    ((x, y), side) or None. side: +1/-1 = which way round, kept for the same rock while we pass it."""
    tx, ty = target[0] - P[0], target[1] - P[1]
    dist = math.hypot(tx, ty)
    if dist < 1:
        return None
    ux, uy = tx / dist, ty / dist
    nx, ny = -uy, ux  # to the right of the way we're going (screen y points down)
    margin = T.get("avoid_margin_px", 70) * screen_w / 2880  # our half-width + room to spare
    best = None
    for o in rocks:
        if math.hypot(o[0] - target[0], o[1] - target[1]) < T.get("track_same_px", 80):
            continue  # the target itself
        vx, vy = o[0] - P[0], o[1] - P[1]
        along = vx * ux + vy * uy
        if along <= 0 or along >= dist - rock_radius(target):
            continue  # behind us, or past the target
        side = vx * nx + vy * ny
        clear = rock_radius(o) + margin
        if abs(side) < clear and (best is None or along < best[0]):
            best = (along, o, side, clear)
    if best is None:
        _prev.pop("avoid", None)
        return None
    _, o, side, clear = best
    sgn = -1 if side > 0 else 1  # pass it on the side the line is already on
    old = _prev.get("avoid")
    if old and math.hypot(o[0] - old[0], o[1] - old[1]) < T.get("avoid_same_px", 120):
        sgn = old[2]  # the same rock as last frame: don't switch sides halfway round
    _prev["avoid"] = (o[0], o[1], sgn)
    k = clear + T.get("avoid_extra_px", 10) * screen_w / 2880
    return (o[0] + sgn * nx * k, o[1] + sgn * ny * k), sgn


# --- debug snapshots: the last 40 marked-up screenshots go to td_frames/ (one per second).
# They're big and rewritten every second, so they go on this PC only, outside OneDrive or any
# other synced folder (which would try to upload them nonstop and fall behind on everything else).
DATA_DIR = os.path.join(os.environ.get("LOCALAPPDATA") or fm.HERE, "ForgeMacro")
FRAMES_DIR = os.path.join(DATA_DIR, "td_frames")
LOGS_DIR = os.path.join(DATA_DIR, "logs")          # one text file per run: everything it printed
PROBLEMS_DIR = os.path.join(DATA_DIR, "problems")  # screenshots from around each problem
_snap = {"t": 0.0, "i": 0}


@timed("snapshot")
def snapshot(bgr, rocks, target, note):
    now = time.time()
    if now - _snap["t"] < 1.0:
        return
    _snap["t"] = now
    out = FRAMES_DIR
    os.makedirs(out, exist_ok=True)
    dbg = bgr.copy()
    P = player_px(bgr.shape)
    cv2.circle(dbg, (int(P[0]), int(P[1])), int(T["touch_px"]), (255, 255, 0), 3)
    for r in rocks:
        cv2.circle(dbg, (int(r[0]), int(r[1])), int(rock_radius(r)), (0, 255, 0), 4)
    if target:
        cv2.circle(dbg, (int(target[0]), int(target[1])), int(rock_radius(target)) + 8, (0, 0, 255), 6)
    # home in magenta; off screen, at the screen's edge in its direction
    hp = home_point()
    dx, dy = (hp[0] - WORLD["x"]) * ZOOM["z"], (hp[1] - WORLD["y"]) * ZOOM["z"]
    h, w = dbg.shape[:2]
    k = min([1.0] + [lim / abs(d) for d, lim in ((dx, (w - 120 - P[0]) if dx > 0 else P[0] - 120),
                                                  (dy, (h - 120 - P[1]) if dy > 0 else P[1] - 120)) if d])
    hx, hy = int(P[0] + dx * max(k, 0)), int(P[1] + dy * max(k, 0))
    cv2.drawMarker(dbg, (hx, hy), (255, 0, 255), cv2.MARKER_CROSS, 90, 8)
    cv2.putText(dbg, f"HOME {math.hypot(dx, dy):.0f}px" + ("" if k >= 1 else " (off screen)"),
                (min(max(hx - 120, 20), w - 700), hy - 60), cv2.FONT_HERSHEY_SIMPLEX, 1.4, (255, 0, 255), 4)
    cv2.putText(dbg, f"{time.strftime('%H:%M:%S')} {note}", (40, 120), cv2.FONT_HERSHEY_SIMPLEX,
                2, (0, 255, 255), 5)
    name = f"{_snap['i'] % 40:02d}"
    cv2.imwrite(os.path.join(out, name + ".jpg"), cv2.resize(dbg, None, fx=0.5, fy=0.5),
                [cv2.IMWRITE_JPEG_QUALITY, 80])
    # the same frame without markings, full size, for tuning the detection later. A JPG (12 ms):
    # the PNG took ~150 ms, once a second - about a sixth of the time the mining loop had
    cv2.imwrite(os.path.join(out, name + "_clean.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 95])
    old_png = os.path.join(out, name + "_clean.png")
    if os.path.exists(old_png):  # left from an older version: it would look newer than it is
        try:
            os.remove(old_png)
        except OSError:
            pass
    _snap["i"] += 1


# --- ore recording (--record-ores): close-ups of each yellow rock while it's mined, so the
# half-health model change and what the ores look like from above can be measured. One folder
# per rock in ore_shots/, pictures named by seconds since mining started. Keeps the last 80 rocks.
ORE_DIR = os.path.join(DATA_DIR, "ore_shots")
_ore = {"dir": None, "t": 0.0, "n": 0}


@timed("ore shots")
def ore_record(bgr, target, start, yellow=None):
    """While mining: save a close-up of the yellow rock we're mining (about 2.5 a second).
    yellow: was the rock yellow when we walked up to it (a grey rock can look yellow for a moment
    while it's hit - the sparks are yellow)."""
    yellow = target[4] if yellow is None and target else yellow
    if not (T.get("ore_record") or _ore.get("force")) or not target or not yellow:
        return
    _ore["last"] = bgr
    now = time.time()
    if now - _ore["t"] < T.get("ore_record_every_s", 0.4):
        return
    _ore["t"] = now
    if _ore["dir"] is None:
        tag = "_PITY_" + "_".join(_ore["force"]) if _ore.get("force") else ""
        _ore["dir"] = os.path.join(ORE_DIR, time.strftime("%Y-%m-%d_%H-%M-%S") + tag)
        os.makedirs(_ore["dir"], exist_ok=True)
        _ore["n"] = 0
        cv2.imwrite(os.path.join(_ore["dir"], "full_start.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
        try:  # keep the last 80 rocks, the last 40 kept ones (known ores, for the tests) and the
            # last 100 left with violet on them (to check no Aidaite is being left)
            import shutil
            old = sorted(d for d in os.listdir(ORE_DIR) if os.path.isdir(os.path.join(ORE_DIR, d)))
            kept = set([d for d in old if "KEPT" in d][-T.get("ore_keep_kept", 40):] + [d for d in old if "_violet" in d][-100:])
            for d in old[:-80]:
                if d not in kept:
                    shutil.rmtree(os.path.join(ORE_DIR, d), ignore_errors=True)
        except OSError:
            pass
    # a square around the rock, big enough for its name tag and health bar beside it
    H, W = bgr.shape[:2]
    half = int(max(T.get("ore_crop_px", 170) * W / REF_W, 3 * rock_radius(target)))
    x, y = int(target[0]), int(target[1])
    crop = bgr[max(0, y - half):y + half, max(0, x - half):x + half]
    if crop.size:
        cv2.imwrite(os.path.join(_ore["dir"], f"{now - start:05.1f}s.jpg"), crop,
                    [cv2.IMWRITE_JPEG_QUALITY, 95])
        _ore["n"] += 1


def ore_record_done(bgr, result):
    """Mining this rock ended: one last full screenshot, and a line in the log."""
    if _ore["dir"] is None:
        return
    bgr = _ore.pop("last", None) if bgr is None else bgr
    if bgr is not None:
        cv2.imwrite(os.path.join(_ore["dir"], f"full_end_{result}.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 90])
    where = _ore["dir"]
    tag = _ore.pop("tag", "")
    if tag:
        try:
            os.rename(where, where + tag)
            where += tag
        except OSError:
            pass
    log(f"[ore] saved {_ore['n']} close-ups of this yellow rock in {where}")
    _ore["dir"] = None
    _ore["last_dir"] = where if result == "mined" else None


def ore_popup_shot(scr):
    """A yellow rock we recorded just broke: the pop-up naming its ores comes a moment later in
    the bottom-left corner. Save it next to the close-ups, so we know what that rock really had."""
    where = _ore.get("last_dir")
    _ore["popup_rows"] = _ore["popup_colours"] = None
    if not where:
        return
    _ore["last_dir"] = None
    try:
        # look a few times: one picture at 1.5 s often missed it. Keep the one with the most rows.
        best, best_n, unsure, same = None, -1, False, 0
        end = time.time() + T.get("ore_popup_look_s", 2.7)
        wait(0.3)
        while time.time() < end:
            _, bgr = grab(scr)
            crop = popup_crop(bgr)
            if camera_closeup(cv2.resize(bgr, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)):
                unsure = True  # the camera's inside a ball: the pop-up can't be read on that
            n = popup_rows(crop)
            if n > best_n:
                best, best_n, same = crop, n, 0
            else:
                same += 1
                if best_n > 0 and same >= 2:
                    break  # its rows are all up
            wait(0.3)
        cv2.imwrite(os.path.join(where, "popup.jpg"), best, [cv2.IMWRITE_JPEG_QUALITY, 95])
        _ore["popup_rows"] = None if (unsure and best_n <= 0) else best_n
        _ore["popup_colours"] = popup_colours(best) if best_n > 0 else None
        _ore["popup_dir"] = where
        log(f"[ore] the pop-up showed {best_n} item row{'s' if best_n != 1 else ''}"
            + (" (couldn't read it well: the camera was inside the rock)" if unsure and best_n <= 0 else ""))
    except Paused:
        raise
    except Exception as ex:  # a missing picture must never stop the mining
        log(f"[ore] couldn't save the pop-up picture: {ex}")


def loot_shot(area):
    """For the app's loot page: a picture of the pick-up pop-up of the rock that just broke (loot.py reads
    and deletes it). Runs beside the mining, with its own screen grabber, so the walk to the next rock starts as before."""
    try:
        where = os.path.join(DATA_DIR, "loot")
        os.makedirs(where, exist_ok=True)
        if len(os.listdir(where)) > 400:
            return  # nobody opens the app: stop collecting
        path = os.path.join(where, time.strftime("eclipse_%Y%m%d_%H%M%S.jpg"))
        box = {"left": area["left"], "top": area["top"] + int(0.5 * area["height"]),
               "width": int(0.25 * area["width"]), "height": int(0.93 * area["height"]) - int(0.5 * area["height"])}
        best, best_n = None, 0
        with (getattr(fm.mss, "MSS", None) or fm.mss.mss)() as sct:
            for _ in range(5):
                time.sleep(0.5)
                if not fm.roblox_in_front():
                    break
                crop = cv2.cvtColor(np.array(sct.grab(box)), cv2.COLOR_BGRA2BGR)
                n = popup_rows(crop)
                if n >= max(best_n, 1):  # (the newest of the fullest: its text has faded in)
                    best, best_n = crop, n
        if best is not None:
            cv2.imwrite(path, best, [cv2.IMWRITE_JPEG_QUALITY, 95])
    except Exception as ex:  # a missing picture must never stop the mining
        log(f"[loot] couldn't save the pop-up picture: {ex}")


def popup_crop(bgr):
    """The bottom-left corner, where the pick-up pop-up shows what was picked up."""
    H, W = bgr.shape[:2]
    return bgr[int(0.5 * H):int(0.93 * H), :int(0.25 * W)]


@timed("pop-up")
def pop_watch(pop, bgr, t, near, target, baseline):
    """Timing only, nothing acts on it yet: note when a new line comes up in the pick-up pop-up
    while mining (the gold one = an Eclipse Stone), to compare with when the rock counts as gone.
    If it's early and reliable, it can become the break signal without the sound set up."""
    try:
        crop = popup_crop(bgr)
        n = popup_rows(crop)
        if pop["prev"] is not None and n > pop["prev"]:
            size = None
            if near and baseline:
                r = min(near, key=lambda r: math.hypot(r[0] - target[0], r[1] - target[1]))
                size = r[2] / baseline
            pop["new"].append((t, n, "/".join(popup_colours(crop)), bool(near), size))
        pop["prev"] = n
    except Exception:
        pass  # a timing note must never stop the mining


def pop_log(pop, start, gone_since, heard_at):
    """One [timing] line at the end of each rock: pop-up lines vs. the rock disappearing."""
    try:
        notes = []
        for t, n, cols, seen, size in pop["new"][:4]:
            rock = ("rock still seen" + (f" at {size:.0%} of its size" if size else "")) if seen else "rock not seen"
            notes.append(f"new line at {t:.1f}s ({n} now: {cols}; {rock})")
        bits = ["pop-up " + ("; ".join(notes) if notes else "no new line")]
        if pop.get("shrink") is not None:
            bits.append(f"shrank from {pop['shrink']:.1f}s")
        if gone_since:
            bits.append(f"unseen from {gone_since - start:.1f}s")
        if heard_at:
            bits.append(f"heard at {heard_at - start:.1f}s")
        bits.append(f"done at {time.time() - start:.1f}s")
        log("[timing] " + " | ".join(bits))
    except Exception:
        pass


def popup_row_spans(crop):
    """The item rows of the pick-up pop-up, as (top, bottom) in the crop (= the bottom-left corner:
    0.5-0.93 of the screen's height, left quarter). Each row is a near-black panel across the
    corner; the ground is grey. None found = nothing was picked up."""
    h, w = crop.shape[:2]
    v = cv2.cvtColor(crop[:, int(0.25 * w):int(0.7 * w)], cv2.COLOR_BGR2HSV)[..., 2]
    on = list((v < 70).mean(axis=1) > 0.6) + [False]
    spans, start = [], None
    for y, o in enumerate(on):
        if o and start is None:
            start = y
        elif not o and start is not None:
            if (y - start) >= 0.05 * h:
                spans.append((start, y))
            start = None
    return spans


def popup_rows(crop):
    return len(popup_row_spans(crop))


def popup_colours(crop):
    """The colour of each row's item name = its rarity: Eclipse Stone gold (hue ~18), Uncommon
    green (~57), Rare blue (~104), Divine purple (~134, Aidaite and Fireatackkite), pink (~150,
    Ewalkerite - from the game's pity panel), red (Invertite and Merfarukite)."""
    h, w = crop.shape[:2]
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    out = []
    for y0, y1 in popup_row_spans(crop):
        band = hsv[y0:y1, int(0.15 * w):int(0.5 * w)].reshape(-1, 3).astype(int)
        m = (band[:, 1] > 80) & (band[:, 2] > 120)
        if m.sum() < 30:
            out.append("?")
            continue
        hue = float(np.median(band[m, 0]))
        out.append("red" if hue < 10 or hue >= 162 else "gold" if hue < 35 else "green" if hue < 85
                   else "blue" if hue < 118 else "purple" if hue < 142 else "pink")
    return out


def hunt_verdict():
    """A rock the hunt finished for its violet: was it worth it? Judged from the pop-up's colours,
    logged, and added to ore_shots/hunt_results.csv - the record of right and wrong calls."""
    px = _ore.pop("kept_px", None)
    cols = _ore.get("popup_colours")
    if px is None:
        if cols and "gold" in cols and "pink" in cols:
            # not kept for violet (finished anyway, e.g. it broke before the hunt decided): still news
            log("[hunt] a pink (Ewalkerite) ore came out of this rock!")
            if T.get("notify_kept", True):
                notify("Forge macro: Ewalkerite!", "A pink (Ewalkerite) ore came out of a yellow rock.", "default")
        return
    if not cols or "gold" not in cols:
        verdict = "unknown"
        text = "couldn't read the pop-up" if not cols else "the pop-up only had rows left from before"
    elif "pink" in cols or "purple" in cols or "red" in cols:
        verdict = "right"
        text = ("a pink (Ewalkerite) ore" if "pink" in cols else "a purple (Divine) ore" if "purple" in cols
                else "a red ore (Invertite or Merfarukite)") + " came out - right call"
    elif all(c == "gold" for c in cols):
        verdict = "wrong"
        text = "only Eclipse Stone came out - finished it for nothing"
    else:
        verdict = "check"
        text = f"got {', '.join(c for c in cols if c != 'gold')} items, nothing pink, purple or red - check the picture"
    log(f"[hunt] check: kept for violet ({px}px) - pop-up {'/'.join(cols or ['-'])}: {text}")
    if T.get("notify_kept", True):
        # a phone message for every finished rock (only a few an hour): what came out
        title = {"right": "Ewalkerite!" if cols and "pink" in cols else "rare ore!",
                 "wrong": "finished a rock for nothing", "check": "finished a rock",
                 "unknown": "finished a rock"}[verdict]
        notify("Forge macro: " + title,
               f"Kept a yellow rock for its violet ({px}px): {text}.", "default" if verdict == "right" else "low")
    try:
        f = os.path.join(ORE_DIR, "hunt_results.csv")
        new = not os.path.exists(f)
        with open(f, "a", encoding="utf-8", newline="\n") as out:
            if new:
                out.write("time,folder,violet_px,popup,verdict\n")
            out.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')},{os.path.basename(_ore.get('popup_dir') or '')},"
                      f"{px},{'/'.join(cols or [])},{verdict}\n")
    except OSError as ex:
        log(f"[hunt] couldn't write hunt_results.csv: {ex}")
    if STATS:
        STATS.count(f"hunt_{verdict}")


# --- ore hunt (--ore-hunt): yellow rocks are mined to half health only. At half the rock's round
# orange ring breaks into a jagged shell about 1.4-2x bigger (at ~5 s), and the ores show inside.
# A rock with violet / purple / pink on it (Aidaite's fox, Fireatackkite's witch hat, Ewalkerite's
# horns) is finished; the rest are left half-mined (they heal in ~30 s with NEW ores, so they're
# skipped for a while and tried again later). Grey rocks are mined as usual. Every yellow rock is
# recorded, tagged _KEPT or _LEFT, so the colour rule can be checked against the pop-ups.
def _hunt_crop(bgr, target):
    H, W = bgr.shape[:2]
    s = REF_W / W
    R = int(T.get("hunt_look_px", 80) / s)
    x, y = int(target[0]), int(target[1])
    x0, y0 = max(0, x - R), max(0, y - R)
    c = bgr[y0:y + R, x0:x + R]
    if c.size == 0:
        return None, None
    c = cv2.resize(c, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) if s != 1 else c
    return cv2.cvtColor(c, cv2.COLOR_BGR2HSV), ((x - x0) * s, (y - y0) * s)


def shell_shape(bgr, target):
    """The yellow rock's orange outline: (radius, roundness 0-1) in 2000-wide px, or None."""
    hsv, mid = _hunt_crop(bgr, target)
    if hsv is None:
        return None
    h, sat, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    # the ring is golden (hue 15-21); our character's orange shirt is redder (7-14) and, touching
    # the ring, used to merge with it into a 'broken shell' at full health
    lo = T.get("hunt_ring_hue_min", 15)
    orange = ((h >= lo) & (h <= 35) & (sat > 120) & (v > 140)).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(orange)
    near = [i for i in range(1, n) if math.hypot(cen[i][0] - mid[0], cen[i][1] - mid[1])
            < 0.6 * T.get("hunt_look_px", 80)]
    if not near:
        return None
    i = max(near, key=lambda k: st[k][4])
    if st[i][4] < T.get("hunt_min_orange_px", 120):
        return None
    ys, xs = np.nonzero(lab == i)
    pts = np.column_stack([xs, ys]).astype(np.float32)
    _, r = cv2.minEnclosingCircle(pts)
    return r, cv2.contourArea(cv2.convexHull(pts)) / (math.pi * r * r + 1)


def shell_misfit(bgr, target):
    """How far the yellow rock's golden outline is from an ellipse (0 = a perfect one), or None.
    A whole ball is an ellipse at any slant (far off to the side it's seen at an angle and looks
    oval): measured 0.003-0.019 on 78 whole rocks (the highest cut off by the screen edge). A
    half-mined rock's broken shell is angular: 0.034-0.090 on 76. So this tells a half-mined rock
    from across the screen."""
    hsv, mid = _hunt_crop(bgr, target)
    if hsv is None:
        return None
    h, sat, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((h >= T.get("hunt_ring_hue_min", 15)) & (h <= 35) & (sat > 120) & (v > 140)).astype(np.uint8)
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    near = [i for i in range(1, n) if math.hypot(cen[i][0] - mid[0], cen[i][1] - mid[1])
            < 0.6 * T.get("hunt_look_px", 80)]
    if not near:
        return None
    i = max(near, key=lambda k: st[k][4])
    if st[i][4] < T.get("hunt_min_orange_px", 120):
        return None
    ys, xs = np.nonzero(lab == i)
    hull = cv2.convexHull(np.column_stack([xs, ys]).astype(np.float32)).reshape(-1, 2)
    if len(hull) < 5:
        return None
    (cx, cy), (w, hh), ang = cv2.fitEllipse(hull)
    if w < 2 or hh < 2:
        return None
    a, b, t = w / 2, hh / 2, math.radians(ang)
    # points all along the hull's edges, measured against the ellipse
    u = np.linspace(0, 1, 8, endpoint=False)[:, None, None]
    nxt = np.roll(hull, -1, axis=0)
    pts = (hull[None] + (nxt - hull)[None] * u).reshape(-1, 2) - (cx, cy)
    x = pts[:, 0] * math.cos(t) + pts[:, 1] * math.sin(t)
    y = -pts[:, 0] * math.sin(t) + pts[:, 1] * math.cos(t)
    return float(np.mean(np.abs(np.sqrt((x / a) ** 2 + (y / b) ** 2) - 1)))


@timed("half-mined")
def half_mined_far(bgr, r):
    """Ore hunt: is this yellow rock already half-mined (its shell broken open), with no wanted
    colour showing? Then don't go to it: it was usually one we left a moment ago, and walking
    into it only made the camera go into its ball before the hunt could tell. Once it heals
    (round again, with new ores) it's a target again."""
    if T.get("mine") != "ore_hunt" or not r[4]:
        return False
    left = reset_in(r)
    if left is not None and left <= T.get("hunt_head_early_s", 3.0):
        return False  # one we left: it resets about when we get there (its shell still looks broken)
    m = shell_misfit(bgr, r)
    if m is None or m < T.get("hunt_far_broken", 0.026):
        return False
    return wanted_colour(bgr, r) < T.get("hunt_violet_px", 40)


def wanted_colour(bgr, target):
    """How much violet / purple / pink is on the rock (2000-wide px). Not blue: the common blue
    lotus is sky blue; not red: our own character and the damage numbers."""
    hsv, _ = _hunt_crop(bgr, target)
    if hsv is None:
        return 0
    h, sat, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    # measured on potato graphics: Fireatackkite's hat 135-145, Aidaite's fox 125-135, while a
    # blue-and-pink figure that was no wanted ore sat at 120-125 (from 122 it gave 102 px and
    # was finished; from 127 it gives 31, the two real ones 81 and 66)
    lo, hi = T.get("hunt_hue_min", 127), T.get("hunt_hue_max", 165)
    return int(((h >= lo) & (h <= hi) & (sat > 70) & (v > 60)).sum())


# Which violet ore? Measured from the pop-ups (2026-12-06): Fireatackkite's witch hat hue 131-150,
# most at 139-142; Invertite (Mythic, also a purple hat) 143-165; the blue-violet Merfarukite-like
# ones 118-126; Aidaite's fox 125-135 (on potato graphics, earlier). Each band: (name, lo, hi).
VIOLET_BANDS = (("merfarukite", 112, 124), ("aidaite", 125, 134), ("fireatackkite", 135, 146),
                ("other", 147, 170))


def violet_bands(hsv, mask=None):
    """Violet pixels per band of VIOLET_BANDS (sat > 70, v > 60), optionally only inside mask."""
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    ok = (s > 70) & (v > 60)
    if mask is not None:
        ok &= mask
    return {name: int((ok & (h >= lo) & (h <= hi)).sum()) for name, lo, hi in VIOLET_BANDS}


def violet_kind(bands, min_px):
    """The ore whose band has the most violet, or None if none reaches min_px."""
    name = max(bands, key=bands.get)
    # Aidaite's fox is half blue-violet too (2026-12-07, 7 pop-up-confirmed: its band 0.94-3.5x
    # Merfarukite's); Merfarukite (blue, red-edged) 0.18-0.61x. Plain 'most' called a fox Merfarukite.
    # Unsure counts as Aidaite: the user would rather mine a Merfarukite than miss one. 0.25, not
    # 0.4 (2026-12-08, asked to widen it): 4 of 30 Merfarukite close-ups so far sat at 0.30-0.34.
    if name == "merfarukite" and bands.get("aidaite", 0) >= T.get("hunt_aid_ratio", 0.25) * bands[name]:
        name = "aidaite"
    # Fireatackkite's witch hat lands in Aidaite's band too, but with much more of the redder violet
    # beside it and hardly any blue-violet (2026-12-07/08, pop-up confirmed): Fireatackkite
    # fire/aid 0.29-0.53 and merf/aid 0.02-0.06; Aidaite 0.03-0.13 and 0.18-1.35. Both must
    # say Fireatackkite - a missed Aidaite costs more than finishing a Fireatackkite
    a = bands.get("aidaite", 0)
    if name == "aidaite" and T.get("hunt_fire_ratio", 0.2) and             bands.get("fireatackkite", 0) >= T.get("hunt_fire_ratio", 0.2) * a and             bands.get("merfarukite", 0) < T.get("hunt_fire_merf_ratio", 0.1) * a:
        name = "fireatackkite"
    return name if bands[name] >= min_px else None


def hunt_wanted():
    """The ores the ore hunt finishes a rock for (launcher: Settings)."""
    w = {k for k in ("aidaite", "fireatackkite", "other") if T.get(f"hunt_{k}", True)}
    if T.get("hunt_ghost", True):
        w.add("ewalkerite")
    return w


def closeup_kind(crop, mid):
    """Which violet ore a zoomed close-up shows: the bands inside a disk around the rock (the
    close-up also shows the ground and maybe other rocks). Scaled to a 2880-wide screen's
    close-up first, like ewalkerite_seen. Returns (kind or None, bands)."""
    if crop is None or crop.size == 0:
        return None, {}
    ref = T.get("hunt_closeup_ref_w", 1267)
    f = ref / crop.shape[1]
    if abs(crop.shape[1] - ref) > 4:
        crop = cv2.resize(crop, None, fx=f, fy=f,
                          interpolation=cv2.INTER_AREA if f < 1 else cv2.INTER_LINEAR)
    H, W = crop.shape[:2]
    cx, cy = (mid[0] * f, mid[1] * f) if mid else (W / 2, H / 2)
    disk = np.zeros((H, W), np.uint8)
    cv2.circle(disk, (int(cx), int(cy)), int(T.get("hunt_closeup_disk", 0.33) * W), 1, -1)
    bands = violet_bands(cv2.cvtColor(crop, cv2.COLOR_BGR2HSV), disk.astype(bool))
    # 80, not 150 (2026-12-08, asked to widen it): 4 close-ups with 80+ px of Aidaite + Fireatackkite
    # violet between them were called "none"
    return violet_kind(bands, T.get("hunt_closeup_violet_px", 80)), bands


def _shell_inside(hsv, mid):
    """The yellow rock's golden shell filled in (a mask), or None: where its ores are."""
    h, sat, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    m = ((h >= T.get("hunt_ring_hue_min", 15)) & (h <= 35) & (sat > 120) & (v > 140)).astype(np.uint8)
    m = cv2.dilate(m, np.ones((5, 5), np.uint8))
    n, lab, st, cen = cv2.connectedComponentsWithStats(m)
    near = [i for i in range(1, n) if math.hypot(cen[i][0] - mid[0], cen[i][1] - mid[1])
            < 0.6 * T.get("hunt_look_px", 80)]
    if not near:
        return None
    i = max(near, key=lambda k: st[k][4])
    ys, xs = np.nonzero(lab == i)
    inside = np.zeros(m.shape, np.uint8)
    cv2.fillConvexPoly(inside, cv2.convexHull(np.column_stack([xs, ys]).astype(np.int32)), 1)
    return cv2.erode(inside, np.ones((3, 3), np.uint8)).astype(bool)


def ghost_look(hsv, mid):
    """Ewalkerite: a FULLY white ghost, not round, with red glasses. The common white ore looks
    alike but is round and a little grey: on 80 saved rocks its brightness (90th percentile)
    was ~190-210, only 4 of 409 white blobs reached 240. Red right beside the white is the
    glasses (the red damage numbers sit on the rock too, but rarely touch a white ore: 0-5 px).
    Returns the most ghost-like white thing inside the shell - {px, bright, round, red, suspect}
    - or None. Sizes are in 2000-wide px."""
    if hsv is None:
        return None
    inside = _shell_inside(hsv, mid)
    if inside is None:
        return None
    h, s, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    light = (inside & (s < 50) & (v > 160)).astype(np.uint8)
    red = inside & ((h <= 6) | (h >= 172)) & (s > 120) & (v > 90)
    # Ewalkerite's horns: violet-pink right by the white. A disk lying over the ghost can hide
    # most of it (the 12:24 one, 2026-12-06), but the horns' tips still showed
    pink = inside & (h >= 125) & (h <= 170) & (s > 70) & (v > 110)
    n, lab, st, _ = cv2.connectedComponentsWithStats(light)
    best = None
    for i in range(1, n):
        area = int(st[i][4])
        if area < T.get("hunt_ghost_min_px", 8):
            continue
        blob = lab == i
        bright = float(np.percentile(v[blob], 90))
        ys, xs = np.nonzero(blob)
        _, r = cv2.minEnclosingCircle(np.column_stack([xs, ys]).astype(np.float32))
        beside = cv2.dilate(blob.astype(np.uint8), np.ones((5, 5), np.uint8)).astype(bool)
        g = {"px": area, "bright": int(round(bright)), "round": round(area / (math.pi * r * r + 1), 2),
             "red": int((red & beside).sum())}
        near = cv2.dilate(blob.astype(np.uint8), np.ones((9, 9), np.uint8)).astype(bool)
        g["pink"] = int((pink & near).sum())
        # (218, not 228, and pink beside it from 3 px: Ewalkerite is rare, a zoom only costs ~9 s and
        # the horn check on the close-up decides. The two seen were 237 and 247, 15:47's with 4 px
        # of pink by it; the common white ore is ~190-210)
        # (hunt_zoom_any_white: every white blob gets a close-up - the user would rather pay ~10 s
        # a zoom than miss an Ewalkerite; 2026-12-08: ~1 in 5 yellow rocks showed white)
        g["suspect"] = bool(T.get("hunt_zoom_any_white", True) or bright >= T.get("hunt_ghost_v", 218)
                            or g["red"] >= T.get("hunt_ghost_red_px", 4) or g["pink"] >= T.get("hunt_ghost_pink_px", 3))
        key = (g["suspect"], bright + 3 * g["red"])
        if best is None or key > best[0]:
            best = (key, g)
    return best[1] if best else None


GHOST_DIR = os.path.join(DATA_DIR, "ghost_zoom")


def ewalkerite_seen(crop):
    """Does a zoomed close-up show Ewalkerite: a white ghost with violet-pink horns (and red
    glasses)? Up close the horns are plain to see. Far out they were 11 px, under the colour
    rule. Measured on the first confirmed one (12:24 on 2026-12-06): 498 px of violet-pink and
    252 px of red touching the white body. On 20 other close-ups (white disks, round white
    blobs) no pink touched white at all. Returns {"pink", "red", "blue"} or None."""
    if crop is None or crop.size == 0:
        return None
    # the numbers were measured on a 2880-wide screen, where the close-up is 1267 px wide: any
    # other screen's close-up is scaled to that first (a 1366-wide one would show a quarter the px)
    ref = T.get("hunt_closeup_ref_w", 1267)
    if abs(crop.shape[1] - ref) > 4:
        crop = cv2.resize(crop, None, fx=ref / crop.shape[1], fy=ref / crop.shape[1],
                          interpolation=cv2.INTER_AREA if crop.shape[1] > ref else cv2.INTER_LINEAR)
    hsv = cv2.cvtColor(crop, cv2.COLOR_BGR2HSV)
    h, s, v = (hsv[..., i].astype(np.int16) for i in range(3))
    white = ((s < 45) & (v > 200)).astype(np.uint8)
    white = cv2.morphologyEx(white, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, lab, st, _ = cv2.connectedComponentsWithStats(white)
    if T.get("hunt_ewalk_white_only"):
        # with Roblox's Detailed Textures on, the fossils are tan, not white: a large white blob
        # alone is the ghost. Its 3 close-ups had 1767-11970 px of white in pieces of 300+ px
        # (a name tag's text is thinner than the 5x5 opening). With textures off, 30 of 65 other
        # close-ups had white fossils this big - so it's off unless config.json turns it on
        white_px = int(sum(a for a in st[1:, cv2.CC_STAT_AREA] if a >= 300))
        if white_px >= T.get("hunt_ewalk_white_px", 1500):
            return {"pink": 0, "red": 0, "blue": 0, "white": white_px}
        # not instead of the horns: one at 07:38 on 2026-12-08 had 949 px of white and 128 px of
        # horns, and was left
    # 500, not 1500: one at 2026-12-07 15:47 sat at the close-up's edge and its red glasses split the
    # white body - the biggest piece was 762 px, so it was left. 500 px: no other of 400 close-ups
    keep = [i for i in range(1, n) if st[i, cv2.CC_STAT_AREA] >= T.get("hunt_horn_white_px", 500)]
    if not keep:
        return None
    near = cv2.dilate(np.isin(lab, keep).astype(np.uint8), np.ones((41, 41), np.uint8)).astype(bool)
    pink = int(((h >= 125) & (h <= 170) & (s > 70) & (v > 110) & near).sum())
    red = int((((h <= 6) | (h >= 172)) & (s > 110) & (v > 110) & near).sum())
    # Merfarukite (blue-violet with red, NOT wanted) is mostly hue 120-124 with its edges spilling
    # into the horns' 130-150: on its rocks about 2 blue-violet pixels for every pink one. The
    # horns had none below 125
    blue = int(((h >= 112) & (h <= 124) & (s > 70) & (v > 110) & near).sum())
    # 60, not 150: the second one (15:47, mostly behind the shell, a side view) had 169 px in the
    # saved picture and under 150 live, and was left. On 57 other close-ups no pink touched white.
    if pink >= T.get("hunt_horn_px", 60) and blue <= T.get("hunt_horn_blue_ratio", 0.5) * pink:
        return {"pink": pink, "red": red, "blue": blue}
    return None


def pay_zoom_debt():
    """Zoom back out by the steps a close-up zoomed in. Never waits on a pause and never presses
    keys into another window: if it's cut short, the next screenshot (grab) finishes it."""
    while _prev.get("zoom_debt", 0) > 0 and Ctl.running and fm.roblox_in_front():
        key_down(TS["zoom_out_key"]); time.sleep(TS["zoom_step_s"]); key_up(TS["zoom_out_key"])
        time.sleep(TS["zoom_pause_s"] + T.get("hunt_zoom_gap_s", 0.1))  # the same pace as zooming in
        _prev["zoom_debt"] -= 1
    if _prev.get("zoom_debt", 0) <= 0 and _prev.pop("zoom_debt", None) is not None:
        time.sleep(T.get("hunt_zoom_settle_s", 0.4))
        set_zoom(1.0)  # (the same zoom as before: this only restarts the frame-to-frame tracking)


def zoom_ratio(before, after):
    """How many times bigger 'after' shows things than 'before' (the camera zooms about our
    character): the patch around the character in 'after' compared with the patch around it in
    'before' blown up by each candidate factor. About 1.0 = the same zoom."""
    P = player_px(before.shape)
    half = int(0.06 * before.shape[1])
    x, y = int(P[0]), int(P[1])
    if y - half < 0 or x - half < 0:
        return None
    g1 = cv2.cvtColor(after[y - half:y + half, x - half:x + half], cv2.COLOR_BGR2GRAY)
    g1 = cv2.resize(g1, (160, 160), interpolation=cv2.INTER_AREA).astype(np.float32)
    g0 = cv2.cvtColor(before, cv2.COLOR_BGR2GRAY)
    best, best_s = -2.0, None
    for s in np.arange(0.6, 4.01, 0.05):
        hs = max(4, int(half / s))
        p = g0[max(0, y - hs):y + hs, max(0, x - hs):x + hs]
        if p.shape[0] < 8 or p.shape[1] < 8:
            continue
        p = cv2.resize(p, (160, 160), interpolation=cv2.INTER_LINEAR).astype(np.float32)
        a, b = p - p.mean(), g1 - g1.mean()
        c = float((a * b).sum() / (np.sqrt((a * a).sum() * (b * b).sum()) + 1e-6))
        if c > best:
            best, best_s = c, float(s)
    return round(best_s, 2) if best > 0.3 else None


def ghost_closeup(scr, g, target=None):
    """The ore hunt saw a white-ghost suspect: zoom in on our character (the rock is right next
    to us, so it stays in view; the picture is cut around the rock at target) until things look about hunt_zoom_target times bigger (measured,
    not guessed: in the game 12 quick steps gave only ~1.6x), save a sharp picture, zoom back
    out by the same steps and check the zoom is as before."""
    steps = int(T.get("hunt_zoom_steps", 12))
    if g is not None:
        log(f"[hunt] white-ore suspect (white {g['px']}px, brightness {g['bright']}, roundness "
            f"{g['round']}, red beside it {g['red']}px, violet-pink by it {g.get('pink', 0)}px) - zooming in for a close look")
    else:
        log("[hunt] " + ("labelling ores: zooming in on this rock" if T.get("hunt_label")
                         else "violet on the rock - zooming in to see which ore it is"))
    if STATS:
        STATS.count("ghost_zoom")
    set_keys(set())
    _, before = grab(scr)

    def zoom_in(n):
        for _ in range(n):
            _prev["zoom_debt"] = _prev.get("zoom_debt", 0) + 1  # before: a pause mid-press still zoomed
            zoom_step(TS["zoom_in_key"])
            wait(T.get("hunt_zoom_gap_s", 0.1))
        wait(T.get("hunt_zoom_settle_s", 0.8))  # the camera eases into its new zoom

    _prev["zooming"] = True  # (grab must not zoom back out while the close-up is being taken)
    t_zoom = time.time()
    crop = None
    try:
        zoom_in(steps)
        _, bgr = grab(scr)
        z = zoom_ratio(before, bgr)
        # (only while the zoom can be measured: zooming in blind could go all the way to first person)
        while z is not None and z < T.get("hunt_zoom_target", 2.3) and \
                _prev.get("zoom_debt", 0) < T.get("hunt_zoom_max_steps", 20):
            zoom_in(1)  # (3 at a time went from 2.3x at 7 steps to past 4x at 10: unmeasurable)
            _, bgr = grab(scr)
            z = zoom_ratio(before, bgr)
        if z is None and _prev.get("zoom_debt", 0) < T.get("hunt_zoom_blind_steps", 10):
            # the zoom couldn't be measured (395 of 635 close-ups on 2026-12-08, from 6 steps on):
            # it stopped at 6-9 steps, the ore half size, and two Ewalkerite were left. 10 steps
            # was 2.3-2.5x every time it could be measured - far from first person
            zoom_in(T.get("hunt_zoom_blind_steps", 10) - _prev.get("zoom_debt", 0))
            _, bgr = grab(scr)
            z = zoom_ratio(before, bgr)
        log(f"[hunt] zoomed in {_prev.get('zoom_debt', 0)} steps = {z}x")
        H, W = bgr.shape[:2]
        P = player_px(bgr.shape)
        cx, cy = P
        if target is not None:
            # the camera zooms around our character, so the rock moved out from it by the zoom
            # (the first test, centred on the character, cut the rock off at the edge)
            zz = z if z is not None else T.get("hunt_zoom_per_step", 1.08) ** _prev.get("zoom_debt", 0)
            cx, cy = P[0] + (target[0] - P[0]) * zz, P[1] + (target[1] - P[1]) * zz
        hw, hh = int(0.22 * W), int(0.3 * H)
        x0 = int(min(max(0, cx - hw), max(0, W - 2 * hw)))  # kept inside the screen
        y0 = int(min(max(0, cy - hh), max(0, H - 2 * hh)))
        crop = bgr[y0:y0 + 2 * hh, x0:x0 + 2 * hw]
        _prev["closeup_mid"] = (cx - x0, cy - y0)  # where the rock is in the close-up
        name = time.strftime("%Y-%m-%d_%H-%M-%S") + (f"_b{g['bright']}_r{g['red']}.jpg" if g else "_violet.jpg")
        try:
            os.makedirs(GHOST_DIR, exist_ok=True)
            cv2.imwrite(os.path.join(GHOST_DIR, name), crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
            if _ore.get("dir"):
                cv2.imwrite(os.path.join(_ore["dir"], "zoom.jpg"), crop, [cv2.IMWRITE_JPEG_QUALITY, 92])
            keep_newest(GHOST_DIR, T.get("hunt_ghost_keep", 400))
            log(f"[hunt] close-up saved: {os.path.join(GHOST_DIR, name)}")
            if T.get("hunt_label") and _ore.get("dir"):
                # a second close-up of the same view: what changes in 0.3 s (glow, sparkle)
                wait(0.3)
                _, bgr2 = grab(scr)
                cv2.imwrite(os.path.join(_ore["dir"], "zoom2.jpg"), bgr2[y0:y0 + 2 * hh, x0:x0 + 2 * hw],
                            [cv2.IMWRITE_JPEG_QUALITY, 92])
        except OSError as ex:
            log(f"[hunt] couldn't save the close-up: {ex}")
    finally:
        _prev["zooming"] = False
        pay_zoom_debt()
        _prev["closeup_done"] = time.time()  # (_mine: what it saw and heard while zoomed doesn't count)
        # time spent zoomed in isn't mining time (long_mine, the walk-into-it-again timer)
        _prev["closeup_s"] = _prev.get("closeup_s", 0.0) + time.time() - t_zoom
    _, after = grab(scr)
    back = zoom_ratio(before, after)
    if back is None or abs(back - 1) > T.get("hunt_zoom_back_tol", 0.08):
        log(f"[hunt] after zooming back out things look {back}x the size they were - the zoom may be off")
    else:
        log(f"[hunt] zoomed back out ({back}x the size from before)")
    return crop


class Hunt:
    """Watches one yellow rock while it's mined; decide() says keep / leave / wait."""

    def __init__(self, start):
        self.start, self.base, self.hits, self.half_at, self.colour = start, [], 0, None, 0
        self.how, self.jagged, self.looking, self.no_ring = "", 0, False, 0
        self.round_again = 0
        self.ghost, self.zoomed = None, False  # white-ghost (Ewalkerite) suspect; close-up taken
        self.colour_at = None  # seconds after half health the wanted colour first showed
        self.bands = {}  # violet per ore band (violet_bands), the most violet frame
        self.kind = None  # which ore the zoomed close-up showed ("" = none), None = no close-up

    def decide(self, bgr, target, now):
        el = now - self.start
        if self.half_at is None:
            sh = shell_shape(bgr, target)
            if sh and el < T.get("hunt_base_s", 3.0) and sh[1] > 0.85:
                self.base.append(sh[0])  # still round: its normal size
            b = float(np.median(self.base)) if self.base else None
            # the first broken-shell frame is only ~1.25x the ring's size, but clearly not round
            # any more (0.75-0.79, against 0.93+ for the whole ring): one such frame is enough.
            # Waiting for 1.3x in 2 frames called it ~1.5 s late, ~3 swings from breaking.
            if sh and b and sh[0] > T.get("hunt_grow", 1.15) * b and sh[1] < 0.85:
                self.hits += 1
            elif sh and sh[1] > 0.85:
                self.hits = 0  # clearly still the round ring
            if sh and not self.base and sh[1] < 0.85:
                self.jagged += 1  # no round ring yet, only a broken shell
            if sh is None and not self.base:
                self.no_ring += 1
            if self.hits >= T.get("hunt_hits", 1):
                self.half_at, self.how = now, f"its shell broke open after {el:.1f}s"
            elif (not self.base and self.jagged >= 2
                  and el > T.get("hunt_already_half_s", 1.0)):
                # a broken shell from the start: someone (or we) already mined it to half health
                # and it hasn't healed yet - look at its ores now, before it breaks
                self.half_at, self.how = now, "it was already half-mined when we got there"
            elif (not self.base and self.no_ring >= 3 and el > T.get("hunt_no_ring_s", 3.0)):
                # no golden ring at all: a rock mined almost to the end, or not a yellow rock (our
                # own orange shirt read as one) - look at it now rather than at the 8 s fallback
                self.half_at, self.how = now, "no ring seen on it"
            elif el > T.get("hunt_half_max_s", 8.0):
                self.half_at, self.how = now, f"{el:.1f}s of mining (didn't see the shell break)"
            return "wait"
        if (self.base and self.how.startswith("its shell broke")) or self.how.startswith("it was already half"):
            # a false alarm? (our shirt touching the ring can make one look broken: 23:36:51 was
            # left at full health.) The same round ring at its normal size twice more = still whole.
            # 'Already half-mined' too: 03:17:53 on 2026-12-08 walked in over the ring, called it
            # half-mined and left it at ~60% health, its shell round in every picture
            sh = shell_shape(bgr, target)
            b = float(np.median(self.base)) if self.base else None
            if sh and sh[1] > 0.9 and (b is None or sh[0] < T.get("hunt_whole_grow", 1.1) * b):
                self.round_again += 1
                if self.round_again >= 2:
                    log(f"[hunt] false alarm ({self.how}): the ring is round and whole again - mining on")
                    if not self.base:
                        self.base.append(sh[0])  # its normal size: the real break is told by size now
                    self.half_at, self.hits, self.colour, self.round_again = None, 0, 0, 0
                    self.colour_at, self.jagged, self.ghost = None, 0, None
                    return "wait"
            else:
                self.round_again = 0
        if now - self.half_at >= T.get("hunt_settle_s", 0.5):  # the ores pop out a moment later
            self.colour = max(self.colour, wanted_colour(bgr, target))
            hsv_c, _ = _hunt_crop(bgr, target) if bgr is not None else (None, None)
            if hsv_c is not None:
                b = violet_bands(hsv_c)
                if sum(b.values()) > sum(self.bands.values()):
                    self.bands = b
            if self.colour >= T.get("hunt_violet_px", 25) and getattr(self, "colour_at", None) is None:
                # when the wanted colour first showed (to see if hunt_look_s could be shorter)
                self.colour_at = now - self.half_at
            if T.get("hunt_ghost", True) and not self.zoomed and bgr is not None:
                g = ghost_look(*_hunt_crop(bgr, target))
                if g and (self.ghost is None or (g["suspect"], g["bright"] + 3 * g["red"])
                          > (self.ghost["suspect"], self.ghost["bright"] + 3 * self.ghost["red"])):
                    self.ghost = g
        if now - self.half_at < T.get("hunt_look_s", 1.5):
            return "wait"
        if T.get("hunt_label"):  # --label-ores: a close-up of every rock, then finish it
            return "keep" if self.zoomed else "zoom"
        # Ewalkerite: a white blob with any pink beside it, seen from the normal height. With
        # Detailed Textures on, the 3 on 2026-12-08 had 3-6 px and the other 503 white blobs 0 px
        # (the one at the close-up's edge on 2026-12-07 had 1). No zoom: they were left after it
        if self.ghost and self.ghost.get("pink", 0) >= T.get("hunt_ewalk_pink_px", 1)                 and "ewalkerite" in hunt_wanted():
            self.ewalk = True
            return "keep"
        # (a close-up of every white blob: off - 503 zooms that night, ~10 s each, none needed)
        if self.ghost and self.ghost["suspect"] and not self.zoomed and T.get("hunt_zoom_white", False):
            return "zoom"  # a closer look first (hunt_check zooms in, saves it, zooms out)
        px, wanted = T.get("hunt_violet_px", 25), hunt_wanted()
        if self.colour >= px and {"aidaite", "fireatackkite", "other"} <= wanted:
            return "keep"  # every violet ore wanted: no need to know which
        if self.zoomed and self.kind:
            # the close-up said which (if it saw none - the rock cut off, say - the far look decides)
            return "keep" if self.kind in wanted else "leave"
        # (Aidaite's fox is half below hunt_hue_min: a part-hidden one counts in its bands only)
        if max(self.colour, self.bands.get("aidaite", 0) + self.bands.get("merfarukite", 0)) >= px:
            if not self.zoomed and T.get("hunt_violet_zoom", True):
                return "zoom"  # only some violet ores wanted: a close-up tells them apart
            return "keep" if violet_kind(self.bands, px) in wanted else "leave"  # (from afar)
        # a little of any violet - blue-violet to purple, 112-170: a close-up is cheap next to a missed
        # Aidaite (its fox can sit mostly behind the shell). 10 px: ~1 in 20 left rocks on 2026-12-08
        if (not self.zoomed and T.get("hunt_violet_zoom", True)
                and sum(self.bands.values()) >= T.get("hunt_violet_zoom_px", 10)):
            return "zoom"
        return "leave"


# --- pity: the game guarantees an ore after a set number of FULLY broken yellow rocks (shown in
# the game's "Your pity - Eclipse rock" panel). pity.json in the macro folder holds, per ore,
# [rocks so far, rocks for the guarantee], copied from that panel. Each fully broken yellow rock
# adds 1 to every ore; the rock that reaches an ore's number is recorded (--record-ores or not),
# so we get pictures of a rock we know has that ore. Half-mined rocks don't count, as in the game.
# The macro can't see ores you get by luck (the game then starts that ore from 0): copy the
# numbers from the panel into pity.json again now and then.
PITY_FILE = os.path.join(fm.HERE, "pity.json")


def pity_load():
    try:
        with open(PITY_FILE, encoding="utf-8-sig") as f:
            p = json.load(f)
        return {k: [int(v[0]), int(v[1])] for k, v in p.items()}
    except (OSError, ValueError, TypeError, IndexError, AttributeError):
        return None


def pity_text(p):
    return ", ".join(f"{k} {c}/{n}" for k, (c, n) in p.items())


def pity_next():
    """The ores the NEXT fully broken yellow rock is guaranteed to give (usually none)."""
    p = pity_load()
    return [k for k, (c, n) in p.items() if c + 1 >= n] if p else []


def pity_start_rock(target):
    """About to mine a yellow rock: if it's a pity rock, record it."""
    _ore["force"] = pity_next() if target and target[4] else []
    if _ore["force"]:
        log(f"[pity] this yellow rock should give {' and '.join(_ore['force'])} (pity) - recording it")


def pity_rock_mined():
    """A yellow rock broke all the way: count it."""
    _ore["force"] = []
    p = pity_load()
    if not p:
        return
    hit = []
    for k in p:
        p[k][0] += 1
        if p[k][0] >= p[k][1]:
            hit.append(k)
            p[k][0] = 0  # the game starts that ore's pity again
    try:
        with open(PITY_FILE, "w", encoding="utf-8", newline="\n") as f:
            json.dump(p, f, indent=2)
            f.write("\n")
    except OSError as ex:
        log(f"[pity] couldn't save {PITY_FILE}: {ex}")
    if hit:
        log(f"[pity] that rock hit the pity for {' and '.join(hit)} - you should have got it")
    soon = min(p.items(), key=lambda kv: kv[1][1] - kv[1][0])
    log(f"[pity] {pity_text(p)} (next: {soon[0]} in {soon[1][1] - soon[1][0]} yellow rocks)")


def screen_moved(slid, since):
    """How far the screen slid (= how far we walked, in screen px) from time `since` on, from
    (time, running total) pairs: tells a character that didn't move from one that moved the
    wrong way when a walk stops getting closer."""
    then = next((total for t, total in slid if t >= since), slid[-1][1] if slid else 0.0)
    return (slid[-1][1] if slid else 0.0) - then


# --------------------------------------------------------------------------- behaviours
def lost_note(target, P):
    """Lost the rock on the way to it: keep the pictures from before (the first few of a run),
    to see why. On a 1920x1009 tester's PC 21 of 76 walks ended so (2% on the maker's), and the
    log alone couldn't tell why (2026-12-09)."""
    n = _prev["lost_n"] = _prev.get("lost_n", 0) + 1
    if n <= T.get("lost_problems", 4):
        problem("lost_track", None, f"lost the {'yellow' if target[4] else 'grey'} rock we were walking to "
                f"(last seen {gap(target, P):.0f}px away)", phone=False)


def approach(scr):
    """Walk (sprinting while far) to the nearest yellow Eclipse rock, or else the nearest grey
    one. No swinging on the way. Arrived = touching the rock's edge (or bumped into it).
    Returns ('arrived', rock) / ('none', None) / ('lost', None) / ('stuck', None) / ('full', None)."""
    start = time.time()
    target = None
    sector = None
    sidesteps = 0
    misses = 0
    going_round = None  # which way round a rock in the way we're going (logged once per rock)
    _prev.pop("avoid", None)
    best, last_better = float("inf"), time.time()
    slid = []  # (time, total screen px slid so far) for the 'blocked' lines
    try:
        while True:
            if time.time() - start > T["approach_timeout_s"]:
                return "stuck", None
            gray, bgr = grab(scr)
            seen_at = _prev.get("tr")  # (grab() again further on would overwrite it)
            if stash_full(gray):
                return "full", None
            rocks = scan(bgr)
            slid.append((time.time(), (slid[-1][1] if slid else 0.0) + math.hypot(*_prev["shift"])))
            P = player_px(bgr.shape)
            if target is None:
                # only rocks within the leash of home, so we don't wander off the rock field
                inside = [r for r in rocks if allowed_rock(r, P)]
                half = [r for r in inside if half_mined_far(bgr, r)]
                if half:
                    inside = [r for r in inside if r not in half]
                    if time.time() - _prev.get("half_far_log", 0) > 15:
                        _prev["half_far_log"] = time.time()
                        log(f"[hunt] {len(half)} yellow rock{'s' if len(half) > 1 else ''} in view "
                            "already half-mined (broken shell, nothing wanted showing) - not going there")
                if not inside:
                    snapshot(bgr, rocks, None, "no rocks near home")
                    return "none", None
                note = ""
                if T.get("mine") == "ore_hunt":
                    # the rock that takes the least time all in: walking there (and waiting for one
                    # we left to reset), then a grey rock mined all the way or a yellow one to half
                    yel = yellow_spots(rocks)
                    costs = [(c, r) for r in inside for c in [rock_cost(r, yel)] if c is not None]
                    if not costs:
                        snapshot(bgr, rocks, None, "rocks in view not reset yet")
                        return "none", None
                    cost, target = min(costs, key=lambda cr: cr[0])
                    left = reset_in(target) if target[4] else None
                    # (a grey rock's score is its time less the value of clearing its spot, plus
                    # the walk back to the yellow rocks)
                    note = f", score {cost:.0f}s" + (
                        f" (it resets in {left:.0f}s)" if left is not None and left > 0 else "")
                else:
                    # yellow rocks first; among them (or the grey ones) simply the closest - the
                    # field boxes already keep us on the rock field
                    eclipse = [r for r in inside if r[4]]
                    pool = eclipse or inside
                    target = min(pool, key=lambda r: r[3])
                log(f"[walk] going to {'YELLOW ' if target[4] else ''}rock at "
                    f"({target[0]:.0f},{target[1]:.0f}), edge {gap(target, P):.0f}px away, "
                    f"{from_home(target, P):.0f}px from home{note}")
            else:
                # keep following the same rock: it moved on screen by as much as everything else
                # did (we measure that shift in scan), so look for it there
                sx, sy = _prev["shift"]
                target = (target[0] + sx, target[1] + sy) + tuple(target[2:])
                near = [r for r in rocks if math.hypot(r[0] - target[0], r[1] - target[1]) < T["track_px"]
                        and wanted(r)]
                if target[4] and near:
                    # heading for a yellow rock: a grey rock next to it isn't it. Taking the grey one
                    # as 'the target' made the next check send us to some other yellow rock, often
                    # across the field (going for a yellow 256px away, then off to one 703px away).
                    # A grey rock right where ours is = ours, its yellow just not seen this frame.
                    yel = [r for r in near if r[4]]
                    near = yel or [r[:4] + (True,) + r[5:] for r in near
                                   if math.hypot(r[0] - target[0], r[1] - target[1]) < T.get("track_same_px", 80)]
                elif not target[4]:
                    # heading for a grey rock: a yellow one next to it isn't it (a half-mined yellow
                    # taken as 'the target' ended 102 of a tester's 550 grey walks, 2026-12-08)
                    near = [r for r in near if not r[4]]
                if not near and target[4]:
                    # a yellow rock: there are few, so the nearest yellow one on screen is it
                    near = [r for r in rocks if r[4]]
                if not near:
                    misses += 1
                    if misses > T["track_misses"]:
                        snapshot(bgr, rocks, target, "lost it")
                        set_keys(set())
                        log("[walk] lost track of the rock")
                        lost_note(target, P)
                        return "lost", None
                    # keep heading for where it should be; it's probably just a missed frame
                    snapshot(bgr, rocks, target, f"target not seen ({misses})")
                    d = since_seen(seen_at)
                    dx, dy = target[0] + d[0] - P[0], target[1] + d[1] - P[1]
                    hold_toward(SECTOR_KEYS[sector_toward(dx, dy, sector)], target, P, seen_at)
                    wait(0.03)
                    continue
                misses = 0
                guess = target
                target = min(near, key=lambda r: math.hypot(r[0] - target[0], r[1] - target[1]))
                if tracking() and _prev.get("shift") != (0.0, 0.0):
                    # how far off the tracker's guess of where the rock would be was (in the log)
                    errs = _prev.setdefault("pred_err", [])
                    errs.append(math.hypot(target[0] - guess[0], target[1] - guess[1]))
                    del errs[:-500]
                if target[4] and half_mined_far(bgr, target):
                    # closer up it turns out to be half-mined already: pick another rock
                    set_keys(set())
                    log("[hunt] the yellow rock we're heading for is already half-mined - picking another")
                    return "lost", None
                if not target[4]:
                    # heading for a grey rock but a yellow one has come into view: yellow first
                    eclipse = [r for r in rocks if r[4] and allowed_rock(r, P) and not half_mined_far(bgr, r)]
                    if eclipse and T.get("mine") == "ore_hunt":
                        # only if it takes less time all in than the grey rock we're heading for
                        yel = yellow_spots(rocks)
                        mine_grey = rock_cost(target, yel)
                        costs = [(c, r) for r in eclipse for c in [rock_cost(r, yel)]
                                 if c is not None and mine_grey is not None and c < mine_grey]
                        eclipse = [min(costs, key=lambda cr: cr[0])[1]] if costs else []
                    if eclipse:
                        target = min(eclipse, key=lambda r: r[3])
                        log(f"[walk] a YELLOW rock came into view - going for it instead "
                            f"(edge {gap(target, P):.0f}px away)")
                        best, last_better, sidesteps = float("inf"), time.time(), 0
            # where the rock is NOW: the picture is a whole look old, and we kept walking
            d = since_seen(seen_at)
            dx, dy = target[0] + d[0] - P[0], target[1] + d[1] - P[1]
            g = gap_now(target, P, d)
            snapshot(bgr, rocks, target, f"walk gap {g:.0f}px")
            here = (target[0] + d[0], target[1] + d[1]) + target[2:3] + (g,) + target[4:]  # (mining: now)
            if g <= T["touch_px"]:
                set_keys(set())
                log(f"[walk] touching the rock (gap {g:.0f}px)")
                wait_for_reset(target)
                return "arrived", here
            if best < T["slow_zone_px"] and g > best + T.get("overshoot_px", 25):
                # it got close and is now further away again: we went past it (logged to find out
                # when it happens - the user sees it on the first rocks of a run, sometimes twice)
                passes = _prev.get("overshoots", 0) + 1
                _prev["overshoots"] = passes
                log(f"[walk] went past the rock (closest {best:.0f}px, now {g:.0f}px, rock "
                    f"#{sum(STATS.n.get(k, 0) for k in ('yellow', 'grey', 'half_left')) + 1 if STATS else '?'} of the run, "
                    f"{time.time() - start:.1f}s into the walk, keys {'+'.join(sorted(SECTOR_KEYS[sector]))})")
                snapshot(bgr, rocks, target, f"went past {best:.0f}->{g:.0f}px")
                best = g  # count the next pass separately
            if g < best - 3:
                best, last_better = g, time.time()
            elif g <= T["bump_px"] and time.time() - last_better > T["contact_s"]:
                # walking straight at it but it stopped getting closer: we've bumped into it
                set_keys(set())
                log(f"[walk] bumped into the rock (gap {g:.0f}px) - mining")
                wait_for_reset(target)
                return "arrived", here
            elif time.time() - last_better > T["stuck_s"]:
                moved = TRACK.moved_since(last_better) if tracking() else screen_moved(slid, last_better)
                stopped = _prev.get("tracker_stop")
                how = (f"gap {g:.0f}px; " + (f"we moved {moved:.0f}px" if moved is not None
                                             else "the tracker couldn't see how far we moved")
                       + f" in the last {time.time() - last_better:.1f}s, "
                       f"keys {'+'.join(sorted(SECTOR_KEYS[sector])) if sector is not None else 'none'}"
                       f", sent {'+'.join(sorted(_prev.get('sent_keys') or ())) or 'none'}"
                       + (f", tracker let go {time.time() - stopped[0]:.1f}s ago at {stopped[1]:.0f}px"
                          + (" (couldn't see)" if stopped[2] else "")
                          if stopped and stopped[0] > last_better else ""))
                stop_off()
                set_keys(set())
                if sidesteps < 2:
                    # something (a pillar, a wall) is in the way: step sideways, then try again
                    sidesteps += 1
                    side = 1 if sidesteps == 1 else -1  # first one way, then the other
                    log(f"[walk] blocked ({how}) - stepping around ({sidesteps}/2)")
                    step_toward(-dy * side, dx * side, T["sidestep_s"] * 1.5)
                    best, last_better = float("inf"), time.time()
                    continue
                log(f"[walk] can't get to this rock ({how}) - skipping it for a while")
                remember_mined(target, T["skip_s"], hide_all=True)
                return "stuck", None
            # optional sprint while far away (buffer zone between on and off, so Shift doesn't
            # flicker); off by default - with fast gear walking is plenty
            if T["sprint"] and g > T["sprint_on_px"]:
                key_down("shift")
            elif not T["sprint"] or g < T["sprint_off_px"]:
                key_up("shift")
            # another rock in the way: aim beside it instead (not in the last stretch: there the
            # bump/blocked handling already copes, and the target is right there)
            if g >= T["slow_zone_px"] and T.get("avoid_rocks", True):
                me_now = (P[0] - d[0], P[1] - d[1])  # wme_now we are now, in the picture we looked at
                way = steer_around(rocks, target, me_now, bgr.shape[1])
                if way is not None:
                    if going_round != way[1]:
                        going_round = way[1]
                        log(f"[walk] a rock in the way - going round it "
                            f"(passing it on our {'right' if way[1] > 0 else 'left'})")
                    dx, dy = way[0][0] - me_now[0], way[0][1] - me_now[1]
                else:
                    going_round = None
            # near the rock: always the direction closest to it. Keeping the old one until it's 30
            # degrees off (fine from afar, stops W/A/S/D flickering) made it slide past the rock's side.
            sector = sector_toward(dx, dy, sector if g >= T["slow_zone_px"] else None)
            if g < T["slow_zone_px"] and not tracking():
                # nearly there: short taps instead of holding, so a fast character can't slide
                # past the rock before we see that we've arrived (with the tracker, it lets go)
                set_keys(SECTOR_KEYS[sector])
                wait(T["tap_s"])
                set_keys(set())
                wait(0.03)
            else:
                hold_toward(SECTOR_KEYS[sector], target, P, seen_at)
                wait(0.03)
    finally:
        stop_off()
        set_keys(set())
        key_up("shift")


def press_into(scr, target, swing_px=None):
    """Walk into the rock in short taps until it stops getting closer: then we're really against
    it and facing it. (Stopping at 'touching' isn't enough - a fast character can slide past the
    rock, and pickaxe swings make the character look bigger, so a rock a step away looks touched.)
    With swing_px, it starts swinging (holds left click) as soon as the rock's edge is that close,
    so the last bit of walking in happens while already mining.
    Returns the rock, the direction we walked and when the swinging started (None = it didn't)."""
    best, still, facing, moved = float("inf"), 0, None, 0.0
    first, swung = None, None
    end = time.time() + T.get("press_max_s", 1.5)
    while time.time() < end:
        _, bgr = grab(scr)
        rocks = scan(bgr)
        P = player_px(bgr.shape)
        near = [r for r in rocks if gap(r, P) <= 2 * T["touch_px"] and wanted(r)]
        if not near:
            break
        target = min(near, key=lambda r: math.hypot(r[0] - target[0], r[1] - target[1]))
        if swung is None and swing_px is not None and gap(target, P) <= swing_px:
            mouse_down("left")
            swung = time.time()
        d = math.hypot(target[0] - P[0], target[1] - P[1])
        first = d if first is None else first
        if d < best - 3:
            best, still = d, 0
        else:
            still += 1
            if still >= 2:
                break  # pressed against it
        step_toward(target[0] - P[0], target[1] - P[1], T["nudge_s"])
        facing = sector_toward(target[0] - P[0], target[1] - P[1])
        wait(0.05)
    if first is not None and first - best > 10:
        log(f"[mine] walked into the rock ({first - best:.0f}px closer)")
    return target, facing, swung


@timed("hunt")
def hunt_check(hunt, bgr, target, now, scr=None):
    """Ask the ore hunt about the rock being mined. Returns (the hunt, or None once it's decided to
    finish the rock; 'half_left' if it's leaving the rock, else None)."""
    verdict = hunt.decide(bgr, target, now) if hunt else "wait"
    if verdict == "zoom":
        # a white-ghost (Ewalkerite) suspect: a sharp close-up. Its violet-pink horns are plain up
        # close (far out they're a few px, under the colour rule): if they're there, finish it
        hunt.zoomed = True
        suspect = hunt.ghost if hunt.ghost and hunt.ghost["suspect"] else None
        crop = ghost_closeup(scr, suspect, target) if scr is not None else None
        horns = ewalkerite_seen(crop) if "ewalkerite" in hunt_wanted() else None
        if crop is not None:
            kind, bands = closeup_kind(crop, _prev.get("closeup_mid"))
            hunt.kind = kind or ""
            log(f"[hunt] close-up violet: " + ", ".join(f"{k} {v}px" for k, v in bands.items())
                + f" - {kind or 'no violet ore'}")
        if horns:
            log(f"[hunt] the close-up shows a large white blob ({horns['white']}px) - Ewalkerite: finishing it"
                if "white" in horns else
                f"[hunt] the close-up shows a white ghost with violet-pink horns ({horns['pink']}px, "
                f"red {horns['red']}px) - Ewalkerite: finishing it")
            if STATS:
                STATS.count("hunt_kept")
                STATS.count("ewalkerite")
            _ore["tag"] = "_GHOST_KEPT_ewalkerite"
            _ore["kept_px"] = horns["pink"]  # checked against the pop-up once it breaks
            mouse_down("left")  # (in case it had stopped to look at half health)
            return None, None
        return hunt, None
    if hunt and hunt.half_at is not None and not hunt.looking:
        # half health: stop hitting while we look at the ores. Swinging on through the ~2 s of
        # looking took a rock so close to breaking that it broke anyway once we walked off.
        mouse_up("left")
        hunt.looking = True
    elif hunt and hunt.looking and hunt.half_at is None:
        hunt.looking = False  # a false alarm: it's still whole - swing again
        mouse_down("left")
    if verdict == "keep" and getattr(hunt, "ewalk", False):
        g = hunt.ghost
        log(f"[hunt] half health ({hunt.how}) - a white ore with pink beside it (white {g['px']}px, "
            f"pink {g['pink']}px, red {g['red']}px) - Ewalkerite: finishing it")
        if STATS:
            STATS.count("hunt_kept")
            STATS.count("ewalkerite")
        _ore["tag"], _ore["kept_px"] = "_KEPT_ewalkerite", g["pink"]
        mouse_down("left")
        return None, None
    if verdict == "keep":
        seen = getattr(hunt, "colour_at", None)
        log(f"[hunt] half health ({hunt.how}) - violet/pink on it ({hunt.colour}px"
            + (f", first seen {seen:.1f}s after half health" if seen is not None else "") + ")"
            + (f", the close-up says {hunt.kind}" if hunt.kind else "") + ": finishing it")
        if STATS:
            STATS.count("hunt_kept")
        # the close-up's ore in the folder name: kept rocks become labelled test samples
        _ore["tag"] = ("_GHOST" if hunt.zoomed else "") + "_KEPT" + (f"_{hunt.kind}" if hunt.kind else "")
        _ore["kept_px"] = hunt.colour  # checked against the pop-up once it breaks
        mouse_down("left")  # back to mining it
        return None, None
    if verdict == "leave":
        why = (f"the close-up says {hunt.kind}, not wanted" if hunt.kind
               else f"no wanted colour ({hunt.colour}px)")
        g = hunt.ghost
        white = (f" | whitest ore: brightness {g['bright']}, red by it {g['red']}px, pink {g.get('pink', 0)}px"
                 if g else " | no white ore")  # (to see what the Ewalkerite zoom trigger costs)
        seen = getattr(hunt, "colour_at", None)  # (look-time samples from left rocks too, for hunt_look_s)
        log(f"[hunt] half health ({hunt.how}) - {why}"
            + (f", colour first seen {seen:.1f}s after half health" if seen is not None else "")
            + f": leaving it half-mined{white}")
        if STATS:
            STATS.count("half_left")
        _ore["tag"] = (("_GHOST" if hunt.zoomed else "") + "_LEFT" + (f"_{hunt.kind}" if hunt.kind else "")
                       + ("_violet" if sum(hunt.bands.values()) >= 20 else ""))
        remember_left(target)  # (also by its map spot: doesn't drift)
        return hunt, "half_left"
    return hunt, None


def mine(scr, target):
    """Mine the rock (see _mine); with --record-ores, also closes this rock's close-up folder."""
    result = "stopped"
    _ore["popup_rows"] = None
    _ore.pop("kept_px", None)
    try:
        result = _mine(scr, target)
    finally:
        ore_record_done(None, result)
    if result == "mined":
        threading.Thread(target=loot_shot, args=(dict(scr.mon),), daemon=True).start()
        ore_popup_shot(scr)
        hunt_verdict()
    return result


def _mine(scr, target):
    """Hold left click and keep walking into the rock (so we face it and stay in reach) until
    it's gone from around the character. Returns mined / full / gave_up."""
    M = CFG["mining"]
    first_yellow = bool(target[4])  # what we walked up to (sparks can make grey look yellow)
    # already touching the rock: start swinging while walking the last bit into it, instead of
    # walking in first (saves ~1.4 s a rock). swing_gap_px -1 = walk in first, then swing.
    swing_px = T.get("swing_gap_px", 0)
    try:
        target, pressed_facing, swung = press_into(scr, target, swing_px if swing_px >= 0 else None)
    except BaseException:
        mouse_up("left")  # paused/stopped while walking in: don't leave the button held
        raise
    start = swung or time.time()  # mining time counts from the first swing
    hunt = Hunt(start) if first_yellow and T.get("mine") == "ore_hunt" else None
    gone, gone_since = 0, None
    closeups, backs = 0, 0  # frames in a row with the camera jumped in close; step-backs for it
    next_nudge = start  # first: a tiny step toward the rock so the character turns to face it
    first_step = True
    sizes, baseline, shrunk = [], None, 0  # the rock's size once we're next to it
    pop = {"prev": None, "new": [], "shrink": None}  # pick-up pop-up lines, for the [timing] line
    blocked, last_gap = 0, float("inf")
    heard_at, heard_seen = None, start + 0.5  # a break sound waiting for the screen to confirm it
    facing = pressed_facing  # direction (0-7) of our last step = the way the character faces
    next_reface = 0.0
    times = _prev.get("mine_times") or []
    # still whole well past this run's usual time: we may be swinging past it (a whole rock, but
    # not facing it - 45 s of air on 2026-12-08). Walking into a rock is what faces it
    redo_at = start + max(T.get("redo_min_s", 15.0), 1.3 * (float(np.median(times[-30:])) if len(times) >= 5 else 12.0))
    zoom_seen, zoom_s_seen = _prev.get("closeup_done"), _prev.get("closeup_s", 0.0)
    if swung:
        log(f"[mine] mining (swinging since {time.time() - swung:.1f}s ago, while walking in)")
    elif _prev.get("closeup"):
        # the camera went into the rock's ball on the way in: don't swing blind - the loop below
        # steps back, and swings once the rock is seen again
        log("[mine] the camera is inside the rock - not swinging until it's back out")
    else:
        wait(T["settle_s"])  # let a fast character come to rest before deciding where the rock is
        mouse_down("left")
        log("[mine] mining")
    try:
        while time.time() - start < M["max_mine_s"]:
            now = time.time()
            if _prev.get("closeup_done") != zoom_seen:
                # the ore hunt's close-up zoom just ended: the rock unseen, 'shrunk' or a loud sound
                # while zoomed in isn't it breaking (2026-12-07 18:05: 'heard it break and it shrank'
                # 1 s after zooming back out, and a rock kept for its Aidaite was left standing)
                zoom_seen = _prev.get("closeup_done")
                # (the walk-into-it-again timer: 02:01 on 2026-12-08 backed off a rock it was finishing
                # just because the 10 s zoom counted as mining time)
                redo_at += _prev.get("closeup_s", 0.0) - zoom_s_seen
                zoom_s_seen = _prev.get("closeup_s", 0.0)
                gone, gone_since, shrunk, heard_at = 0, None, 0, None
                if BREAK_LISTENER is not None:
                    heard_seen = BREAK_LISTENER.last_hit
            # a yellow rock the hunt is finishing for its ore: at half health its broken-open shell
            # often isn't seen as a rock, so 'unseen' or 'shrunk' alone isn't enough - only the
            # pop-up's new line (its drops), or a while longer (2026-12-07 17:46: called gone after
            # 1.6 s and left standing)
            kept = _ore.get("kept_px") is not None and not pop["new"]
            if BREAK_LISTENER is not None and BREAK_LISTENER.last_hit > heard_seen:
                heard_seen = BREAK_LISTENER.last_hit
                heard_at = now  # sounds like a break - only believe it if the screen agrees
            if heard_at and now - heard_at > T["break_confirm_s"]:
                log("[mine] loud sound but the rock is still whole - it was just a hit, mining on")
                heard_at = None
            gray, bgr = grab(scr)
            if stash_full(gray):
                return "full"
            rocks = scan(bgr)
            P = player_px(bgr.shape)
            # (in moon-only mode a yellow rock next to ours doesn't count: once ours breaks, it's
            # gone, even with a yellow one still touching us)
            near = [r for r in rocks if gap(r, P) <= 2 * T["touch_px"] and wanted(r)]
            pop_watch(pop, bgr, now - start, near, target, baseline)
            if near:
                gone, gone_since, closeups = 0, None, 0
                if "left" not in fm.HELD_BUTTONS and not (hunt and hunt.looking):
                    mouse_down("left")  # it's there after all (effects hid it): swing again
                # the rock we're mining = the nearby one closest to where it was
                target = min(near, key=lambda r: math.hypot(r[0] - target[0], r[1] - target[1]))
                ore_record(bgr, target, start, first_yellow)
                hunt, res = hunt_check(hunt, bgr, target, now, scr)
                if res:
                    return res
                # its normal size = median while standing next to it during the first moments
                if baseline is None:
                    if not first_step and gap(target, P) <= T["touch_px"]:
                        sizes.append(target[2])
                        if len(sizes) >= 4:
                            baseline = float(np.median(sizes))
                else:
                    # broken but its base is left behind: the 'rock' got much smaller
                    shrunk = shrunk + 1 if target[2] < T["base_area_frac"] * baseline else 0
                    if shrunk == 1:
                        pop["shrink"] = now - start
                    if shrunk >= (2 if heard_at else 3) and (not kept or shrunk >= T.get("kept_shrunk_frames", 45)):
                        how = "heard it break and it shrank to its base" if heard_at else "rock shrank to its base"
                        log(f"[mine] {how} - broken after {now - start:.1f}s")
                        remember_mined(target, size=baseline)
                        return "mined"
                snapshot(bgr, rocks, target, f"mining gap {gap(target, P):.0f}px")
                if T["push_while_mining"]:
                    set_keys(keys_toward(target[0] - P[0], target[1] - P[1]))
                elif time.time() >= next_nudge and (first_step or gap(target, P) > T["touch_px"]):
                    # first a tiny step toward the rock so the character faces it; after that only
                    # step if the rock is clearly not touching (adjusting while hitting it can
                    # turn the character off the rock and make it miss) - then step more firmly
                    # and more often, so stopping a bit short doesn't leave us swinging at air
                    short = not first_step
                    g_now = gap(target, P)
                    if short:
                        blocked = blocked + 1 if g_now >= last_gap - 3 else 0
                        last_gap = g_now
                    if short and blocked >= 3:
                        # stepping straight at it isn't working (something - e.g. a leftover
                        # base - is in the way): sidestep, then try again
                        log("[mine] blocked on the way to the rock - stepping around")
                        step_toward(-(target[1] - P[1]), target[0] - P[0], T["sidestep_s"])
                        facing = sector_toward(-(target[1] - P[1]), target[0] - P[0])
                        blocked = 0
                    else:
                        step_toward(target[0] - P[0], target[1] - P[1],
                                    T["close_step_s"] if short else T["nudge_s"])
                        facing = sector_toward(target[0] - P[0], target[1] - P[1])
                        if short:
                            log(f"[mine] not touching yet (gap {g_now:.0f}px) - stepping closer")
                    next_nudge = time.time() + (T["close_every_s"] if short else 1.0)
                    next_reface = time.time() + T["reface_every_s"]
                    first_step = False
                elif not first_step and time.time() >= next_reface:
                    # touching, but is the rock still in FRONT of us? If it's ended up in another
                    # direction (e.g. we slid past it), turn to face it. If it's in front, leave
                    # the character alone - adjusting while hitting makes it miss.
                    want = sector_toward(target[0] - P[0], target[1] - P[1])
                    if now >= redo_at and not kept:
                        log(f"[mine] still whole after {now - start:.0f}s - not facing it? backing off "
                            "and walking into it again")
                        step_toward(-(target[0] - P[0]), -(target[1] - P[1]), T.get("redo_back_s", 0.3))
                        step_toward(target[0] - P[0], target[1] - P[1], T.get("redo_in_s", 0.5))
                        facing = want
                        redo_at = now + T.get("redo_every_s", 10.0)
                    elif facing is not None and min((want - facing) % 8, (facing - want) % 8) >= 2:
                        log("[mine] the rock isn't in front of us - turning to face it")
                        step_toward(target[0] - P[0], target[1] - P[1], T["nudge_s"])
                        facing = want
                    next_reface = time.time() + T["reface_every_s"]
            elif _prev.get("closeup"):
                # the camera jumped in close (we walked into a yellow rock's ball and the camera
                # went through it; or under an overhang): we can't see the rock, so this is NOT
                # the rock breaking (it used to count as 'gone', and a hit sound then as 'heard it
                # break'). Stop swinging and step back a little, so the camera comes back out,
                # then carry on with the same rock. Only if that keeps happening, leave it.
                set_keys(set())
                if "left" in fm.HELD_BUTTONS:
                    mouse_up("left")
                closeups += 1
                if closeups >= T.get("closeup_back_frames", 2):
                    closeups = 0
                    backs += 1
                    step_toward(P[0] - target[0], P[1] - target[1], T.get("closeup_back_s", 0.2))
                    if backs > T.get("closeup_max_backs", 3):
                        log("[mine] the camera keeps going into this rock - leaving it for a while")
                        remember_mined(target, T["skip_s"], hide_all=True)
                        if STATS:
                            STATS.count("closeup_skip")
                        return "closeup"
                    log("[mine] the camera went into the rock (too close) - stepping back a little")
            else:
                # the ore hunt keeps watching the rock's last spot: when its shell breaks open it
                # can stop looking like a rock for a while, and without this the hunt never got
                # to decide and the rock was mined all the way
                if hunt and hunt.half_at is None and gone_since and                         now - gone_since >= T.get("hunt_unseen_half_s", 1.0):
                    # out of sight before the hunt saw its shell break: the broken-open shell. Look
                    # at its ores now (2026-12-08 01:01: called gone after 5.8 s, never checked)
                    hunt.half_at, hunt.how = now, "it went out of sight - its shell broke open?"
                if hunt:
                    ore_record(bgr, target, start, first_yellow)
                    hunt, res = hunt_check(hunt, bgr, target, now, scr)
                    if res:
                        return res
                closeups = 0
                set_keys(set())
                # stop swinging while we make sure it's gone: after a break this used to be 2-3 s
                # of hitting the air. If the rock shows up again, swinging starts again.
                # (not a rock we're finishing: it's most likely still there, unrecognised)
                if "left" in fm.HELD_BUTTONS and not kept:
                    mouse_up("left")
                elif kept and "left" not in fm.HELD_BUTTONS:
                    mouse_down("left")
                gone += 1
                gone_since = gone_since or now
                snapshot(bgr, rocks, None, f"rock not seen ({gone})")
                # unseen for a few checks AND long enough (frames come quickly now: a moment of
                # mining effects covering the rock mustn't count as it breaking)
                if heard_at:
                    done = gone >= 2
                else:
                    done = gone >= T["gone_checks"] and now - gone_since >= T.get("gone_min_s", 2.0)
                if kept:
                    done = done and now - gone_since >= T.get("kept_gone_s", 15.0)  # (they broke 4-14 s after the decision)
                if hunt and not pop["new"]:
                    done = False  # a yellow rock the hunt hasn't decided on: not gone until it has
                                  # (or its drops show in the pop-up: it really broke)
                if done:
                    how = "heard it break and it's gone" if heard_at else "rock gone"
                    log(f"[mine] {how} after {time.time() - start:.1f}s")
                    remember_mined(target, size=max(baseline or 0, target[2]))
                    return "mined"
            wait(0.25)
        log(f"[mine] still there after {M['max_mine_s']}s - giving up on it")
        remember_mined(target, T["skip_s"], hide_all=True)
        return "gave_up"
    finally:
        set_keys(set())
        mouse_up("left")
        pop_log(pop, start, gone_since, heard_at)


# --------------------------------------------------------------------------- selling
TS = CFG["topdown_sell"]
SHED = {"x": None, "y": None}  # where the seller's door spot is, relative to home
_SELLER = None


@timed("stall")
def find_shed(bgr, ignore_px=None):
    """The seller's stall seen from above: its big pink roof. The camera never turns sideways,
    so the stall always lies the same way, with its door at the LOWER end of the roof.
    Returns the spot just in front of the door (screen px), or None."""
    H0, W0 = bgr.shape[:2]
    s = REF_W / W0
    f = cv2.resize(bgr, (REF_W, int(round(H0 * s))), interpolation=cv2.INTER_AREA)
    hsv = cv2.cvtColor(f, cv2.COLOR_BGR2HSV)
    h, sat, v = hsv[..., 0], hsv[..., 1], hsv[..., 2]
    pink = (((h >= 160) | (h <= 6)) & (sat > 50) & (v > 90)).astype(np.uint8)
    H, W = f.shape[:2]
    top, bottom = int(T["hud_top"] * H), int(T["hud_bottom"] * H)
    # the top HUD (menu buttons, title, boosts banner) only covers the left 2/3: on the right,
    # where the stall usually is while mining, the roof may reach right up to the top
    hud_right = int(T.get("hud_top_right_frac", 0.65) * W)
    pink[:top, :hud_right] = 0
    pink[bottom:] = 0
    # the bottom-left corner shows a pop-up for each ore you pick up; rare ores (Iavertite) get a
    # red-pink one, a filled oblong just like the roof - once read as the stall, it moved 'home'
    # next to the boss arena. The real stall is never down there while mining.
    pop = T.get("pickup_popups", [0.22, 0.55])  # [right edge, top edge] as screen fractions
    pink[int(pop[1] * H):, :int(pop[0] * W)] = 0
    # our own character can glow red: nothing around it counts as the roof (a smaller patch
    # when we know we're right by the stall, or the patch would hide the roof itself)
    r = ignore_px if ignore_px is not None else TS["roof_ignore_self_px"] * ZOOM["z"]
    cv2.circle(pink, (int(T["player_xy"][0] * W), int(T["player_xy"][1] * H)), int(r), 0, -1)
    pink = cv2.morphologyEx(pink, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    n, lab, stats, cent = cv2.connectedComponentsWithStats(pink)
    _shed_geo["partial"] = None
    found = None
    for i in sorted(range(1, n), key=lambda i: -stats[i][4]):
        x, y, w, h, a = stats[i]
        if a < TS["roof_partial_min_px"]:
            break
        top_here = top if x < hud_right else 0
        if x <= 2 or y <= top_here + 2 or x + w >= W - 2 or y + h >= bottom - 2:
            # cut off by the screen edge: its shape can't be trusted yet - just head toward it
            if _shed_geo["partial"] is None:
                _shed_geo["partial"] = (float(cent[i][0] / s), float(cent[i][1] / s))
            continue
        if a < TS["roof_min_px"]:
            continue
        ys, xs = np.nonzero(lab == i)
        (rx, ry), (rw, rh), _ = cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))
        fill = a / max(1.0, rw * rh)
        aspect = max(rw, rh) / max(1.0, min(rw, rh))
        if fill >= TS["roof_min_fill"] and 1.15 <= aspect <= 3.5:  # a filled, oblong roof
            found = (xs, ys)
            break
    if found is None:
        return None
    xs, ys = found
    (cx, cy), (w, h_), ang = cv2.minAreaRect(np.column_stack([xs, ys]).astype(np.float32))
    box = cv2.boxPoints(((cx, cy), (w, h_), ang))
    # the two short edges' midpoints = the roof's two ends; the door is at the lower one
    edges = [(box[k], box[(k + 1) % 4]) for k in range(4)]
    edges.sort(key=lambda e: np.hypot(*(e[0] - e[1])))
    front_edge = max(edges[:2], key=lambda e: (e[0][1] + e[1][1]) / 2)
    front = (front_edge[0] + front_edge[1]) / 2
    out = front - np.array([cx, cy])
    out /= (np.linalg.norm(out) or 1)
    door = front + out * TS["door_offset_px"] * ZOOM["z"]
    _shed_geo["last"] = {  # all in screen px
        "front": front / s, "out": out, "perp": np.array([-out[1], out[0]]),
        "width": float(np.hypot(*(front_edge[0] - front_edge[1]))) / s,  # stall size on screen
        "box": box / s, "center": np.array([cx, cy]) / s,
        "front_corners": [front_edge[0] / s, front_edge[1] / s],
    }
    return float(door[0] / s), float(door[1] / s)


_shed_geo = {"last": None, "partial": None}


def shed_geometry(bgr, ignore_px=None):
    """find_shed, but returning the roof's shape: front (door end) point, outward direction,
    corners - all in screen px. None if the stall isn't in view."""
    _shed_geo["last"] = None
    if ignore_px is None:
        return _shed_geo["last"] if find_shed(bgr) else None
    # right by the stall: our red glow can touch the roof and merge with it into a shape that
    # doesn't look like a roof - try a few sizes of 'ignore around us' patch, smallest first
    big = TS["roof_ignore_self_px"] * ZOOM["z"]
    partial = None
    for r in (ignore_px, ignore_px * 1.8, ignore_px * 2.7, big):
        if find_shed(bgr, min(r, big)):
            return _shed_geo["last"]
        partial = partial or _shed_geo.get("partial")
    _shed_geo["partial"] = partial
    return None


def near_ignore_px():
    """The small 'ignore our glow' patch to use right by the stall (2000-wide px)."""
    return TS.get("roof_ignore_near_px", 35) * ZOOM["z"]


def stall_on_screen_dist(P):
    """How far (screen px, at the current zoom) the remembered door spot is from us."""
    if SHED["x"] is None:
        return float("inf")
    return math.hypot(SHED["x"] - WORLD["x"], SHED["y"] - WORLD["y"]) * ZOOM["z"]


def crosses(box, a, b, margin):
    """Does the straight walk from a to b pass through the stall (box grown by margin)?"""
    c = box.mean(axis=0)
    grown = np.array([c + (p - c) * (1 + margin / max(1.0, np.linalg.norm(p - c))) for p in box],
                     np.float32)
    for t in np.linspace(0.05, 0.95, 19):
        p = a + (b - a) * t
        if cv2.pointPolygonTest(grown, (float(p[0]), float(p[1])), False) >= 0:
            return True
    return False


_EPROMPT = None


def name_screen_k(gray):
    """'Greedy Cey' floats over the stall, so on screen it's sized like the world: by the screen's
    HEIGHT. The picture was taken on a 1800-tall screen: on a 976-tall window the same zoom
    shows it at about half the size (a tester's failed sell: the name, plain to see at 0.49x
    the picture, was too small for every size tried, so it zoomed in too far and lost it)."""
    return gray.shape[0] / fm.MADE_ON_SCREEN[1]


def name_scales(base, gray):
    """The name sizes to try (base: sizes on the 1800-tall screen) for this screen. Never under
    0.3x the picture (52 px wide): smaller than that, any bit of white text matched it (0.17x
    'names' on the tester's 976-tall frames, one with the stall not even in view)."""
    r = name_screen_k(gray)
    floor = TS.get("name_min_scale", 0.3)
    if abs(r - 1) <= 0.03:  # the screen the pictures were made on: exactly the sizes as always
        return [s for s in base if s >= floor]
    # another screen: small names only match within ~3% of their real size (the tester's name at
    # 0.36x scored 0.76, at 0.35x under 0.7), so try sizes 4% apart over the same range. And not
    # under 0.4x (69 px): at 0.36x the bright things on the stall's counter scored 0.71 too, as
    # high as the real name - one more zoom step makes the real one big and clear (0.85+)
    floor = TS.get("name_min_scale_other", 0.4)
    lo, hi = max(floor, min(base) * r), max(base) * r
    out = []
    s = lo
    while s <= hi * 1.001:
        out.append(round(s, 3))
        s *= 1.04
    return out


def seller_visible(gray):
    global _SELLER
    if _SELLER is None:
        _SELLER = fm.load_templates("templates/seller_name.png")
    # only the middle of the screen (the stall is right in front of us by now), at half
    # resolution: fast enough to check between quick zoom steps
    return fm.match(gray, _SELLER, TS["name_region"], TS["name_threshold"],
                    name_scales([0.6 + 0.08 * i for i in range(12)], gray), None, TS["name_detect_scale"], 185)


def name_tag(gray):
    """'Greedy Cey' name tag anywhere around the middle of the screen, also when it's small
    (only a little zoomed in). Its x is exactly where the seller stands."""
    global _SELLER
    if _SELLER is None:
        _SELLER = fm.load_templates("templates/seller_name.png")
    scales = name_scales([0.33 + 0.03 * i for i in range(10)] + [0.65 + 0.08 * i for i in range(10)], gray)
    return fm.match(gray, _SELLER, TS.get("tag_region", [0.3, 0.15, 0.7, 0.62]), TS["name_threshold"],
                    scales, None, 1.0, 185)


def on_ref_screen(gray):
    """Is this the screen size the pictures were made on (1800 tall)? There, the seller checks
    work exactly as they always have."""
    return abs(name_screen_k(gray) - 1) <= 0.03


def e_scales(name, gray):
    """Sizes to look for the E prompt at. On the screen the pictures were made on, it's sized like
    'Greedy Cey' (name width / 173 = how zoomed in). But the E box has its own screen size, hardly
    tied to the zoom: on a tester's 1920x976 window it was 0.79-0.85x the picture at every zoom
    while the name was half size. So on other screens fixed sizes are tried too."""
    k = name["w"] / 173
    own = [k * f for f in (0.8, 0.9, 1.0, 1.1, 1.2)]
    if on_ref_screen(gray):
        return own
    return own + [s for s in TS.get("e_fixed_scales", [0.7, 0.8, 0.9, 1.0, 1.1, 1.2])
                  if all(abs(s - o) > 0.04 for o in own)]


def e_prompt_count(gray, name):
    """How many separate E prompt boxes are on screen (sized like the one under Cey's name).
    More than one = a potion stand's prompt is up too, and E might open the wrong one."""
    global _EPROMPT
    if _EPROMPT is None:
        _EPROMPT = fm.load_templates("templates/e_prompt.png")
    hits = fm.match(gray, _EPROMPT, [0.0, 0.05, 1.0, 0.86], TS["e_threshold"],
                    e_scales(name, gray), None, TS["name_detect_scale"],
                    peaks=6, return_all=True) or []
    spots = []
    for h in sorted(hits, key=lambda h: -h["score"]):
        if all(math.hypot(h["x"] - x, h["y"] - y) > h["w"] for x, y in spots):
            spots.append((h["x"], h["y"]))
    return len(spots)


def seller_ready(gray):
    """'Greedy Cey' with the E prompt box directly under it = pressing E talks to the seller
    (not the potion shop). Returns the name match, or None."""
    global _EPROMPT
    name = seller_visible(gray)
    if not name:
        return None
    if _EPROMPT is None:
        _EPROMPT = fm.load_templates("templates/e_prompt.png")
    H, W = gray.shape
    # the E box is normally right under the name, but can sit a bit off to the side; the potion
    # stands' prompts are much further away than this
    dx, below = TS["e_side_names"] * name["w"], TS["e_below_names"] * name["w"]
    if not on_ref_screen(gray):
        # other screens: the name shrinks with the screen but the E box hardly does. Cey's E may
        # sit where it may on the 1800-tall screen (centre up to ~1 name width below the name,
        # ~2/3 to the side), plus room for the box's own size. On the tester's window the
        # potion stand's E sat 1.65 name widths below: still outside
        # (on the 1800-tall screen the E box is 0.45 x 0.42 name widths, so its centre could be
        # up to 0.9-0.225 to the side and 1.2-0.21 below)
        t = _EPROMPT[0][1]
        ew, eh = 0.9 * t.shape[1], 0.9 * t.shape[0]
        dx = (TS["e_side_names"] - 0.225) * name["w"] + ew / 2
        below = (TS["e_below_names"] - 0.21) * name["w"] + eh / 2
    region = [(name["x"] - dx) / W, (name["y"] - 0.2 * name["h"]) / H,
              (name["x"] + dx) / W, (name["y"] + below) / H]
    region = [max(0.0, region[0]), max(0.0, region[1]), min(1.0, region[2]), min(1.0, region[3])]
    e = fm.match(gray, _EPROMPT, region, TS["e_threshold"], e_scales(name, gray), None, TS["name_detect_scale"])
    return name if e else None


def go_to_door(scr, on_front=None):
    """Get in front of the seller, the way you'd do it by hand:
    1. walk to a spot well in FRONT of the door (around the front corner if the straight way
       would cut through the stall);
    2. creep straight in from the front, staying centred on the door, until almost touching
       the stall (close enough, or it stops moving because we bumped into it)."""
    end = time.time() + TS["walk_timeout_s"]
    sector, phase, lost_n = None, "front", 0
    blind = {"best": float("inf"), "t": time.time()}  # progress while walking in without the roof
    best, last_better = float("inf"), time.time()

    travel = {"best": float("inf"), "t": time.time(), "side": 1}

    def move(vx, vy, tap, unstick=True, goal_kind=None):
        nonlocal sector
        if goal_kind != travel.get("kind"):  # heading somewhere new: start measuring afresh
            travel.update(kind=goal_kind, best=float("inf"), t=time.time())
        # something (a rock, a pillar) in the way? If we stop getting closer, step around it
        d = math.hypot(vx, vy)
        if not unstick or tap or d < TS.get("unstick_min_px", 250) * ZOOM["z"]:
            # close to the goal we tap slowly - that isn't being stuck, and stepping sideways
            # here just walks us into the stall's wall
            travel["best"], travel["t"] = min(travel["best"], d), time.time()
        elif d < travel["best"] - 8:
            travel["best"], travel["t"] = d, time.time()
        elif time.time() - travel["t"] > TS["unstick_s"]:
            log(f"[sell] something's in the way ({d:.0f}px to go) - stepping around it")
            s = travel["side"]
            step_toward(-vy * s, vx * s, T["sidestep_s"] * 1.5)
            travel["side"] = -s  # next time try the other side
            travel["best"], travel["t"] = float("inf"), time.time()
            return
        sector = sector_toward(vx, vy, sector)
        set_keys(SECTOR_KEYS[sector])
        if tap == "slow":  # creeping up to the wall: tiny steps, and stop in between
            wait(TS.get("creep_tap_s", 0.05)); set_keys(set()); wait(TS.get("creep_pause_s", 0.2))
        elif tap:
            wait(T["tap_s"]); set_keys(set()); wait(0.05)
        else:
            wait(0.03)

    try:
        while time.time() < end:
            gray, bgr = grab(scr)
            scan(bgr)  # keeps track of where we are
            P = np.array(player_px(bgr.shape))
            if phase == "up":
                # moving to right below 'Greedy Cey' (only its name tag matters now: no E
                # prompt checks yet - a potion stand's E could be mistaken for Cey's)
                set_keys(set())
                keys = {"w"}
                tag = name_tag(gray)
                if tag is None:
                    # can't see 'Greedy Cey' this frame: wait a moment and look again. Lost for a
                    # while after seeing it = we're right under it: go zoom in and interact.
                    blind["miss"] = blind.get("miss", 0) + 1
                    if blind["miss"] >= TS.get("lost_frames", 4):
                        if time.time() - _prev.get("safety_moved", 0) < TS.get("safety_lost_s", 4):
                            # the safety walked us off (a tester's arena false alarm): we're not
                            # under Cey, we're somewhere else - zooming in there finds nothing
                            log("[sell] lost sight of 'Greedy Cey' after the safety moved us - not at the stall")
                            return False
                        log("[sell] lost sight of 'Greedy Cey' - must be right below it: zooming in")
                        return True
                    wait(0.1)
                    continue
                blind["miss"] = 0
                # Walking in under the stall's eaves makes the camera jump in (the eaves block
                # its view line), so 'Greedy Cey' suddenly looks much bigger. That only happens
                # in the right spot: stop walking and zoom in step by step from here. (Don't
                # press E yet - the jump comes and goes, and the E prompt isn't steady.)
                ws = blind.setdefault("widths", [])
                if len(ws) >= 3:
                    usual = float(np.median(ws[-6:]))
                    if tag["w"] > TS.get("eaves_jump", 1.3) * usual:
                        log(f"[sell] the camera jumped in ('Greedy Cey' {usual:.0f} -> {tag['w']:.0f}px wide: "
                            "under the eaves) - in the right spot: zooming in from here")
                        return True
                ws.append(tag["w"])
                # 'Greedy Cey' is right above the seller: line up under it FIRST (sideways taps
                # only), then go up until right below it. Past it? Step back down.
                dx, dy = tag["x"] - P[0], P[1] - tag["y"]
                w = tag["w"]
                stand = TS.get("stand_below_names", 0.9) * w
                left = dy - stand  # how far still to go up
                if abs(dx) > TS.get("tag_x_tol_names", 0.25) * w:
                    keys, far = {"d" if dx > 0 else "a"}, abs(dx) / w
                elif dy < 0:
                    keys, far = {"s"}, 0.0
                elif left <= 0:
                    log(f"[sell] right below 'Greedy Cey' ({dx:+.0f} sideways, {dy:.0f} below) - zooming in")
                    return True
                else:
                    far = left / w
                # going back and forth (a/d or w/s, overshooting a tiny target)? Then we're as
                # close as this gets: zoom in from here. The wiggling kept the picture moving, so
                # it never counted as stuck and went on for the whole 25 s; zooming in from where
                # it stood then found the E prompt within 3 s.
                k_now = next(iter(keys))
                k_last = blind.get("last_key")
                close = left <= TS.get("flip_near_names", 2.0) * w  # far off, keep walking
                if close and k_last and k_last != k_now and {k_last, k_now} in ({"a", "d"}, {"w", "s"}):
                    blind["flips"] = blind.get("flips", 0) + 1
                    if blind["flips"] >= TS.get("up_max_flips", 3):
                        log(f"[sell] going back and forth below 'Greedy Cey' ({dx:+.0f} sideways, "
                            f"{left:.0f} to go) - close enough: zooming in from here")
                        return True
                blind["last_key"] = k_now
                note = f"sell: to right below 'Greedy Cey' ({dx:+.0f} sideways, {left:.0f} to go)"
                # still getting closer: keep going, however long the walk takes
                if left < blind["best"] - 3:
                    blind["best"] = left
                    end = max(end, time.time() + 8)
                if keys != {"w"}:
                    blind["t"] = time.time()  # lining up sideways isn't being stuck
                # moving at all? (how far the picture slid since the last frame)
                if math.hypot(*_prev.get("shift", (0.0, 0.0))) > TS.get("up_moving_px", 3.0):
                    blind["t"] = time.time()
                elif time.time() - blind["t"] > TS.get("up_stuck_s", 1.5):
                    log("[sell] not moving any more - up against the stall")
                    return True
                snapshot(bgr, [], None, note)
                # longer steps while far, short taps with pauses when close
                tap = min(TS.get("far_tap_s", 0.25), max(TS.get("creep_tap_s", 0.03),
                                                         far * TS.get("tap_per_name_s", 0.04)))
                set_keys(keys)
                wait(tap)
                set_keys(set())
                wait(TS.get("creep_pause_s", 0.3) if far < 1.5 else 0.05)
                continue
            near = stall_on_screen_dist(P) < TS.get("near_stall_px", 700) * ZOOM["z"]
            geo = shed_geometry(bgr, near_ignore_px() if near else None)
            part = _shed_geo.get("partial")
            if part is not None:
                # only trust a cut-off piece where the stall should be: near where we last saw
                # it, or (never seen yet) in the upper part of the screen - the stall is up there
                if SHED["x"] is not None:
                    z = ZOOM["z"]
                    ex, ey = P[0] + (SHED["x"] - WORLD["x"]) * z, P[1] + (SHED["y"] - WORLD["y"]) * z
                    if math.hypot(part[0] - ex, part[1] - ey) > TS["partial_near_px"] * z:
                        part = None
                elif part[1] > 0.5 * bgr.shape[0]:
                    part = None
            if geo is None and part:
                # the roof is cut off at the screen edge: walk toward it until it's fully in view
                px_, py_ = part
                snapshot(bgr, [], None, "sell: stall at the screen edge - bringing it into view")
                move(px_ - P[0], py_ - P[1], False, goal_kind="stall edge")
                continue
            if geo is None and near:
                # right by where the stall should be, but can't see it (standing under its roof,
                # or the camera clipped into it): don't charge on - step back out the front
                snapshot(bgr, [], None, "sell: too close to the stall to see it - stepping back")
                move(0, 1, True, unstick=False)
                continue
            if geo is None:
                # stall not in view: head for where we last saw it (or home, then look)
                if SHED["x"] is not None:
                    vx, vy = SHED["x"] - WORLD["x"], SHED["y"] - WORLD["y"]
                else:
                    vx, vy = -WORLD["x"], -WORLD["y"]
                snapshot(bgr, [], None, "sell: looking for the stall")
                move(vx, vy, False, goal_kind="remembered stall")
                continue
            s = REF_W / bgr.shape[1]
            door = geo["front"] + geo["out"] * TS["door_offset_px"] * ZOOM["z"] / s
            stall_seen(door, P)
            u = geo["width"]                   # distances are in stall widths: zoom-proof
            if phase == "front":
                # a spot straight BELOW the stall's front (the door), at normal zoom
                D = geo["front"] + np.array([0.0, TS["door_offset_px"] * ZOOM["z"] / s])
                F = D + np.array([0.0, TS.get("below_w", 1.0) * u])
                off = P - F
                if (abs(off[0]) <= TS.get("below_x_tol_w", 0.2) * u
                        and abs(off[1]) <= TS.get("below_y_tol_w", 0.35) * u):
                    set_keys(set())
                    log("[sell] below the stall - zooming in until 'Greedy Cey' is visible")
                    if _shed_geo.get("normal_width") is None and ZOOM["z"] == 1.0:
                        # how wide the roof looks at your zoom (the run's first trip): after the
                        # sale, zoom back until it looks this wide again
                        _shed_geo["normal_width"] = u
                        log(f"[sell] the stall's roof is {u:.0f}px wide at your zoom")
                        # the rock map's ruler: its positions are px at YOUR zoom, this turns
                        # them into stall widths, the same whatever the zoom (2000-wide px)
                        map_log("roof", f"0,0,{u * bgr.shape[1] / REF_W:.1f}")
                    if _shed_geo.get("ref_angle") is None and ZOOM["z"] == 1.0:
                        # remember which way the roof points with your camera as you set it (the
                        # first trip of the run): after selling, the camera is turned back to match
                        _shed_geo["ref_angle"] = roof_angle(scr, 5)
                        if _shed_geo["ref_angle"] is not None:
                            log(f"[sell] camera reference: stall roof at {_shed_geo['ref_angle']:.1f} degrees"
                                + (f" (using the saved {TS['camera_ref_deg']} instead)"
                                   if TS.get("camera_ref_deg") is not None else
                                   " - if the camera is perfectly lined up right now, put this "
                                   "number in topdown_sell.camera_ref_deg to use it every run"))
                    if on_front is not None:
                        # zoom in one step at a time until 'Greedy Cey' is readable
                        n, tag = 0, None
                        while n < TS.get("tag_zoom_max", 10):
                            g_, _ = grab(scr)
                            tag = name_tag(g_)
                            if tag is not None:
                                break
                            zoom_step(TS["zoom_in_key"])
                            n += 1
                            wait(TS.get("wall_zoom_settle_s", 0.25))
                        log(f"[sell] zoomed in {n} steps - " + ("'Greedy Cey' visible" if tag
                            else "still can't read 'Greedy Cey'"))
                        # how much did that zoom? From the stall's size (reliable, unlike ours)
                        wait(0.3)
                        _, b2 = grab(scr)
                        g2 = shed_geometry(b2, near_ignore_px())
                        z = (g2["width"] / u) if g2 is not None else 0.0
                        if not 1.05 <= z <= 2.5:  # couldn't measure sensibly: a typical value
                            z = TS.get("pre_zoom_guess", 1.3)
                        # then zoom in some more before walking up to the front: closer up, the
                        # walk under 'Greedy Cey' is steered much more precisely
                        more = 0
                        if tag is not None:
                            per_step = z ** (1.0 / n) if n else TS.get("zoom_per_step_guess", 1.1)
                            for _ in range(TS.get("zoom_more_steps", 3)):
                                zoom_step(TS["zoom_in_key"])
                                wait(TS.get("wall_zoom_settle_s", 0.25))
                                g_, _ = grab(scr)
                                if name_tag(g_) is None:  # too far in: 'Greedy Cey' went out of view
                                    zoom_step(TS["zoom_out_key"])
                                    wait(TS.get("wall_zoom_settle_s", 0.25))
                                    break
                                more += 1
                            if more:
                                n += more
                                _, b2 = grab(scr)
                                g2 = shed_geometry(b2, near_ignore_px())
                                z2 = (g2["width"] / u) if g2 is not None else 0.0
                                # measured if the whole roof is still in view, else worked out from
                                # how much each of the earlier steps zoomed
                                z = z2 if z <= z2 <= 4.0 else z * per_step ** more
                                log(f"[sell] zoomed in {more} more steps before walking up")
                        on_front(n)  # (sell() counts the steps, to zoom back out by as many)
                        on_front = None
                        set_zoom(z, b2.shape)
                        log(f"[sell] zoomed in {z:.2f}x")
                    phase = "up"
                    _shed_geo["in_dir"] = np.array([0.0, -1.0])  # 'toward Cey' = straight up
                    blind.update(best=float("inf"), t=time.time(), go_t=time.time())
                    end = max(end, time.time() + TS.get("up_timeout_s", 25))  # time for the slow walk
                    continue
                goal, kind = F, "front"
                if abs(P[0] - F[0]) > TS.get("column_x_w", 0.3) * u:
                    # not under the stall yet: first go to a spot further BELOW it, so we always
                    # come up to the stall from below (never sideways along the potion stands)
                    goal, kind = F + np.array([0.0, TS.get("approach_below_w", 1.2) * u]), "under"
                if crosses(geo["box"], P, F, TS["stall_margin_px"] * ZOOM["z"]):
                    # the straight way cuts through the stall: go round its nearest front corner
                    c = min(geo["front_corners"], key=lambda q: np.linalg.norm(P - q))
                    away = (c - geo["center"]) / (np.linalg.norm(c - geo["center"]) or 1)
                    goal, kind = c + away * TS["corner_margin_px"] * ZOOM["z"], "corner"
                v = goal - P
                snapshot(bgr, [], None, f"sell: to below the stall ({np.linalg.norm(P - F):.0f}px)")
                dist = np.linalg.norm(v)
                tap = "slow" if kind == "front" and dist < 0.6 * u else dist < 150 * ZOOM["z"]
                move(v[0], v[1], tap, goal_kind=kind)
        if phase == "up":
            log("[sell] slow walk took too long - zooming in on Cey from here")
            problem("slow_walk_to_seller", scr, "walking up to Greedy Cey took too long", phone=False)
            return True
        log("[sell] couldn't reach the seller")
        return False
    finally:
        set_keys(set())


def measure_self(scr, frames=4):
    """Our character's size on screen right now (tells how far zoomed out we are)."""
    vals = []
    SELF_RAW.clear()  # only count what we see from now on (not from before a zoom change)
    for _ in range(frames):
        _, bgr = grab(scr)
        find_rocks(bgr)
        if SELF_RAW:
            vals.append(SELF_RAW[-1])
        wait(0.1)
    return float(np.median(vals)) if vals else None


def zoom_step(key, n=1):
    for _ in range(n):
        key_down(key); wait(TS["zoom_step_s"]); key_up(key)
        wait(TS["zoom_pause_s"])


def match_zoom_to_stall(scr):
    """Zooming back out by as many steps as we zoomed in can overshoot: right under the stall's
    eaves some zoom-in steps do nothing (the camera is already as close as it goes), so after a
    sale the camera sat ~20% further out than before. Zoom in or out a step at a time until the
    stall's roof is as wide as it was at your zoom on the first trip."""
    ref = _shed_geo.get("normal_width")
    if not ref or not TS.get("zoom_match_stall", True):
        return
    tol = TS.get("zoom_stall_tol", 0.05)
    for _ in range(TS.get("zoom_stall_max_steps", 4) + 1):
        widths = []
        for _ in range(3):
            _, bgr = grab(scr)
            g = shed_geometry(bgr, near_ignore_px())
            if g is not None:
                widths.append(g["width"])
            wait(0.08)
        if not widths:
            log("[sell] can't see the whole stall roof - leaving the zoom as it is")
            return
        ratio = float(np.median(widths)) / ref
        if not 0.7 <= ratio <= 1.4:
            # far more than a few zoom steps off: a bad reading (e.g. the eaves pulling the
            # camera in right by the door) - don't act on it
            log(f"[sell] the roof looks {ratio:.2f}x as wide as before - not trusting that, leaving the zoom")
            return
        if ratio < 1 - tol:
            log(f"[sell] zoomed out too far (roof {ratio:.2f}x as wide as before) - zooming in a step")
            zoom_step(TS["zoom_in_key"])
        elif ratio > 1 + tol:
            log(f"[sell] still zoomed in a bit (roof {ratio:.2f}x as wide as before) - zooming out a step")
            zoom_step(TS["zoom_out_key"])
        else:
            log(f"[sell] zoom back to how it was (roof {ratio:.2f}x as wide as before)")
            return
        wait(0.3)
    log("[sell] couldn't quite match the zoom from before")


def restore_camera(scr, zoom_steps, size_before):
    """Back to straight down, then zoom out by as many steps as we zoomed in, then fine-tune
    until the character is the same size on screen as before the trip (= the same zoom).
    The camera is never turned sideways."""
    log("[sell] putting the camera back (straight down, same zoom as before)")
    if TS["tilt_method"] == "drag":
        # hold right mouse and drag fully down: the camera's tilt stops at its limit (straight down)
        right_drag(scr, 0, int(TS["tilt_drag_px"]))
    else:
        key_down(TS["tilt_key"]); wait(TS["tilt_hold_s"]); key_up(TS["tilt_key"])
    zoom_step(TS["zoom_out_key"], zoom_steps)
    wait(0.5)
    _, bgr = grab(scr)
    set_zoom(1.0, bgr.shape)  # (before measuring the roof: the patch ignored around us scales with it)
    match_zoom_to_stall(scr)
    if size_before and TS.get("zoom_fine_tune", False):
        for _ in range(TS["max_zoom_fix_steps"]):
            now = measure_self(scr)
            if now is None:
                break
            ratio = now / size_before
            if ratio > 1 + TS["zoom_match_tol"]:
                zoom_step(TS["zoom_out_key"])  # character looks bigger: still too zoomed in
            elif ratio < 1 - TS["zoom_match_tol"]:
                zoom_step(TS["zoom_in_key"])   # smaller: zoomed out too far
            else:
                log(f"[sell] zoom matches the one before the trip (character size {ratio:.2f}x)")
                break
    _, bgr = grab(scr)
    set_zoom(1.0, bgr.shape)  # back to the normal zoom (the view jumped: that's not walking)
    fix_turn(scr)
    _prev.update(rocks=None, small=None, shift=(0.0, 0.0))


def roof_angle(scr, frames=5):
    """Which way the stall's roof points on screen (degrees), median of a few frames, or None."""
    vals = []
    for _ in range(frames):
        _, bgr = grab(scr)
        geo = shed_geometry(bgr, near_ignore_px())
        if geo is not None:
            vals.append(math.degrees(math.atan2(geo["out"][1], geo["out"][0])))
        wait(0.08)
    if not vals:
        return None
    ref = vals[0]  # median of angles near each other (no wrap-around trouble)
    return float(np.median([ref + rock_map.wrap180(v - ref) for v in vals]))


def tile_angle(bgr):
    """How far the spawn's brick tiles are turned on screen (degrees, 0 = their edges level), from
    their near-horizontal edges (those stay level under the camera's tilt; the vertical ones
    lean), or None when too few tile edges are in view.
    shortcut: the tiles are a square grid, so a camera turned past ~30 degrees can't be read."""
    H, W = bgr.shape[:2]
    im = cv2.resize(bgr, (1440, int(H * 1440 / W)))
    h = im.shape[0]
    brick = cv2.inRange(cv2.cvtColor(im, cv2.COLOR_BGR2HSV), (3, 60, 90), (20, 200, 255))
    brick[: int(h * 0.08)] = 0  # (the bars at the top and bottom of the screen)
    brick[int(h * 0.85):] = 0
    edges = cv2.Canny(cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (5, 5), 0), 40, 120)
    edges[cv2.dilate(brick, np.ones((9, 9), np.uint8)) == 0] = 0
    lines = cv2.HoughLinesP(edges, 1, np.pi / 360, 60, minLineLength=70, maxLineGap=6)
    angs, wts = [], []
    for x1, y1, x2, y2 in ([] if lines is None else lines.reshape(-1, 4)):
        a = (math.degrees(math.atan2(y2 - y1, x2 - x1)) + 90) % 180 - 90
        if abs(a) <= 30:
            angs.append(a)
            wts.append(math.hypot(x2 - x1, y2 - y1))
    if len(angs) < 5:
        return None
    o = np.argsort(angs)  # median weighted by length: long edges count more
    c = np.cumsum(np.array(wts)[o])
    return float(np.array(angs)[o][np.searchsorted(c, c[-1] / 2)])


def straighten_on_tiles(scr):
    """Right after a reset: turn the camera until the spawn's brick tiles are level on screen, so
    'run left' really runs along them to the rock field (a camera turned before the reset would
    send the run off at an angle). Learns from each drag which way and how far it turns (camera
    sensitivity differs from player to player), and puts the camera back as it was when it can't
    finish: with a fixed 6 px a degree, an overshoot read as 'the wrong way' and a tester's camera
    ended up turned far off after a reset (2026-12-08)."""
    gain = abs(TS.get("yaw_px_per_deg", 6.0))
    sign = TS.get("yaw_cw_dx_sign", 1)
    first, prev, last_px, total = None, None, 0.0, 0.0

    def undo(why):
        if total:
            right_drag(scr, -total, 0)  # a reset doesn't turn the camera: as it was is the safe bet
        log(f"[reset] {why} - camera put back as it was, running left")

    for _ in range(T.get("respawn_tile_tries", 6)):
        vals = []
        for _ in range(3):
            _, bgr = grab(scr)
            a = tile_angle(bgr)
            if a is not None:
                vals.append(a)
            wait(0.08)
        if not vals:
            if total:
                undo("lost sight of the brick tiles while turning")
            else:
                log("[reset] can't see the brick tiles to line the camera up - running left as it is")
            return
        ang = float(np.median(vals))
        if abs(ang) <= T.get("respawn_tile_tol_deg", 3.0):
            log(f"[reset] camera lined up with the brick tiles ({ang:+.1f} degrees)")
            return
        if prev is not None:
            moved = prev - ang  # how far the last drag turned the tiles toward level
            if 2.0 < abs(moved) < 45.0:  # (bigger: the other set of tile edges - can't tell)
                if moved * prev < 0:
                    sign = -sign  # it turned them away from level: dragging the other way is right
                gain = min(max(abs(last_px) / abs(moved), 0.5), 100.0)
        first = ang if first is None else first
        # the first drag only a little (half way, at most 8 degrees' worth): until a drag has shown
        # how far and which way it turns, a sensitive camera could jump onto the other set of tile
        # edges (90 degrees off looks level)
        deg = min(0.5 * abs(ang), 8.0) if prev is None else abs(ang)
        px = sign * (1 if ang > 0 else -1) * min(800.0, deg * gain)
        log(f"[reset] the brick tiles are turned {ang:+.1f} degrees - turning the camera")
        right_drag(scr, px, 0)
        total += px
        wait(0.3)
        prev, last_px = ang, px
    if abs(prev) > abs(first):
        undo(f"still {prev:+.1f} degrees off after a few tries (started at {first:+.1f})")
    else:
        log("[reset] camera still not quite lined up with the tiles - running left anyway")


def right_drag(scr, dx, dy):
    """Hold right mouse (turns the camera) and move the mouse by dx, dy in small steps."""
    cx, cy = scr.to_abs(scr.w * 0.5, scr.h * 0.42)
    fm.pydirectinput.moveTo(cx, cy)
    time.sleep(0.05)
    mouse_down("right")
    time.sleep(0.05)
    try:
        n = max(1, int(max(abs(dx), abs(dy)) // 20))
        for i in range(n):
            fm.pydirectinput.moveRel(int(round(dx * (i + 1) / n)) - int(round(dx * i / n)),
                                     int(round(dy * (i + 1) / n)) - int(round(dy * i / n)),
                                     relative=True)
            time.sleep(0.005)
    finally:
        time.sleep(0.05)
        mouse_up("right")


def fix_turn(scr):
    """Undo the small sideways turn the camera picks up: right-drag sideways until the stall's
    roof points the same way on screen as before the trip (rocks back in their rows). Learns how
    far to drag from each try, so the exact amount doesn't need to be known."""
    # a camera angle you lined up by hand and saved in config.json wins over the one measured on
    # this run's first trip (which is only as straight as the camera was at that moment)
    ref = TS.get("camera_ref_deg") if TS.get("camera_ref_deg") is not None else _shed_geo.get("ref_angle")
    if ref is None:
        return
    # The tilt leaves the camera turned a little COUNTERclockwise, so the fix is a clockwise turn
    # (right-drag to the right). The roof's angle only says how far: the first reading's side
    # means 'still needs clockwise'; if a reading lands on the other side, we went too far.
    gain = abs(TS.get("yaw_px_per_deg", 6.0))  # mouse px per degree of turn (learned below)
    cw = TS.get("yaw_cw_dx_sign", 1)            # +1: dragging right turns clockwise
    first_side = None
    for _ in range(TS.get("yaw_fix_tries", 6)):
        ang = roof_angle(scr)
        if ang is None:
            log("[sell] can't see the stall to straighten the camera")
            return
        diff = rock_map.wrap180(ang - ref)
        if abs(diff) > TS.get("yaw_max_fix_deg", 60):
            # a sale can leave the camera turned 30-45 degrees, but this far off the 'roof' it
            # measured is something else (e.g. a column the camera is stuck in, which once read
            # 114 degrees) - turning would make it worse
            log(f"[sell] the roof reading is {abs(diff):.0f} degrees off - too far to be real, so "
                "it's probably not the roof; leaving the camera as it is")
            return
        if abs(diff) <= TS.get("yaw_tol_deg", 2.5):
            log(f"[sell] camera turned back like before ({diff:+.1f} degrees off)")
            return
        side = 1 if diff > 0 else -1
        if first_side is None:
            first_side = side
        clockwise = side == first_side
        px = cw * min(800.0, abs(diff) * gain) * (1 if clockwise else -1)
        log(f"[sell] turning the camera {'clockwise' if clockwise else 'back counterclockwise'} "
            f"({abs(diff):.1f} degrees off)")
        right_drag(scr, px, 0)
        wait(0.3)
        new = roof_angle(scr)
        if new is None:
            return
        change = abs(rock_map.wrap180(new - ang))
        if change > 2.0:  # only learn from a clear change (the measurement wobbles ~2 deg)
            g = abs(px) / change
            if 0.5 <= g <= 100:
                gain = g
    log("[sell] camera turn still a little off after a few tries")


@timed("stash check")
def stash_full(gray):
    """The 'stash full' notice - ignored for a few seconds right after a sale (it can still be
    fading out, and a stash sale is over quickly)."""
    if time.time() - _prev.get("sold_at", 0) < TS.get("ignore_full_after_sale_s", 6):
        return False
    return fm.stash_full(gray)


def sell(scr):
    """Sell everything. With the sell-anywhere gamepass (topdown_sell.method "stash"): from the
    inventory right where we stand, and only if that fails walk to Greedy Cey. Otherwise walk to
    the seller, zoom in until 'Greedy Cey' shows (only then press E - so we never open the potion
    shop), sell everything, put the camera back. Returns True if it sold."""
    ok = stashed = False
    if TS.get("method", "walk") == "stash":
        _prev["stashing"] = True  # (it presses T itself: that's not you opening the inventory)
        try:
            ok = stashed = sell_from_stash(scr)
        finally:
            _prev["stashing"] = False
        if not ok and TS.get("stash_fallback_walk", True):
            log("[sell] selling from the inventory didn't work - walking to Greedy Cey instead")
    if not ok and (TS.get("method", "walk") != "stash" or TS.get("stash_fallback_walk", True)):
        _prev["selling"] = True  # the walk box doesn't apply: the sell walk steers by the stall itself
        try:
            ok = _sell(scr)
        finally:
            _prev["selling"] = False
    if ok:
        _prev["sold_at"] = time.time()
        if stashed:
            stash_for_app(scr)
    return ok


STASH_PIC = os.path.join(DATA_DIR, "loot", "stash.png")


def stash_for_app(scr, every_min=15):
    """After a sale through the inventory: read what is left in it too, for the app. Whatever goes wrong here, the sale went well."""
    if not TS.get("read_stash", True) or os.path.exists(STASH_PIC) and time.time() - os.path.getmtime(STASH_PIC) < 60 * every_min:
        return
    try:
        read_stash(scr)
    except Paused:
        log("[stash] stopped looking through the inventory")  # (still paused: the next look at the screen notices)
    except Exception as ex:
        log(f"[stash] couldn't look through the inventory: {ex}")


def read_stash(scr):
    """Scroll through everything in the inventory (T, Stash, All) and save it as one long picture; the app reads that (inventory.py).
    It never clicks an item, Sell or Equip. Returns True if it reached the end."""
    import inventory
    SS = TS["stash"]
    find = {k: fm.template_finder(SS[k]) for k in ("tab", "yes", "close")}
    pdi = fm.pydirectinput
    release_all()
    log("[stash] looking through the inventory, for the app")

    def scroll(notches):  # down; negative = up
        for _ in range(abs(notches)):
            ctypes.windll.user32.mouse_event(0x0800, 0, 0, ctypes.c_ulong((-120 if notches > 0 else 120) & 0xFFFFFFFF), 0)
            wait(0.03)

    def still():
        """The list, once it stopped moving."""
        old = None
        for _ in range(12):
            wait(0.12)
            new = inventory.view(grab(scr)[1], at)
            if old is not None and np.abs(new.astype(np.int16) - old).mean() < 0.4:
                break
            old = new
        return new

    def fail(why):
        log(f"[stash] {why}")
        problem("stash_not_read", scr, why, phone=False)
        return False

    _prev["stashing"] = True  # (it presses T itself: that's not you opening the inventory)
    try:
        if not find["tab"](grab(scr)[0]):
            fm.press(SS.get("open_key", "t"))
            wait(SS.get("open_wait_s", 1.0))
        hit = find["tab"](grab(scr)[0])
        if not hit:
            return fail("didn't see the inventory's Stash tab")
        real_click(scr, hit["x"], hit["y"])
        wait(SS.get("after_click_s", 0.8))
        for again in range(2):
            at = inventory.find_list(grab(scr)[1])
            if not at:
                return fail("didn't see the items in the inventory")
            x, y, p = at
            if again:
                break
            pdi.moveTo(*scr.to_abs(int(x + 2.95 * p), int(y + 1.5 * p)))  # between two columns: an item under the mouse grows
            scroll(-40)
            wait(0.4)
            x, y, p = inventory.find_list(grab(scr)[1]) or at
            real_click(scr, int(x + 0.28 * p), int(y - 0.41 * p))  # the first tab: All
            wait(0.4)
            pdi.moveTo(*scr.to_abs(int(x + 2.95 * p), int(y + 1.5 * p)))
            scroll(-40)
            wait(0.4)
        pics = [still()]
        scroll(1)
        notch = inventory.shift(pics[0], still())
        ended, n = notch < 5, 1
        if not ended:
            n = max(1, int(0.75 * len(pics[0]) / notch))  # so that each picture still shows a part of the one before
            scroll(n - 1)
            for _ in range(80):
                pics.append(still())
                if inventory.shift(pics[-2], pics[-1], n * notch) < 5:
                    ended = True
                    break
                scroll(n)
        if not ended:
            return fail("the inventory's list never ended")
        os.makedirs(os.path.dirname(STASH_PIC), exist_ok=True)
        cv2.imwrite(STASH_PIC + ".new.png", inventory.stitch(pics, n * notch))
        os.replace(STASH_PIC + ".new.png", STASH_PIC)
        log(f"[stash] saved a picture of everything in it ({len(pics)} looks)")
        return True
    finally:
        try:
            close_inventory(scr, find)
        finally:
            _prev["stashing"] = False


def sell_from_stash(scr):
    """Sell with the sell-anywhere gamepass, the way you do it by hand: T opens the inventory ->
    the 'Stash' tab (bottom left) makes sure it's on the stash -> SELL -> Select matching -> Sell
    -> YES -> close the windows with their X. The pickaxe stays out. Returns True if it sold."""
    SS = TS["stash"]
    find = {k: fm.template_finder(SS[k]) for k in ("tab", "sell", "select", "sell_button", "yes", "close")}
    release_all()
    log("[sell] stash full - selling from the inventory (sell-anywhere gamepass)")

    def seen(name, timeout):
        """Wait up to timeout for a button; returns where it is (or None)."""
        end = time.time() + timeout
        while True:
            gray, _ = grab(scr)
            hit = find[name](gray)
            if hit or time.time() >= end:
                return hit
            wait(0.15)

    def click(name, timeout=3.0):
        hit = seen(name, timeout)
        if not hit:
            log(f"[sell] didn't see the inventory's {name} button")
            # a picture of what was on screen instead (for fixing the button pictures)
            problem(f"stash_no_{name}", scr, f"didn't see the inventory's {name} button", phone=False)
            return False
        wait(SS.get("settle_s", 0.4))  # windows slide into place: find it again for its exact spot
        gray, _ = grab(scr)
        hit = find[name](gray) or hit
        log(f"[sell] clicking {name}")
        real_click(scr, hit["x"], hit["y"])
        wait(SS.get("after_click_s", 0.8))
        return True

    ok = False
    try:
        if not seen("tab", 0):  # T toggles the inventory: only press it if it isn't open already
            fm.press(SS.get("open_key", "t"))
            wait(SS.get("open_wait_s", 1.0))
        if not click("tab"):
            # maybe T closed an inventory that was open on another screen: once more
            fm.press(SS.get("open_key", "t"))
            wait(SS.get("open_wait_s", 1.0))
            if not click("tab"):
                return False
        if not (click("sell") and click("select", 4.0) and click("sell_button")):
            return False
        for attempt in range(1, 4):  # 'Do you want to sell these items for ...?' -> YES
            if not click("yes", 4.0 if attempt == 1 else 1.0):
                break
            if not seen("yes", 0):
                ok = True  # the question went away: sold
                break
        if not ok:
            log("[sell] the 'sell these items?' question never went away" if seen("yes", 0)
                else "[sell] no 'sell these items?' question after clicking Sell")
        return ok
    finally:
        close_inventory(scr, find)
        log("[sell] sold from the inventory!" if ok else "[sell] selling from the inventory didn't finish")


def close_inventory(scr, find):
    """Close the inventory: T (same key as opening it) - but only while a window is open, as T on
    nothing would open it again. If the 'sell these items?' question is still up, first click NO
    on it (it blocks the windows behind it). Anything still open after T: click its X."""
    SS = TS["stash"]
    for _ in range(3):
        gray, _ = grab(scr)
        if not find["yes"](gray):
            break
        no = fm.template_finder(SS["no"])(gray)
        if not no:
            break
        log("[sell] the 'sell these items?' question is still up - clicking NO")
        real_click(scr, no["x"], no["y"])
        wait(SS.get("after_click_s", 0.8))
    gray, _ = grab(scr)
    if find["close"](gray) or find["tab"](gray):
        fm.press(SS.get("open_key", "t"))  # T closes the inventory too
        wait(SS.get("after_click_s", 0.8))
    for _ in range(4):
        gray, _ = grab(scr)
        hit = find["close"](gray)
        if not hit:
            break
        real_click(scr, hit["x"], hit["y"])
        wait(SS.get("after_click_s", 0.8))
    gray, _ = grab(scr)
    if find["tab"](gray):
        log("[sell] the inventory is still open - pressing T to close it")
        fm.press(SS.get("open_key", "t"))
        wait(0.5)


def _sell(scr):
    release_all()
    log("[sell] stash full - going to sell")
    size_before = measure_self(scr)  # to get back to exactly this zoom afterwards
    zoomed = {"steps": 0}

    def zoom_in_a_little(n):
        # go_to_door zoomed in n steps below the stall (until 'Greedy Cey' was readable)
        zoomed["steps"] = n

    try:
        reached = go_to_door(scr, on_front=zoom_in_a_little)
    except BaseException:
        set_zoom(1.0)  # paused/stopped mid-walk: don't leave the tracking scaled
        raise
    steps = zoomed["steps"]
    if not reached:
        restore_camera(scr, steps, size_before)
        return False
    # Close in on the seller bit by bit: a small step toward the door, then a zoom step, and so
    # on, until 'Greedy Cey' shows with its E prompt under it (the potions' big E buttons can
    # make us stop short, and zooming in too far loses the prompt).
    found, pre = None, steps
    in_dir = _shed_geo.get("in_dir")
    every = max(1, TS["zooms_per_step"])
    # we're right below 'Greedy Cey' now: only zoom from here (no more walking)
    against, last_along = True, float("inf")
    tries, per_try = 0, TS["max_zoom_steps"] + TS["max_zoom_steps"] // every + 2
    unclips, roof_was_seen, miss_n, nudges = 0, True, 0, 0
    steady = 0  # frames in a row with Cey's E prompt showing
    k = -1
    while True:
        k += 1
        gray, bgr = grab(scr)
        found = seller_ready(gray)
        if found:
            # only Cey's own name right ABOVE us counts (not something off to the side)
            Px, Py = player_px(gray.shape)
            if (abs(found["x"] - Px) <= TS.get("ready_x_names", 1.0) * found["w"]
                    and found["y"] < Py):
                n_e = e_prompt_count(gray, found)
                if n_e <= 1 or nudges >= TS.get("max_e_nudges", 6):
                    # only Cey's prompt is up: press E once it stays there (the camera can jump
                    # in and out right under the eaves, and the prompt with it)
                    steady += 1
                    if steady >= TS.get("ready_frames", 2):
                        break
                    wait(0.15)
                    k -= 1  # looking again isn't a zoom attempt
                    found = None
                    continue
                # a potion stand's E prompt is up too: E might buy a potion. Step a little
                # closer to Cey (and under his name) until only his prompt is left.
                nudges += 1
                steady = 0
                dx = found["x"] - Px
                keys = {"w"} | ({"d" if dx > 0 else "a"} if abs(dx) > 0.2 * found["w"] else set())
                log(f"[sell] {n_e} E prompts showing (a potion's too) - stepping closer to Cey")
                set_keys(keys)
                wait(TS.get("creep_tap_s", 0.03))
                set_keys(set())
                wait(0.4)
                k -= 1  # this doesn't count as a zoom attempt
                found = None
                continue
            found = None  # not right above us: carry on zooming
        steady = 0  # not ready this frame: start counting again
        # Right up against the stall the camera can clip into it (the screen fills with the
        # stall's wooden walls and the pink roof disappears). Then back off a tiny step - and if
        # a zoom step did it, undo that zoom step too.
        roof_seen = shed_geometry(bgr, near_ignore_px()) is not None or _shed_geo.get("partial") is not None
        miss_n = 0 if roof_seen else miss_n + 1
        snapshot(bgr, [], None, f"sell: at the stall, {steps} zoom steps"
                 + ("" if roof_seen else f" - roof not seen ({miss_n})"))
        if not roof_seen and miss_n < TS.get("lost_frames", 4):
            wait(0.1)
            continue  # one bad frame isn't a clipped camera: look again
        if not roof_seen and unclips < TS.get("max_unclips", 6):
            miss_n = 0
            unclips += 1
            if roof_was_seen and steps > pre:
                zoom_step(TS["zoom_out_key"])
                steps -= 1
            log("[sell] camera clipped into the stall - backing off a little")
            out = _shed_geo.get("in_dir")
            if out is not None:
                step_toward(-out[0], -out[1], TS.get("back_off_s", 0.15))
            against = True  # we were at the wall: don't walk back into it
            wait(0.4)
            roof_was_seen = False
            continue
        roof_was_seen = roof_seen
        if k >= per_try:
            # Zooming in right against the stall can make the camera glitch (it bumps into the
            # roof). Undo the extra zoom, back off a little, and try once more from there.
            tries += 1
            if tries > TS.get("wall_retries", 1):
                break
            log("[sell] no 'Greedy Cey' prompt - camera may have glitched; backing off and retrying")
            zoom_step(TS["zoom_out_key"], steps - pre)
            steps, k, against, last_along = pre, -1, False, float("inf")
            out = _shed_geo.get("in_dir")
            if out is not None:
                step_toward(-out[0], -out[1], TS.get("back_off_s", 0.15))
            wait(0.5)
            continue
        # mostly zoom; only every few zoom steps take a small step toward the door
        if k % (every + 1) == every:
            if against:
                continue  # already up against the stall: just zoom
            geo = shed_geometry(bgr, near_ignore_px())
            if geo is None:
                continue  # zoomed in too far to see the roof: don't walk blind
            # straight toward the door, pulling back onto its line if we've drifted - but not
            # if we're already that close, or if the last step didn't get us any closer
            rel = np.array(player_px(bgr.shape)) - geo["front"]
            along, side = float(rel @ geo["out"]), float(rel @ geo["perp"])
            along_w = along / geo["width"]  # in stall widths: zooming doesn't change it
            if along_w >= last_along - 0.02:  # this step got us no closer: we're against the wall
                against = True
                log("[sell] up against the stall - only zooming from now on")
                continue
            last_along = along_w
            v = -geo["out"] * 100 - geo["perp"] * max(-100.0, min(100.0, side * 1.5))
            in_dir = v / np.linalg.norm(v)
            step_toward(in_dir[0], in_dir[1], TS["close_in_step_s"])
        elif steps < pre + TS["max_zoom_steps"]:
            zoom_step(TS["zoom_in_key"])
            steps += 1
            wait(TS.get("wall_zoom_settle_s", 0.25))  # let the camera settle before looking
    if not found:
        log("[sell] never saw 'Greedy Cey' with the E prompt under it - not pressing E")
        restore_camera(scr, steps, size_before)
        return False
    log(f"[sell] 'Greedy Cey' with its E prompt after {steps} zoom steps ({pre} before walking) "
        "- talking to the seller")
    fm.press("e")
    wait(TS["after_e_s"])
    ok = True
    spots = load_sell_spots()
    for step in TS["clicks"]:
        spot = spots.get(step.get("spot", ""))
        if spot:
            # this button is always in the same place: just click there (no picture matching)
            wait(step.get("before", 1.0))
            log(f"[sell] clicking {step['spot']} at its saved spot")
            real_click(scr, spot[0] * scr.w, spot[1] * scr.h)
            wait(step.get("after", 1.0))
            continue
        if step.get("spot") and not step.get("templates"):
            log(f"[sell] no saved spot for {step['spot']} - run: python forge_topdown.py --set-sell-spots")
            ok = False
            break
        find = fm.template_finder(step)
        hit, end = None, time.time() + step.get("timeout_s", 6)
        while time.time() < end and hit is None:
            gray, _ = grab(scr)
            hit = find(gray)
            if hit is None:
                wait(0.2)
        if hit:
            name = os.path.basename(step["templates"])
            for attempt in range(1, TS["click_tries"] + 1):
                # let the button finish appearing, then find it again for its exact position
                wait(TS["click_settle_s"])
                gray, _ = grab(scr)
                hit = find(gray) or hit
                log(f"[sell] clicking {name}" + (f" (try {attempt})" if attempt > 1 else ""))
                real_click(scr, hit["x"], hit["y"])
                wait(step.get("after", 1.0))
                if not step.get("verify", False):
                    break
                gray, _ = grab(scr)
                if find(gray) is None:
                    break  # the dialog moved on: the click worked
            else:
                log(f"[sell] {name} is still showing after {TS['click_tries']} clicks")
        elif step.get("required", False):
            log(f"[sell] didn't see {step['templates']} - stopping the sale")
            ok = False
            break
    close_potion_prompt(scr)  # E may have opened a potion stand's purchase prompt too
    restore_camera(scr, steps, size_before)
    close_potion_prompt(scr, look_s=0.3)
    if ok:
        fm.press(CFG["mining"]["equip_key"])  # the sale put the pickaxe away: take it out again
        log("[sell] pickaxe back out")
    log("[sell] sold!" if ok else "[sell] sale didn't finish")
    return ok


SPOTS_FILE = os.path.join(fm.HERE, "sell_spots.json")


def load_sell_spots():
    try:
        with open(SPOTS_FILE) as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def set_sell_spots(scr):
    """One-time setup: open the sell menu by hand, then hover over each button and press F7.
    Saves where they are (as a fraction of the screen) to sell_spots.json."""
    names = [s["spot"] for s in TS["clicks"] if s.get("spot")]
    spots = load_sell_spots()
    print("[setup] open the sell menu in Roblox (talk to Greedy Cey, click Yes).")
    for name in names:
        print(f"[setup] hover the mouse over '{name.replace('_', ' ')}' and press F7 (F8 to quit)")
        got = threading.Event()
        hook = keyboard.on_press_key("f7", lambda _e: got.set())
        while not got.wait(0.1):
            if Ctl.quit:
                keyboard.unhook(hook)
                return
        keyboard.unhook(hook)
        ax, ay = fm.pydirectinput.position()
        fx = (ax - scr.mon["left"]) / scr.w
        fy = (ay - scr.mon["top"]) / scr.h
        spots[name] = [round(fx, 4), round(fy, 4)]
        print(f"[setup] {name}: saved at {ax}, {ay}")
        time.sleep(0.5)
    with open(SPOTS_FILE, "w") as f:
        json.dump(spots, f, indent=2)
    print(f"[setup] saved to {SPOTS_FILE}")


def close_potion_prompt(scr, look_s=None):
    """Pressing E at the seller sometimes also opens a potion stand's 'Purchase Prompt'. If it's
    up, click No (always at the same spot on screen) - never buy anything."""
    pp = TS.get("potion_prompt", {})
    if not pp:
        return
    find = fm.template_finder(pp)
    end = time.time() + (pp.get("look_s", 1.0) if look_s is None else look_s)
    while True:
        gray, _ = grab(scr)
        if find(gray):
            break
        if time.time() >= end:
            return
        wait(0.15)
    nx, ny = pp["no_spot"]
    for attempt in range(1, 4):
        log("[sell] a potion's purchase prompt is open - clicking No"
            + (f" (try {attempt})" if attempt > 1 else ""))
        real_click(scr, nx * scr.w, ny * scr.h)
        wait(0.8)
        gray, _ = grab(scr)
        if not find(gray):
            return
    log("[sell] the potion's purchase prompt is still open after 3 clicks on No")


def real_click(scr, x, y):
    """Click a Roblox button the way a person would: move onto it, wiggle so Roblox registers the
    hover, then press and release with a short gap (an instant click with no mouse movement
    before it is sometimes ignored)."""
    ax, ay = scr.to_abs(x, y)
    pdi = fm.pydirectinput
    pdi.moveTo(ax, ay)
    time.sleep(0.05)
    pdi.moveRel(3, 0, relative=True)
    time.sleep(0.03)
    pdi.moveRel(-3, 0, relative=True)
    time.sleep(0.12)
    pdi.mouseDown(button="left")
    time.sleep(0.07)
    pdi.mouseUp(button="left")


def search_near_home(scr, i):
    """No rocks within the leash in view: walk back toward home while looking. Already at home:
    take a short look around (rocks respawn), but never past the leash."""
    hp = home_point()
    hx, hy = hp[0] - WORLD["x"], hp[1] - WORLD["y"]
    msg = (f"[search] no rocks to mine in view - heading back home ({math.hypot(hx, hy):.0f}px away)"
           if math.hypot(hx, hy) > T["home_radius_px"]
           else "[search] no rocks to mine in view at home - looking around")
    if not FIELD["on"]:
        msg = f"[safety] not on the rock field - heading back home ({math.hypot(hx, hy):.0f}px away)"
    if msg.split(" (")[0] != _prev.get("search_msg"):  # don't repeat the same line every second
        log(msg)
        _prev["search_msg"] = msg.split(" (")[0]
    end = time.time() + T["search_s"]
    moved = False
    try:
        while time.time() < end:
            gray, bgr = grab(scr)
            if stash_full(gray):
                return
            rocks = scan(bgr)
            if _prev.get("inside_rock", 0) >= T.get("inside_rock_frames", 2):
                return  # standing inside a rock: the main loop mines us out
            P = player_px(bgr.shape)
            # same rule as picking a rock, so the two can never disagree and loop in place
            if moved and any(allowed_rock(r, P) for r in rocks):
                _prev["search_msg"] = None
                return  # something to mine
            moved = True
            spot = map_unseen_spot(bgr.shape, P)
            if spot is not None:
                # the map knows rock spots out of view: walk toward the nearest one instead of home
                sx, sy = spot[0] - P[0], spot[1] - P[1]
                want = set(SECTOR_KEYS[sector_toward(sx, sy)])
                if safe_keys(want) & want:
                    if _prev.get("search_msg") != "[map]":
                        log(f"[map] no rocks to mine in view - walking toward a rock spot out of view "
                            f"({math.hypot(sx, sy):.0f}px away)")
                        _prev["search_msg"] = "[map]"
                    set_keys(want)
                    wait(0.05)
                    continue
            hp = home_point()
            hx, hy = hp[0] - WORLD["x"], hp[1] - WORLD["y"]  # home is this way on screen
            if math.hypot(hx, hy) > T["home_radius_px"]:
                want = set(SECTOR_KEYS[sector_toward(hx, hy)])
                if not (safe_keys(want) & want):
                    # the way home is blocked by the boss arena: home itself must be wrong
                    # (real home is on the rock field). After a while, make a safe spot home.
                    t0 = _prev.setdefault("home_blocked", time.time())
                    if time.time() - t0 > T.get("home_blocked_s", 10):
                        rehome_away_from_arena(scr)
                        return
                else:
                    _prev.pop("home_blocked", None)
                set_keys(want)
            else:
                set_keys({MOVE_KEYS[i % 4]})
            wait(0.05)
    finally:
        set_keys(set())


def rehome_away_from_arena(scr):
    """Home turned out to lie past the boss arena (a bad position fix). The map never changes:
    the arena is far left, the rock field is to its right. So walk right, away from the arena,
    and the next REAL rock we mine becomes home (mining a real rock = we're on the field)."""
    log("[home] home seems to be past the boss arena - walking away from it; "
        "the next rock I mine becomes home")
    _prev.pop("home_blocked", None)
    end = time.time() + T.get("rehome_walk_s", 3.0)
    try:
        while time.time() < end:
            grab(scr)
            ax, ay = DANGER["dir"]
            keys = set(SECTOR_KEYS[sector_toward(-ax, -ay)]) if (ax or ay) else {"d"}
            set_keys(keys)
            wait(0.05)
    finally:
        set_keys(set())
    reset_home()  # for now; replaced by the first rock we actually mine
    _prev["home_unsure"] = True


def anti_idle():
    """Roblox kicks you after 20 minutes without input. If we haven't moved for a few minutes
    (stuck somewhere), give a small jump so the run isn't lost."""
    if time.time() - _prev.get("last_move", time.time()) > T.get("idle_jump_s", 180):
        log("[macro] no movement for a while - jumping so Roblox doesn't kick us for being idle")
        fm.press("space")
        _prev["last_move"] = time.time()


def sell_or_reset(scr):
    """Sell; if it fails, walk away from the stall and try again from there (a fresh approach
    usually works). If a few tries in a row fail, never stop: reset instead - walk back to the
    middle of the rock field, wait a little (longer each time it happens again) and go back to
    mining. The next rock shows 'stash full' again and starts a fresh selling trip."""
    tries = TS.get("sell_retries", 2)
    for attempt in range(tries + 1):
        ok = sell(scr)
        if STATS:
            STATS.count("sold" if ok else "sell_failed")
        if ok:
            _prev["sell_resets"] = 0
            if STATS:
                progress()
            return
        if attempt < tries:
            log(f"[sell] the sale failed - walking away from the stall and trying again "
                f"({attempt + 1}/{tries})")
            walk_away_from_stall(scr)
    n = _prev["sell_resets"] = _prev.get("sell_resets", 0) + 1
    pause_s = min(TS.get("reset_wait_s", 15) * n, TS.get("reset_wait_max_s", 120))
    log(f"[sell] {tries + 1} sales failed in a row - resetting: walking back to the rock field, "
        f"waiting {pause_s:.0f}s, then trying again (reset {n} in a row)")
    problem("sale_failed", scr, f"{tries + 1} sales failed in a row - resetting and trying again "
            f"(reset {n} in a row)", priority="urgent" if n >= 3 else "high")
    if STATS:
        STATS.count("sell_reset")
    walk_away_from_stall(scr)
    walk_home(scr, TS.get("reset_walk_s", 8.0))
    wait(pause_s)


def walk_home(scr, secs):
    """Walk toward home (the middle of the rock field) for up to secs, stopping once there.
    Every step goes through the usual safety checks (boss arena, brick floor, walk box)."""
    end = time.time() + secs
    try:
        while time.time() < end:
            _, bgr = grab(scr)
            scan(bgr)  # keep track of where we are
            hp = home_point()
            hx, hy = hp[0] - WORLD["x"], hp[1] - WORLD["y"]
            if math.hypot(hx, hy) <= T["home_radius_px"]:
                break
            set_keys(set(SECTOR_KEYS[sector_toward(hx, hy)]))
            wait(0.05)
    finally:
        set_keys(set())


def walk_away_from_stall(scr):
    """Step back out from the stall (away from its door; straight down if it isn't known), so
    the next try walks up to it from scratch. Any half-open dialog closes as we leave."""
    end = time.time() + TS.get("retry_walk_s", 2.0)
    try:
        while time.time() < end:
            _, bgr = grab(scr)
            scan(bgr)  # keep track of where we are
            vx, vy = 0.0, 1.0
            if SHED["x"] is not None:
                ax, ay = WORLD["x"] - SHED["x"], WORLD["y"] - SHED["y"]
                if math.hypot(ax, ay) > 1:
                    vx, vy = ax, ay
            set_keys(set(SECTOR_KEYS[sector_toward(vx, vy)]))
            wait(0.05)
    finally:
        set_keys(set())
    close_potion_prompt(scr, look_s=0.3)
    wait(0.5)


def code_version():
    """A short fingerprint of the code and settings: it changes whenever any of them change, so
    runs of different versions can be told apart in runs.csv."""
    h = hashlib.sha1()
    for name in ("forge_topdown.py", "forge_macro.py", "config.json"):
        try:
            with open(os.path.join(fm.HERE, name), "rb") as f:
                h.update(f.read().replace(b"\r\n", b"\n"))  # same on Windows and Mac downloads
        except OSError:
            pass
    return h.hexdigest()[:7]


class Stats:
    """What the macro did in one run: rocks mined, sales, and where the time went. Only time
    spent actually running counts (not paused, not with another window in front). Prints a
    summary every few minutes, when you pause (F6) and when you quit (F8), and keeps one line
    per run in runs.csv in this folder, to compare runs and code versions."""
    FILE = os.path.join(fm.HERE, "runs.csv")
    COLUMNS = ["started", "label", "version", "mode", "active_min", "total_min", "rocks",
               "yellow", "grey", "rocks_per_hour", "avg_rock_s", "gave_up", "blocked",
               "stash_full", "sold", "sell_failed", "sell_reset", "watchdog", "reequip", "rocks_per_sale",
               "mining_pct", "walking_pct", "searching_pct", "selling_pct", "half_left", "hunt_kept",
               "hunt_right", "hunt_wrong", "hunt_check", "hunt_unknown", "closeup_skip", "ghost_zoom"]
    PARTS = (("mining", "mining"), ("walking", "walking to rocks"), ("searching", "looking around"),
             ("selling", "selling"))

    def __init__(self, label="", mode="all"):
        self.label, self.mode, self.version = label, mode, code_version()
        self.started = None  # set on the first F6
        self.n = {k: 0 for k in ("yellow", "grey", "gave_up", "blocked", "stash_full",
                                 "sold", "sell_failed", "sell_reset", "watchdog", "reequip",
                                 "half_left", "hunt_kept", "hunt_right", "hunt_wrong", "hunt_check",
                                 "hunt_unknown", "closeup_skip", "ghost_zoom")}
        self.t = {k: 0.0 for k, _ in self.PARTS}
        self.rock_s = 0.0  # time spent on the rocks that broke
        self.next_report = None

    def start(self):
        if self.started is None:
            self.started = time.time()
        self.next_report = time.time() + 60 * T.get("stats_every_min", 10)

    def count(self, what, n=1):
        # .get: a counter missing from the list above must never stop the run (a KeyError here did)
        self.n[what] = self.n.get(what, 0) + n

    @contextlib.contextmanager
    def timing(self, part):
        t0 = time.time()
        try:
            yield
        finally:
            self.t[part] += time.time() - t0

    def rock(self, yellow, secs):
        self.count("yellow" if yellow else "grey")
        self.rock_s += secs

    def numbers(self):
        active = sum(self.t.values())
        rocks = self.n["yellow"] + self.n["grey"]
        row = {"started": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(self.started or time.time())),
               "label": self.label, "version": self.version, "mode": self.mode,
               "active_min": round(active / 60, 1),
               "total_min": round((time.time() - self.started) / 60, 1) if self.started else 0.0,
               "rocks": rocks,
               "rocks_per_hour": round(rocks / (active / 3600), 1) if active >= 60 else "",
               "avg_rock_s": round(self.rock_s / rocks, 1) if rocks else "",
               "rocks_per_sale": round(rocks / self.n["sold"], 1) if self.n["sold"] else ""}
        row.update(self.n)
        for k, _ in self.PARTS:
            row[f"{k}_pct"] = round(100 * self.t[k] / active) if active else 0
        return row

    def report(self, why=""):
        r = self.numbers()
        now = (round(sum(self.t.values()), 1), tuple(self.n.values()))
        if now[0] <= 0 or now == getattr(self, "_reported", None):
            return  # nothing has happened since the last summary (e.g. paused, then quit)
        self._reported = now
        rate = f" = {r['rocks_per_hour']}/hour" if r["rocks_per_hour"] != "" else ""
        print(f"[stats] {why}{r['active_min']} min running ({r['total_min']} min since the first F6), "
              f"version {r['version']}" + (f" '{r['label']}'" if r["label"] else ""))
        print(f"[stats] {r['rocks']} rocks ({r['yellow']} yellow, {r['grey']} grey){rate}"
              + (f", {r['avg_rock_s']} s per rock" if r["avg_rock_s"] != "" else "")
              + f" | gave up on {r['gave_up']}, blocked {r['blocked']}x")
        print(f"[stats] stash full {r['stash_full']}x, sold {r['sold']}x"
              + (f" ({r['rocks_per_sale']} rocks per sale)" if r["rocks_per_sale"] != "" else "")
              + f", failed sales {r['sell_failed']}, resets after failed sales {r['sell_reset']}")
        if r["half_left"] or r["hunt_kept"]:
            print(f"[stats] ore hunt: {r['hunt_kept']} yellow rocks had a wanted colour and were finished, "
                  f"{r['half_left']} were left half-mined")
        if r["watchdog"] or r["reequip"]:
            print(f"[stats] watchdog resets {r['watchdog']}, pickaxe taken out again {r['reequip']}x")
        print("[stats] time: " + ", ".join(f"{label} {r[k + '_pct']}%" for k, label in self.PARTS))
        self.save(r)

    def phone_text(self):
        r = self.numbers()
        rate = f", {r['rocks_per_hour']}/hour" if r["rocks_per_hour"] != "" else ""
        text = (f"{r['active_min']:.0f} min running: {r['rocks']} rocks ({r['yellow']} yellow){rate}. "
                f"Sold {r['sold']}x")
        if r["sell_failed"] or r["sell_reset"] or r["watchdog"]:
            text += (f", failed sales {r['sell_failed']}, sale resets {r['sell_reset']}, "
                     f"watchdog resets {r['watchdog']}")
        return text + "."

    def maybe_report(self):
        if self.next_report is not None and time.time() >= self.next_report:
            self.next_report = time.time() + 60 * T.get("stats_every_min", 10)
            self.report()

    def save(self, row):
        """Write this run's line in runs.csv (replacing its line from the last save)."""
        try:
            rows = []
            if os.path.exists(self.FILE):
                with open(self.FILE, newline="", encoding="utf-8") as f:
                    rows = [x for x in csv.DictReader(f)
                            if not (x.get("started") == row["started"] and x.get("version") == row["version"])]
            rows.append(row)
            with open(self.FILE, "w", newline="", encoding="utf-8") as f:
                w = csv.DictWriter(f, fieldnames=self.COLUMNS, extrasaction="ignore")
                w.writeheader()
                w.writerows(rows)
        except OSError as ex:  # e.g. runs.csv open in Excel
            print(f"[stats] couldn't save runs.csv ({ex}) - will try again at the next summary")


STATS = None  # the Stats of this run (only while farming)


# --------------------------------------------------------------------------- overnight helpers
class _Tee:
    """Writes everything printed both to the terminal and to the run's log file."""
    def __init__(self, stream, f):
        self.stream, self.f = stream, f

    def write(self, s):
        self.stream.write(s)
        try:
            self.f.write(s)
            self.f.flush()
        except (OSError, ValueError):
            pass

    def flush(self):
        self.stream.flush()

    def __getattr__(self, name):
        return getattr(self.stream, name)


def keep_newest(folder, n, dirs=False):
    """Delete all but the newest n files (or folders) in folder."""
    try:
        items = [os.path.join(folder, x) for x in os.listdir(folder)]
        items = [p for p in items if os.path.isdir(p) == dirs]
        for p in sorted(items, key=os.path.getmtime)[:-n]:
            if dirs:
                import shutil
                shutil.rmtree(p, ignore_errors=True)
            else:
                os.remove(p)
    except OSError:
        pass


def start_log():
    """Copy everything the macro prints (and any error) into logs/<date time>.txt, so a problem
    in the night can still be read in the morning. Keeps the last 30 runs."""
    os.makedirs(LOGS_DIR, exist_ok=True)
    path = os.path.join(LOGS_DIR, time.strftime("%Y-%m-%d_%H-%M-%S") + ".txt")
    f = open(path, "a", encoding="utf-8")
    sys.stdout, sys.stderr = _Tee(sys.stdout, f), _Tee(sys.stderr, f)
    keep_newest(LOGS_DIR, 30)
    print(f"[macro] log file: {path}")


def problem(what, scr=None, detail="", phone=True, priority="high"):
    """Something went wrong: save the last screenshots from before it plus one of right now in
    problems/<date time> <what>/, log it, and send it to your phone (if set up). The same kind of
    problem is saved at most once a minute. Keeps the last 25 problems."""
    last = _prev.setdefault("problem_at", {})
    if time.time() - last.get(what, 0) < 60:
        return
    last[what] = time.time()
    folder = os.path.join(PROBLEMS_DIR, time.strftime("%Y-%m-%d_%H-%M-%S") + " " + what)
    try:
        os.makedirs(folder, exist_ok=True)
        import shutil
        recent = sorted((p for p in (os.path.join(FRAMES_DIR, x) for x in os.listdir(FRAMES_DIR))
                         if p.endswith(".jpg")), key=os.path.getmtime)[-T.get("problem_frames", 15):]
        for i, p in enumerate(recent):
            shutil.copy2(p, os.path.join(folder, f"before_{i:02d}.jpg"))
        if scr is not None:
            _, bgr = grab(scr)
            cv2.imwrite(os.path.join(folder, "now.jpg"), bgr, [cv2.IMWRITE_JPEG_QUALITY, 85])
        keep_newest(PROBLEMS_DIR, 25, dirs=True)
    except OSError as ex:
        log(f"[problem] couldn't save the screenshots: {ex}")
    log(f"[problem] {what}{' - ' + detail if detail else ''} (screenshots: {folder})")
    if phone:
        notify(f"Forge macro: {what.replace('_', ' ')}", detail or what, priority)


NOTIFY_FILE = os.path.join(fm.HERE, "notify.json")  # your own phone-message settings (not shared)


def notify_cfg():
    try:
        with open(NOTIFY_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def notify_on(cfg=None):
    """Are messages set up (ntfy, a Discord webhook, or both)?"""
    cfg = notify_cfg() if cfg is None else cfg
    return bool(cfg.get("ntfy_topic") or cfg.get("discord_webhook"))


def notify(title, msg, priority="default"):
    """Send a message to your phone with the free ntfy app (set up with --setup-phone) and/or to a
    Discord channel's webhook (launcher: Tools). Runs in the background so a slow connection never
    holds up the macro. Does nothing if neither is set up."""
    import urllib.request
    cfg = notify_cfg()
    reqs = []
    if cfg.get("ntfy_topic"):
        reqs.append(("phone", urllib.request.Request(
            cfg.get("server", "https://ntfy.sh").rstrip("/") + "/" + cfg["ntfy_topic"],
            data=msg.encode("utf-8"), method="POST", headers={
                "Title": title.encode("ascii", "replace").decode(), "Priority": priority,
                "Tags": "pick" if priority in ("low", "default") else "warning"})))
    if cfg.get("discord_webhook"):
        warn = "" if priority in ("low", "default") else ":warning: "
        reqs.append(("discord", urllib.request.Request(
            cfg["discord_webhook"], method="POST",
            data=json.dumps({"content": f"{warn}**{title}**\n{msg}"[:2000]}).encode("utf-8"),
            # (Discord turns away urllib's own User-Agent)
            headers={"Content-Type": "application/json", "User-Agent": "ForgeMacro (notify, 1.0)"})))
    for where, req in reqs:
        def send(where=where, req=req):
            try:
                urllib.request.urlopen(req, timeout=15).read()
            except Exception as ex:
                print(f"[{where}] couldn't send the message ({ex})")
        t = threading.Thread(target=send, daemon=True)
        t.start()
        _SENDING[:] = [x for x in _SENDING if x.is_alive()] + [t]


_SENDING = []  # phone messages still going out


def notify_wait(secs=5.0):
    """Let phone messages still going out finish: exiting kills their threads mid-send."""
    end = time.time() + secs
    for t in list(_SENDING):
        t.join(max(0.0, end - time.time()))


def setup_phone():
    """Make a private ntfy topic for this PC, save it in notify.json and send a test message."""
    import secrets
    cfg = notify_cfg()
    if not cfg.get("ntfy_topic"):
        cfg = {"ntfy_topic": "forge-macro-" + secrets.token_hex(6), "server": "https://ntfy.sh",
               "stats_every_min": 60}
        with open(NOTIFY_FILE, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
    print("Phone messages:")
    print("  1. Install the free 'ntfy' app on your phone (App Store / Google Play).")
    print(f"  2. In the app tap + and subscribe to this topic:  {cfg['ntfy_topic']}")
    print("     (keep the name to yourself - anyone who knows it can read the messages)")
    print("  3. A test message is on its way now.")
    notify("Forge macro: test", "Phone messages work. You'll get problems right away and "
           f"stats every {cfg.get('stats_every_min', 60)} minutes.")
    notify_wait()


def reequip_pickaxe(why):
    """Make sure the pickaxe is in hand: select another slot, then the pickaxe's (pressing the
    pickaxe's key alone would put it AWAY if it's already out)."""
    M = CFG["mining"]
    log(f"[mine] {why} - taking the pickaxe out again ({M.get('other_slot_key', '2')} then {M['equip_key']})")
    fm.press(M.get("other_slot_key", "2"))
    wait(0.4)
    fm.press(M["equip_key"])
    wait(0.4)


def check_zoom(scr):
    """Every few minutes: is our character still the size it was at the start of the run? If not,
    the camera zoom changed (and finding rocks, distances and the home position all depend on it).
    The size is only compared, never 'fixed' blindly: a big change is saved as a problem and sent
    to your phone."""
    if not SELF_SIZES:
        return
    size = float(np.median(SELF_SIZES))
    if _prev.get("ref_self") is None:
        if (STATS.n["yellow"] + STATS.n["grey"]) >= 3:  # settled in
            # the middle of 3 readings, not 1: one taken while standing in a rock read 54px instead
            # of ~20 (03:25, 2026-12-08) and every check after it 'saw the zoom change'
            reads = _prev.setdefault("self_reads", [])
            reads.append(size)
            if len(reads) >= 3:
                _prev["ref_self"] = float(np.median(reads))
                log(f"[camera] character size {_prev['ref_self']:.0f}px (of {', '.join(f'{r:.0f}' for r in reads)})"
                    " - checking the zoom against this from now on")
        return
    ratio = size / _prev["ref_self"]
    tol = T.get("zoom_check_tol", 0.3)
    if 1 / (1 + tol) <= ratio <= 1 + tol:
        _prev["zoom_off"] = 0
        return
    _prev["zoom_off"] = _prev.get("zoom_off", 0) + 1
    if _prev["zoom_off"] >= 2:  # two checks in a row: not just one odd measurement
        problem("zoom_changed", scr, f"the character looks {ratio:.2f}x its size at the start - "
                "the camera zoom changed (zoom back to the normal top-down view)")


def recover(scr, why, respawn=False):
    """The watchdog: no rock mined or sold for a long while, so something is off that the normal
    checks don't catch. Save what it looked like, then reset everything that can be reset: close a
    stray potion prompt, camera straight down, pickaxe out, forget skipped rocks, walk back to
    the middle of the rock field. The camera is NOT turned here: when we're stuck somewhere odd
    the roof reading is often of something else (it once turned the camera 114 degrees while
    stuck in a column). The next sale at the stall straightens it."""
    n = _prev["recoveries"] = _prev.get("recoveries", 0) + 1
    problem("no_progress", scr, f"{why} - resetting (reset {n} in a row)",
            priority="urgent" if n >= 3 else "high")
    STATS.count("watchdog")
    release_all()
    close_potion_prompt(scr, look_s=0.5)
    if TS["tilt_method"] == "drag":
        right_drag(scr, 0, int(TS["tilt_drag_px"]))  # tilt stops at its limit: straight down
    wait(0.5)
    MINED.clear()
    _prev.update(rocks=None, small=None, shift=(0.0, 0.0))
    if respawn or n >= T.get("respawn_after_resets", 2):
        # walking home hasn't helped (lost, or wedged somewhere): start again from the spawn
        respawn_and_run_left(scr)
    else:
        reequip_pickaxe("watchdog reset")
        walk_home(scr, T.get("watchdog_walk_s", 10.0))
    _prev["progress_at"] = sum(STATS.t.values())


def respawn_and_run_left(scr):
    """Last resort: reset the character (Esc, R, Enter). It respawns deep in the previous area (the
    brick tiles), and from there running straight left reaches the rock field (about 13 s with
    sprint). The camera doesn't change and a reset costs nothing. Stops at the first rocks - the
    boss arena is further left, so it never just keeps running. Home is set afresh from there."""
    log("[reset] the watchdog didn't help - resetting the character (Esc, R, Enter) and running "
        "left from the spawn to the rock field")
    release_all()
    fm.press("esc")
    wait(T.get("respawn_key_gap_s", 0.7))
    fm.press("r")
    wait(T.get("respawn_key_gap_s", 0.7))
    fm.press("enter")
    wait(T.get("respawn_wait_s", 7.0))
    straighten_on_tiles(scr)
    _prev.update(rocks=None, small=None, shift=(0.0, 0.0))
    start = time.time()
    seen, why = 0, f"ran {T.get('respawn_run_max_s', 18.0):.0f}s without seeing rocks"
    try:
        # held directly, not through set_keys: right after a respawn the remembered position is
        # meaningless, so the walk-box and brick-floor rules would only get in the way here.
        # The boss arena is still watched: it's left of the rock field.
        with KEYS_LOCK:
            _prev["sent_keys"] = set()  # (not set_keys' keys: the tracker's rules leave these alone)
            fm.key_down("shift")
            fm.key_down("a")
        while time.time() - start < T.get("respawn_run_max_s", 18.0):
            _, bgr = grab(scr)
            rocks = scan(bgr)
            check_danger(bgr)
            snapshot(bgr, rocks, None, f"after the reset: running left ({time.time() - start:.0f}s)")
            # (not in the first seconds: the spawn's orange brick floor reads as the arena - the first
            # in-game try stopped after 1.5 s, still deep in the brick area. The real arena is past
            # the rock field, and the rocks stop us before it.)
            if DANGER["dist"] < safe_px("arena_keep_px") and \
                    time.time() - start >= T.get("respawn_run_min_s", 9.0):
                why = f"the boss arena came into view after {time.time() - start:.1f}s - stopped"
                break
            # rocks in view, twice in a row, once we've had time to leave the brick area. One of
            # them grey: on the way the orange bricks and sand edges read as yellow 'rocks' (7-10.5 s
            # in the 2026-12-07 test; it stopped there at 10 s), the field (from ~12 s) has grey ones
            seen = seen + 1 if len(rocks) >= T.get("respawn_rocks", 2) and \
                any(not r[4] for r in rocks) else 0
            if seen >= 2 and time.time() - start >= T.get("respawn_run_min_s", 9.0):
                why = f"rocks in view after {time.time() - start:.1f}s"
                break
            wait(0.1)
    finally:
        fm.key_up("a")
        fm.key_up("shift")
    log(f"[reset] {why} - the next rock I mine becomes home")
    reset_home()
    _prev["home_unsure"] = True
    reequip_pickaxe("respawned")


def progress():
    """A rock was mined or a sale went through: the run is doing what it should."""
    _prev["progress_at"] = sum(STATS.t.values())
    _prev["recoveries"] = 0


def farm_loop(scr):
    wanders = 0
    was_running = False
    while not Ctl.quit:
        if not Ctl.running or time.time() < Ctl.resume_at:
            if was_running and not Ctl.running:
                STATS.report("paused - ")
            was_running = was_running and Ctl.running
            time.sleep(0.1)
            continue
        if not was_running:
            reset_home()  # home = where you were standing when you pressed F6
            was_running = True
            first = STATS.started is None
            STATS.start()
            progress()  # the watchdog counts from here
            if first:
                notify("Forge macro: started", f"Mining ({STATS.mode}), version {STATS.version}.", "low")
        if not fm.roblox_in_front():
            release_all()  # another window is in front: let go of everything and wait
            away = _prev.setdefault("away_since", time.time())
            if time.time() - away > T.get("away_warn_s", 120) and not _prev.get("away_told"):
                _prev["away_told"] = True
                problem("roblox_not_in_front", None, "another window has been in front of Roblox "
                        f"for {T.get('away_warn_s', 120) // 60} minutes - the macro is waiting")
            time.sleep(0.3)
            continue
        if _prev.pop("away_told", False):
            notify("Forge macro: back", "Roblox is in front again - mining on.", "default")
        _prev.pop("away_since", None)
        anti_idle()
        STATS.maybe_report()
        phone = _prev.setdefault("phone_cfg", notify_cfg())  # read once per run
        phone_every = phone.get("stats_every_min", 60) if notify_on(phone) else 0
        if phone_every and time.time() - _prev.setdefault("phone_stats_at", time.time()) > 60 * phone_every:
            _prev["phone_stats_at"] = time.time()
            notify("Forge macro: stats", STATS.phone_text(), "low")
        try:
            # the watchdog: nothing mined or sold for a long while (only running time counts)
            stalled = sum(STATS.t.values()) - _prev.get("progress_at", 0)
            if stalled > 60 * T.get("watchdog_min", 10):
                recover(scr, f"nothing mined or sold for {stalled / 60:.0f} minutes")
            if _prev.get("detour_n", 0) >= T.get("wall_reset_tries", 6):
                # still against the wall after 6 detours: we're lost (a tester's home had drifted
                # 2075px, through a wall: 81 pushes in 10 min). Walking home would hit it again
                _prev["detour_n"] = 0
                recover(scr, "walked into a wall over and over (lost?)", respawn=True)
            if time.time() - _prev.get("zoom_check", 0) > 60 * T.get("camera_check_min", 5):
                _prev["zoom_check"] = time.time()
                check_zoom(scr)
            # now and then while mining: a potion's purchase prompt left open? click No
            if time.time() - _prev.get("potion_check", 0) > TS.get("potion_prompt", {}).get("check_every_s", 10):
                _prev["potion_check"] = time.time()
                close_potion_prompt(scr, look_s=0)
            if _prev.get("inside_rock", 0) >= T.get("inside_rock_frames", 2):
                with STATS.timing("mining"):
                    dig_out(scr)
                continue
            with STATS.timing("walking"):
                status, target = approach(scr)
            if status == "full":
                STATS.count("stash_full")
                with STATS.timing("selling"):
                    sell_or_reset(scr)
            elif status == "none":
                with STATS.timing("searching"):
                    search_near_home(scr, wanders)
                wanders += 1
            elif status in ("lost", "stuck"):
                if status == "stuck":
                    STATS.count("blocked")
                # a blocked rock is already skipped; just pick the next one
            elif status == "arrived":
                t0, z0 = time.time(), _prev.get("closeup_s", 0.0)
                pity_start_rock(target)
                with STATS.timing("mining"):
                    result = mine(scr, target)
                print(f"[macro] rock: {result}")
                took = time.time() - t0 - (_prev.get("closeup_s", 0.0) - z0)  # (zoomed in: not mining)
                times = _prev.setdefault("mine_times", [])
                usual = float(np.median(times[-30:])) if len(times) >= 5 else 12.0
                if took > max(T.get("long_mine_s", 20.0), 1.8 * usual):
                    # much longer than this run's rocks take (~12 s here; 17-20 s with a tester's
                    # pickaxe, which saved 6 false problems in 15 min) often means it was hitting
                    # terrain (a pillar's base) - keep the pictures from before, to see what it was
                    problem("long_mine", scr, f"{result} after {took:.0f}s (usually {usual:.0f}s)", phone=False)
                if result == "mined":
                    times.append(took)
                _ore["force"] = []
                if result == "mined" and target[4]:
                    cols = _ore.get("popup_colours")
                    if _ore.get("popup_rows") == 0 or (cols is not None and "gold" not in cols):
                        # nothing came out: no real yellow rock broke (e.g. our own orange shirt
                        # was taken for one) - the game doesn't count that toward pity either.
                        # Every real one gives Eclipse Stone (the gold row); rows without it are
                        # still showing from the rock before (an Invertite row once was).
                        log("[pity] no new Eclipse Stone in the pop-up - that wasn't a real rock breaking: not counting it")
                    else:
                        pity_rock_mined()
                if result == "mined":
                    STATS.rock(target[4], time.time() - t0)
                    progress()
                    _prev["gave_up_row"] = 0
                elif result == "half_left":
                    progress()  # ore hunt: a yellow rock checked and left - that's work done
                    _prev["gave_up_row"] = 0
                elif result == "gave_up":
                    STATS.count("gave_up")
                    _prev["gave_up_row"] = _prev.get("gave_up_row", 0) + 1
                    if _prev["gave_up_row"] >= 2:
                        # two rocks in a row that wouldn't break: maybe the pickaxe isn't in hand
                        problem("rocks_wont_break", scr, "2 rocks in a row didn't break - "
                                "making sure the pickaxe is out", priority="default")
                        reequip_pickaxe("2 rocks in a row didn't break")
                        STATS.count("reequip")
                        _prev["gave_up_row"] = 0
                if result == "mined" and _prev.get("home_unsure"):
                    reset_home()  # a real rock: we're on the rock field - home is here now
                if result == "full":
                    STATS.count("stash_full")
                    with STATS.timing("selling"):
                        sell_or_reset(scr)
        except Paused:
            pass
        except Exception as ex:
            # one odd error mustn't end the night (a KeyError once did, at 00:00); 3 in 5 minutes = really broken
            import traceback
            traceback.print_exc()
            errs = _prev.setdefault("errors", [])
            errs.append(time.time())
            del errs[:-3]
            if len(errs) == 3 and errs[-1] - errs[0] < 300:
                raise  # main() reports it as a crash
            problem("error", None, f"{type(ex).__name__}: {ex} - carrying on", priority="default")
        finally:
            release_all()


def test_loop(scr):
    print("[test] detecting only, no inputs. Writes topdown_debug.png every second while "
          "Roblox is in front. F8 to stop.")
    while not Ctl.quit:
        if not fm.roblox_in_front():
            time.sleep(0.5)
            continue
        t0 = time.time()
        _, bgr = grab(scr)
        rocks = find_rocks(bgr)
        dt = time.time() - t0
        dbg = bgr.copy()
        P = player_px(bgr.shape)
        cv2.circle(dbg, (int(P[0]), int(P[1])), int(T["touch_px"]), (255, 255, 0), 3)
        for i, r in enumerate(rocks):
            cv2.circle(dbg, (int(r[0]), int(r[1])), int(rock_radius(r)) + 8,
                       (0, 0, 255) if i == 0 else (0, 255, 0), 5)
        cv2.imwrite(os.path.join(fm.HERE, "topdown_debug.png"), cv2.resize(dbg, None, fx=0.5, fy=0.5))
        cv2.imwrite(os.path.join(fm.HERE, "topdown_frame.png"), bgr)
        near = f", nearest edge {gap(rocks[0], P):.0f}px away" if rocks else ""
        print(f"[test] {len(rocks)} rocks{near}  ({dt:.2f}s)")
        time.sleep(1.0)


def survey_map(scr):
    """--survey-map: stand still on the rock field with the stall in view; for survey_s seconds
    every rock is measured from the stall's door in each picture (no walking, so no drift), then
    the map is built. Moving around a little during it (WASD by hand) fills in spots hidden
    behind the pillar."""
    secs = T.get("survey_s", 60)
    print(f"[map] survey: click into Roblox, with the seller's stall and the rocks in view. "
          f"Looking for {secs}s (F8 stops)...")
    if not fm.wait_for_roblox(30):
        return
    start_log()
    Ctl.running = True
    n, end = 0, time.time() + secs
    try:
        while time.time() < end and Ctl.running:
            _, bgr = grab(scr)
            rocks = find_rocks(bgr)
            door = find_shed(bgr)
            P = player_px(bgr.shape)
            if door and SELF_SIZES and not near_stall_screen(door, P):
                map_log_from_stall([r for r in rocks if math.hypot(r[0] - door[0], r[1] - door[1])
                                    > T.get("stall_keepout_px", 350)], door, P, bgr.shape[1])
                n += 1
                if n % 25 == 0:
                    print(f"[map] {n} looks so far ({end - time.time():.0f}s left)")
            wait(0.1)
    except Paused:
        print("[map] stopped (Roblox left the front)")
    print(f"[map] {n} looks with the stall in view")
    rock_map.build(os.path.join(DATA_DIR, "rock_map"), log=log)


def listen_to_launcher():
    """Started from the launcher window: its Pause and Stop buttons send 'toggle' / 'quit' lines
    here (the same as pressing F6 / F8, which keep working too)."""
    import threading

    def read():
        for line in sys.stdin:
            cmd = line.strip().lower()
            if cmd == "toggle":
                fm.toggle()
            elif cmd == "quit":
                fm.quit_macro()
        fm.quit_macro()  # the launcher closed: stop too, never run on unwatched

    threading.Thread(target=read, daemon=True).start()


def near_stall_screen(door, P):
    """Standing right at the stall (its roof hides the field): no use for the survey."""
    return math.hypot(door[0] - P[0], door[1] - P[1]) < 150


def full_speed():
    """Ask Windows not to slow this program down. Roblox is always the window in front, and
    Windows 11 gives programs behind it less of the processor (most of all on a laptop on
    battery) - rock finding then takes seconds per picture."""
    try:
        k = ctypes.windll.kernel32
        k.GetCurrentProcess.restype = ctypes.c_void_p
        me = ctypes.c_void_p(k.GetCurrentProcess())

        class Throttle(ctypes.Structure):
            _fields_ = [("Version", ctypes.c_ulong), ("ControlMask", ctypes.c_ulong), ("StateMask", ctypes.c_ulong)]
        st = Throttle(1, 1, 0)  # 'execution speed' throttling: off
        k.SetProcessInformation(me, 4, ctypes.byref(st), ctypes.sizeof(st))  # 4 = ProcessPowerThrottling
        k.SetPriorityClass(me, 0x8000)  # ABOVE_NORMAL_PRIORITY_CLASS
    except (AttributeError, OSError):
        pass


def main():
    full_speed()
    if "--setup-phone" in sys.argv:
        setup_phone()
        return
    if "--notify" in sys.argv:  # raids.ahk's alerts: python forge_topdown.py --notify "title" "message" [priority]; uses the messages set up with --setup-phone, does nothing if none
        rest = sys.argv[sys.argv.index("--notify") + 1:]
        notify(rest[0] if rest else "Forge macro", rest[1] if len(rest) > 1 else "", rest[2] if len(rest) > 2 else "high")
        notify_wait(15)
        return
    if "--test-message" in sys.argv:  # (the launcher's Discord setup, after saving the webhook)
        print("Sending a test message" + (" to Discord" if notify_cfg().get("discord_webhook") else "") + "...")
        notify("Forge macro: test", "Messages work. You'll get problems right away and the stats "
               f"every {notify_cfg().get('stats_every_min', 60)} minutes.")
        notify_wait(15)
        print("Done - if nothing arrived, a line above says why.")
        return
    if "--build-map" in sys.argv:  # rock_spots.json from the rocks logged while mining
        rock_map.build(os.path.join(DATA_DIR, "rock_map"), log=print)
        return
    if "--launcher" in sys.argv:
        listen_to_launcher()
    scr = fm.Screen()
    if "--survey-map" in sys.argv:
        survey_map(scr)
        return
    fm.bind_key(CFG["hotkeys"]["quit"], fm.quit_macro)
    if "--test" in sys.argv:
        test_loop(scr)
        return
    if "--learn-break" in sys.argv:
        learn_break()
        return
    if "--set-sell-spots" in sys.argv:
        set_sell_spots(scr)
        return
    if "--read-stash" in sys.argv:  # look through the inventory once, for the app, then stop
        start_log()
        print("[stash] click into Roblox: it opens the inventory, scrolls through it and closes it...")
        done = False
        if fm.wait_for_roblox(30):
            Ctl.running = True
            try:
                done = read_stash(scr)
            except Paused:
                print("[stash] stopped (Roblox left the front)")
            finally:
                release_all()
        print("[stash] result:", "done. The app shows it under Gear, My stash" if done else "failed")
        sys.exit(0 if done else 3)
    if "--test-sell" in sys.argv:  # one selling trip from where you stand, then stop
        start_log()  # (a tester's test sells left problem screenshots but no log to go with them)
        if "--walk" in sys.argv:  # walk to Greedy Cey even with the gamepass (to test that walk)
            TS["method"] = "walk"
            print("[sell] test: walking to Greedy Cey (not using the gamepass)")
        stash_only = "--stash-only" in sys.argv  # the raids' sell: through the inventory only, never walk to a seller (not on the rock field), exit code 0 = sold
        if stash_only:
            TS["method"] = "stash"
            TS["stash_fallback_walk"] = False
            print("[sell] test: selling through the inventory only (no walking)")
        print("[sell] test: click into Roblox (top-down camera, near the rock area)...")
        sold = False
        if fm.wait_for_roblox(30):
            Ctl.running = True
            try:
                sold = bool(sell(scr))
                print("[sell] result:", "sold" if sold else "failed")
            except Paused:
                print("[sell] stopped (Roblox left the front)")
            finally:
                release_all()
        if stash_only:
            sys.exit(0 if sold else 3)
        return
    if "--break-from-wav" in sys.argv:  # rebuild break_profile.npz from the last recording
        make_break_profile(fm.load_wav(os.path.join(fm.HERE, "learn_break.wav")))
        return
    start_log()
    map_load()
    fm.bind_key(CFG["hotkeys"]["toggle"], fm.toggle)
    fm.bind_key(CFG["hotkeys"].get("inventory", "t"), inventory_pause)
    print("[macro] TOP-DOWN mode: camera zoomed out looking straight down, shift lock OFF.")
    print(f"[macro] press {CFG['hotkeys']['toggle'].upper()} to start/pause, "
          f"{CFG['hotkeys']['quit'].upper()} to quit")
    print(f"[macro] debug screenshots (last 40) go to {FRAMES_DIR}")
    if "--all" in sys.argv:  # (the launcher's "Mine everything", whatever config.json says)
        T["mine"] = "all"
    if "--moon-only" in sys.argv:
        T["mine"] = "moon_only"
    if T.get("mine", "all") == "moon_only":
        print("[macro] MOON ONLY: mining only the grey Moon rocks - yellow Eclipse rocks are left for you")
    else:
        print("[macro] mining all rocks, yellow Eclipse rocks first")
    if "--ore-hunt" in sys.argv:
        T["mine"] = "ore_hunt"
    if T.get("mine") == "ore_hunt":
        T["ore_record"] = True  # every yellow rock is recorded, to check the colour rule
        print("[macro] ORE HUNT: yellow rocks are mined to half health; ones with violet/purple/pink "
              "on them are finished, the rest are left (grey rocks are mined as usual)")
    if "--label-ores" in sys.argv:
        # every yellow rock gets a close-up and is finished; its folder (frames, zoom.jpg, popup.jpg)
        # is kept, so the pop-up's ore names label the pictures. ~4 MB a rock
        T.update(mine="ore_hunt", ore_record=True, hunt_label=True, notify_kept=False, ore_keep_kept=2000)
        print("[macro] LABEL ORES: every yellow rock is zoomed in on at half health, then finished")
    if "--record-ores" in sys.argv:
        T["ore_record"] = True
    if T.get("ore_record"):
        print(f"[macro] RECORDING ORES: close-ups of every yellow rock while it's mined go to {ORE_DIR}")
    pity = pity_load()
    if pity:
        print(f"[pity] Eclipse rock pity (from pity.json): {pity_text(pity)}. Copy the numbers from "
              "the game's pity panel into pity.json now and then: the macro can't see ores you get by luck")
    global BREAK_LISTENER, STATS
    label = sys.argv[sys.argv.index("--label") + 1] if "--label" in sys.argv[:-1] else ""
    STATS = Stats(label, T.get("mine", "all"))
    print(f"[macro] code version {STATS.version} - stats every {T.get('stats_every_min', 10)} min "
          f"and when you pause or quit, saved in runs.csv")
    print(f"[macro] screenshots of any problems go to {PROBLEMS_DIR}")
    print("[macro] phone messages: " + ("on" if notify_on()
                                        else "off (python forge_topdown.py --setup-phone to turn them on)"))
    BREAK_LISTENER = start_break_listener()
    keep_awake(True)
    try:
        farm_loop(scr)
        if STATS.started is not None and not _prev.get("stop_told"):
            notify("Forge macro: stopped", "Quit with F8. " + STATS.phone_text(), "default")
    except Exception as ex:
        import traceback
        traceback.print_exc()  # into the log file too
        try:
            problem("crashed", scr, f"the macro stopped with an error: {type(ex).__name__}: {ex}",
                    priority="urgent")
        except Exception:
            pass  # reporting must never hide the real error
        raise
    finally:
        release_all()
        keep_awake(False)
        STATS.report("final - ")
        notify_wait()


def keep_awake(on):
    """Stop Windows dimming/turning off the screen or sleeping while the macro runs (a dimmed
    screen would also throw off the detection). Undone when the macro quits."""
    ES_CONTINUOUS, ES_SYSTEM_REQUIRED, ES_DISPLAY_REQUIRED = 0x80000000, 0x1, 0x2
    try:
        flags = ES_CONTINUOUS | ES_SYSTEM_REQUIRED | ES_DISPLAY_REQUIRED if on else ES_CONTINUOUS
        fm.ctypes.windll.kernel32.SetThreadExecutionState(flags)
        if on:
            print("[macro] keeping the screen awake while running")
    except Exception as ex:
        print(f"[macro] couldn't keep the screen awake: {ex}")


if __name__ == "__main__":
    main()
