"""
Vision helper for the AutoHotkey side (hybrid step 1). Started once by AHK; reads one JSON request
per line on stdin and answers one JSON line on stdout. See docs/protocol.md.

It only LOOKS: it reuses forge_topdown's rock finding and never presses a key or clicks.
Everything else that gets printed (the macro's own print/log lines, pip) goes to
%LOCALAPPDATA%\\ForgeMacro\\vision_helper.log so it can't corrupt the JSON.
"""
import json
import math
import os
import statistics
import sys
import threading
import time
import traceback

VERSION = 1
DIRECT_KEYS = "--direct-keys" in sys.argv
fm = td = None  # forge_macro / forge_topdown, imported by _load() (after stdout is made safe)
_scr = None     # the Screen, made on the first look
_proto = None   # the protocol stream (stdout as it was at start); set by main()
_send_lock = threading.Lock()
S = {"full_t": 0.0, "on": False, "target": None, "mine": None, "disc_t": 0.0, "w": None, "seen_at": None, "last_state": None}  # the walk/mine session (see reset)


def send(obj):
    """One protocol line out. Called from the main thread and from the macro's tracker thread (key events)."""
    if _proto is None:
        return
    with _send_lock:
        _proto.write(json.dumps(obj) + "\n")
        _proto.flush()


def _quiet_stdout():
    """Keep the real stdout for protocol lines only; send fd 1 and fd 2 (and so every print, and
    child processes like pip) to the log file. Returns the protocol stream."""
    proto = os.fdopen(os.dup(1), "w", buffering=1, newline="\n", encoding="utf-8")  # (python -u doesn't cover this one)
    base = os.environ.get("LOCALAPPDATA") or os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(base, "ForgeMacro"), exist_ok=True)
    path = os.path.join(base, "ForgeMacro", "vision_helper.log")
    try:  # one run's log is a few hundred KB: keep the last two files, not an ever-growing one
        if os.path.getsize(path) > 2_000_000:
            os.replace(path, path + ".old")
    except OSError:
        pass
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_APPEND)
    os.dup2(fd, 1)
    os.dup2(fd, 2)
    try:  # a child process gets the Windows handle, not the C fd: move that too
        import ctypes
        import msvcrt
        for std, n in ((-11, 1), (-12, 2)):
            ctypes.windll.kernel32.SetStdHandle(std, ctypes.c_void_p(msvcrt.get_osfhandle(n)))
    except Exception:
        pass
    for s in (sys.stdout, sys.stderr):
        s.reconfigure(encoding="utf-8", errors="replace", line_buffering=True)
    sys.stdin.reconfigure(encoding="utf-8", errors="replace")
    return proto


def _load():
    """Import the macro's modules, then make every way it has of pressing keys / clicking raise."""
    global fm, td
    import forge_macro as fm_
    import forge_topdown as td_
    fm, td = fm_, td_
    td.T["map_log"] = False                 # (no rock_map CSV rows from the helper)
    td._prev["disc_t"] = float("inf")       # grab() would send a phone message on 'Disconnected': we report it instead
    td.notify = lambda *a, **k: None        # (nothing the helper reaches should message the phone or save problem pictures;
    td.problem = lambda what, *a, detail="", **k: td.log(f"[problem] {what} {detail}")  # it only reports back to AHK)

    # The helper presses nothing itself. The macro's own movement code (set_keys, the tracker letting go of
    # the keys at the rock, the mining swing) calls pydirectinput key/mouse down/up: those become EVENTS
    # for the AHK side, which does the pressing. Everything else (press, click, moveTo, typing, scrolling,
    # the keyboard module) still raises.
    def refuse(*a, **k):
        raise RuntimeError("vision_helper never sends keys or clicks")
    for mod, names in ((fm.pydirectinput, "press typewrite write hotkey click leftClick rightClick middleClick "
                        "doubleClick tripleClick moveTo moveRel move scroll vscroll hscroll drag dragTo dragRel"),
                       (fm.keyboard, "press release send write press_and_release play")):
        for n in names.split():
            if hasattr(mod, n):
                setattr(mod, n, refuse)
    if DIRECT_KEYS:  # A/B switch (--direct-keys): the helper presses the movement keys / mouse button ITSELF, as
        return        # forge_topdown.py does - to tell a problem of the AHK key path from one of the walking logic
    fm.pydirectinput.keyDown = lambda key, *a, **k: send({"event": "key", "key": str(key), "down": True, "t": time.time()})
    fm.pydirectinput.keyUp = lambda key, *a, **k: send({"event": "key", "key": str(key), "down": False, "t": time.time()})
    fm.pydirectinput.mouseDown = lambda *a, button="left", **k: send({"event": "mouse", "button": button, "down": True, "t": time.time()})
    fm.pydirectinput.mouseUp = lambda *a, button="left", **k: send({"event": "mouse", "button": button, "down": False, "t": time.time()})


def _rocks(bgr):
    """Rocks the mining mode wants, nearest edge first: the same chain scan() uses."""
    return [r for r in td.not_by_pillar(bgr, td.find_rocks(bgr)) if td.wanted(r)]


def _rock(r, left, top):
    return {"x": int(left + r[0]), "y": int(top + r[1]), "kind": "yellow" if r[4] else "grey",
            "distance": round(float(r[3]), 1)}


def _danger():
    """How far the boss arena / the brick floor are (screen px, null = not in view): set by check_danger."""
    def d(v):
        return None if v == float("inf") else round(float(v), 1)
    return {"arena": d(td.DANGER["dist"]), "brick": d(td.BRICK["dist"])}


def nearest(bgr, left=0, top=0, rocks=None):
    """The nearest wanted rock in a picture whose top-left is at screen (left, top)."""
    rocks = _rocks(bgr) if rocks is None else rocks
    return {"rock": _rock(rocks[0], left, top) if rocks else None, "rocks": len(rocks),
            "field": bool(td.FIELD["on"]), "danger": _danger()}


def step(bgr, left=0, top=0):
    """Which of w/a/s/d to hold now to walk to the nearest rock - the macro's own choice
    (sector_toward) run through its own boss-arena / brick-floor safety (safe_keys). We only say
    which keys; the caller presses them. Touching (gap <= touch_px) = arrived, no keys."""
    rocks = _rocks(bgr)
    out = nearest(bgr, left, top, rocks)
    out.update(keys=[], arrived=False)
    if rocks:
        r, P = rocks[0], td.player_px(bgr.shape)
        if td.gap(r, P) <= td.T["touch_px"]:
            out["arrived"] = True
        else:
            out["keys"] = sorted(td.safe_keys(td.SECTOR_KEYS[td.sector_toward(r[0] - P[0], r[1] - P[1])]))
    return out


def _look():
    """(picture, left, top) of the Roblox window now, with the danger floors checked, or None."""
    global _scr
    if fm.roblox_window() is None:  # (Screen would quietly keep looking at the last area)
        return None
    _scr = _scr or fm.Screen()
    bgr = _scr.grab_color()
    td._prev["screen_w"] = bgr.shape[1]  # (safe_keys scales its distances by it, as scan() sets it)
    td.check_danger(bgr)
    return bgr, _scr.mon["left"], _scr.mon["top"]


# --------------------------------------------------------------------------- the walk/mine session
# What the macro's own loop does between F6 and F8, as far as it is vision: the tracker (how far
# we walked), scan() (where we are, leftover bases of mined rocks hidden), allowed_rock (the leash,
# the boss arena), and the mining watch. Still no input: the caller holds keys and the mouse button.
def _session_look():
    """(gray, bgr, rocks, left, top), or an error reply. One look as the macro takes it."""
    global _scr
    if fm.roblox_window() is None:
        _halt()  # (never leave keys down for another window)
        return {"ok": False, "error": "roblox_not_in_front"}
    _scr = _scr or fm.Screen()
    if not S["on"]:
        _reset()
    fm.Ctl.running = True  # (resumes after stop)
    try:
        gray, bgr = td.grab(_scr)
    except td.Paused:
        _halt()
        return {"ok": False, "error": "roblox_not_in_front"}
    S["seen_at"] = td._prev.get("tr")  # how far the picture had slid when this one was taken (grab() sets it)
    S["pic_t"] = td.TRACK.frame[1] if td.tracking() and td.TRACK.frame else time.time()  # when the picture was taken
    if time.time() - S["disc_t"] > 1.0:
        S["disc_t"] = time.time()
        if td.disconnected(gray):
            return {"ok": False, "error": "disconnected"}
    return gray, bgr, td.scan(bgr), _scr.mon["left"], _scr.mon["top"]


def _full(gray):
    """td.stash_full, at most once a second (it was 0.17 s of every 0.4 s look; the notice stays up)."""
    if time.time() - S["full_t"] < 1.0:
        return False
    S["full_t"] = time.time()
    return bool(td.stash_full(gray))


def _reset():
    """Start of a run (F6): here is home, no rocks remembered as mined."""
    td.WORLD.update(x=0.0, y=0.0)
    td.SHED.update(x=None, y=None)
    td.MINED.clear()
    td._prev["rocks"] = None
    S.update(on=True, target=None, mine=None, disc_t=0.0, w=None)
    fm.Ctl.running, fm.Ctl.quit = True, False  # (the tracker only runs at full speed while running)
    try:
        td.map_load()
    except Exception:
        traceback.print_exc()


def reset():
    _reset()
    return {"ok": True}


def _halt():
    """Let go of every key and button (as events) and tell the tracker to stop watching for the rock."""
    td.stop_off()
    fm.release_all()
    td._prev["sent_keys"] = set()


def stop():
    """Pause: the tracker idles, but home, the mined spots and the target are kept (the next look resumes)."""
    _halt()
    fm.Ctl.running = False
    return {"ok": True}


def _dist(a, b):
    return math.hypot(a[0] - b[0], a[1] - b[1])


def _why_not(r, P):
    """Why allowed_rock() says no to this rock ('' = it is allowed): the same tests, in the same order."""
    T = td.T
    if not td.wanted(r):
        return "unwanted kind"
    if not td.map_allows(r):
        return "not on a known rock spot"
    wx = td.WORLD["x"] + (r[0] - P[0]) / td.ZOOM["z"]
    wy = td.WORLD["y"] + (r[1] - P[1]) / td.ZOOM["z"]
    rb = td.stall_box("rock_box")
    if rb is not None:
        if not (rb[0] <= wx <= rb[2] and rb[1] <= wy <= rb[3]):
            return "outside the rock box"
    else:
        unsure = td._prev.get("home_unsure")
        if not (unsure or td.from_home(r, P) <= T["leash_px"]):
            return f"{td.from_home(r, P):.0f}px from home (leash {T['leash_px']})"
        if not (unsure or td.inside_bounds(wx, wy)):
            return "outside the walk bounds"
    if not td.danger_at(r[0], r[1]) > td.safe_px("arena_keep_px"):
        return "near the boss arena"
    if td.near_stall(r, P):
        return "near the stall"
    return ""


def _held():
    return sorted(fm.HELD_KEYS & set(td.MOVE_KEYS))


def _walk():
    """One look of the macro's own approach() loop (forge_topdown.py ~2732-2948), kept state in S["w"]:
    picks the rock (rocks within the leash, yellow first, then nearest), follows it from look to look
    (putting up with track_misses unseen frames), holds the keys CONTINUOUSLY and lets the tracker let
    go at the rock (that arrives here as key-up events), sprints when far, goes round rocks in the
    way, notices bumping into the rock, steps aside when blocked. state: walking | arrived | none
    (nothing near home) | lost | inside_rock | full | stuck."""
    if td.T.get("mine") == "ore_hunt":  # its rock choice (rock_cost, the ore checks) isn't ported: don't quietly do something else
        return {"ok": False, "error": "ore_hunt_not_supported"}
    look = _session_look()
    if isinstance(look, dict):
        return look
    gray, bgr, rocks, left, top = look
    T, now, seen_at = td.T, time.time(), S["seen_at"]
    out = {"ok": True, "state": "walking", "keys": [], "arrived": False, "rock": None, "danger": _danger()}
    if _full(gray):
        _halt()
        return {**out, "state": "full"}
    if td._prev.get("inside_rock"):
        _halt()
        return {**out, "state": "inside_rock"}
    P = td.player_px(bgr.shape)
    W = S["w"]
    if W is None:
        inside = [r for r in rocks if td.allowed_rock(r, P)]
        if not inside:
            _halt()
            return {**out, "state": "none"}
        t = min([r for r in inside if r[4]] or inside, key=lambda r: r[3])
        cand = []  # the nearest few rocks in view and what became of each (why the pick is what it is)
        for r in sorted(rocks, key=lambda r: r[3])[:8]:
            spot = min(td.MINED, key=lambda m: _dist(m, r), default=None)
            cand.append(f"({r[0]:.0f},{r[1]:.0f}) {'YELLOW' if r[4] else 'grey'} gap {r[3]:.0f} area {r[2]:.0f}"
                        + (f" [{_why_not(r, P) or 'ok'}]" if r not in inside or r is t else " [ok]")
                        + (f" mined-spot {_dist(spot, r):.0f}px/size {spot[3] and round(spot[3])}" if spot and r[3] < 100 else "")
                        + (" <-" if r is t else ""))
        td.log(f"[walk] {len(rocks)} rocks in view, {len(inside)} allowed: " + " | ".join(cand))
        W = S["w"] = {"target": t, "sector": None, "best": float("inf"), "last_better": now, "sidesteps": 0,
                      "misses": 0, "start": now}
        td.log(f"[walk] going to {'YELLOW ' if t[4] else ''}rock at ({t[0]:.0f},{t[1]:.0f}), edge {td.gap(t, P):.0f}px away, "
               f"{td.from_home(t, P):.0f}px from home")
    else:
        # keep following the same rock: it moved on screen by as much as everything else did
        t = W["target"]
        sx, sy = td._prev["shift"]
        t = (t[0] + sx, t[1] + sy) + tuple(t[2:])
        near = [r for r in rocks if _dist(r, t) < T["track_px"] and td.wanted(r)]
        if t[4] and near:  # a grey rock next to a yellow one isn't it (as in approach)
            yel = [r for r in near if r[4]]
            near = yel or [r[:4] + (True,) + r[5:] for r in near if _dist(r, t) < T.get("track_same_px", 80)]
        elif not t[4]:
            near = [r for r in near if not r[4]]
        if not near and t[4]:
            near = [r for r in rocks if r[4]]  # a yellow rock: there are few, so the nearest yellow one is it
        if not near:
            W["misses"] += 1
            if W["misses"] > T["track_misses"]:
                td.log(f"[walk] lost track of the rock: expected at ({t[0]:.0f},{t[1]:.0f}) after a "
                       f"{math.hypot(*td._prev['shift']):.0f}px slide, {len(rocks)} rocks in view"
                       + (f", nearest {min(_dist(r, t) for r in rocks):.0f}px from there" if rocks else "")
                       + f", hidden as mined: {td.hidden(t)}, {len(td.MINED)} spots remembered")
                _halt()
                S["w"] = None
                return {**out, "state": "lost"}
            # keep heading for where it should be: it's probably just a missed frame
            W["target"] = t
            d = td.since_seen(seen_at)
            td.hold_toward(td.SECTOR_KEYS[td.sector_toward(t[0] + d[0] - P[0], t[1] + d[1] - P[1], W["sector"])], t, P, seen_at)
            return {**out, "keys": _held(), "misses": W["misses"]}
        W["misses"] = 0
        t = W["target"] = min(near, key=lambda r: _dist(r, t))
    if now - W["start"] > T["approach_timeout_s"]:
        _halt()
        td.remember_mined(t, T["skip_s"], hide_all=True)
        S["w"] = None
        return {**out, "state": "stuck"}
    # where the rock is NOW: the picture is a whole look old, and we kept walking
    d = td.since_seen(seen_at)
    dx, dy = t[0] + d[0] - P[0], t[1] + d[1] - P[1]
    g = td.gap_now(t, P, d)
    here = (t[0] + d[0], t[1] + d[1]) + t[2:3] + (g,) + t[4:]
    out.update(gap=round(float(g), 1), rock=_rock(t, left, top))
    if g <= T["touch_px"]:
        td.log(f"[walk] touching the rock (gap {g:.0f}px)")
        _halt()
        S["target"], S["last_sector"], S["w"] = here, W["sector"], None
        return {**out, "state": "arrived", "arrived": True, "rock": _rock(here, left, top)}
    if W["best"] < T["slow_zone_px"] and g > W["best"] + T.get("overshoot_px", 25):
        td.log(f"[walk] went past the rock (closest {W['best']:.0f}px, now {g:.0f}px, {now - W['start']:.1f}s into the walk, "
               f"keys {'+'.join(sorted(td.SECTOR_KEYS[W['sector']])) if W['sector'] is not None else '-'})")
        W["best"] = g
    if g < W["best"] - 3:
        W["best"], W["last_better"] = g, now
    elif g <= T["bump_px"] and now - W["last_better"] > T["contact_s"]:
        td.log(f"[walk] bumped into the rock (gap {g:.0f}px) - mining")
        _halt()
        S["target"], S["last_sector"], S["w"] = here, W["sector"], None
        return {**out, "state": "arrived", "arrived": True, "rock": _rock(here, left, top)}
    elif now - W["last_better"] > T["stuck_s"]:
        moved = td.TRACK.moved_since(W["last_better"]) if td.tracking() else None
        how = f"gap {g:.0f}px; " + (f"we moved {moved:.0f}px" if moved is not None else "the tracker couldn't see how far we moved") \
            + f" in the last {now - W['last_better']:.1f}s, keys {'+'.join(sorted(td.SECTOR_KEYS[W['sector']])) if W['sector'] is not None else 'none'}"
        _halt()
        if W["sidesteps"] < 2:  # something (a pillar, a wall) is in the way: step sideways, then try again
            W["sidesteps"] += 1
            side = 1 if W["sidesteps"] == 1 else -1
            td.log(f"[walk] blocked ({how}) - stepping around ({W['sidesteps']}/2)")
            td.step_toward(-dy * side, dx * side, T["sidestep_s"] * 1.5)
            W["best"], W["last_better"] = float("inf"), time.time()
            return out
        td.log(f"[walk] can't get to this rock ({how}) - skipping it for a while")
        td.remember_mined(t, T["skip_s"], hide_all=True)
        S["w"] = None
        return {**out, "state": "stuck"}
    if T["sprint"] and g > T["sprint_on_px"]:
        td.key_down("shift")
    elif not T["sprint"] or g < T["sprint_off_px"]:
        td.key_up("shift")
    if g >= T["slow_zone_px"] and T.get("avoid_rocks", True):  # another rock in the way: aim beside it
        me_now = (P[0] - d[0], P[1] - d[1])
        way = td.steer_around(rocks, t, me_now, bgr.shape[1])
        if way is not None:
            dx, dy = way[0][0] - me_now[0], way[0][1] - me_now[1]
    # near the rock: always the direction closest to it (the macro: keeping the old one slid past the rock's side)
    W["sector"] = td.sector_toward(dx, dy, W["sector"] if g >= T["slow_zone_px"] else None)
    td.hold_toward(td.SECTOR_KEYS[W["sector"]], t, P, seen_at)
    return {**out, "keys": _held()}


def walk():
    t0 = time.time()
    out = _walk()
    if out.get("ok"):
        state = out["state"]
        if state != S.get("last_state"):
            td.log(f"[walk] {S.get('last_state')} -> {state}")
            S["last_state"] = state
        if "gap" in out:
            td.log(f"[walk] look {time.time() - t0:.2f}s, gap {out['gap']:.0f}px, keys {''.join(out['keys']) or '-'}"
                   f"{' shift' if 'shift' in fm.HELD_KEYS else ''}, misses {out.get('misses', 0)}, slid {math.hypot(*td._prev['shift']):.0f}px")
    else:
        td.log(f"[walk] {out['error']}")
    return out


def mine_start():
    td.log("[mine] at the rock - swinging")
    T, now = td.T, time.time()
    times = S.setdefault("mine_times", [])  # how long this run's rocks took: a rock still whole well past that was probably not faced
    usual = statistics.median(times[-30:]) if len(times) >= 5 else 12.0
    S["mine"] = {"start": now, "target": S["target"], "sizes": [], "baseline": None, "shrunk": 0,
                 "gone": 0, "gone_since": None, "first": True, "next_nudge": 0.0, "closeups": 0, "backs": 0,
                 "facing": S.get("last_sector"), "next_reface": 0.0, "queue": [],
                 "redo_at": now + max(T.get("redo_min_s", 15.0), 1.3 * usual)}
    return {"ok": True}


def _mine_check():
    """One look while swinging at the rock we walked up to (mine_start first). state: mining |
    mined | full | gave_up | closeup. `swing` = hold the mouse button; `keys` + `hold_ms` = a short
    step (toward the rock to face it / get closer, or back off when the camera went into it).
    The macro's own rules: the rock is gone after gone_checks looks without it for gone_min_s, or
    when it shrank to its base; the same leftover-base hiding (remember_mined) as the macro."""
    M = S["mine"]
    if M is None:
        return {"ok": False, "error": "no_mine_started"}
    if M["queue"]:
        keys, ms = M["queue"].pop(0)
        return {"ok": True, "state": "mining", "swing": True, "keys": keys, "hold_ms": ms, "gone": M["gone"],
                "elapsed": round(time.time() - M["start"], 1)}
    look = _session_look()
    if isinstance(look, dict):
        return look
    gray, bgr, rocks, left, top = look
    T, now = td.T, time.time()
    out = {"ok": True, "state": "mining", "swing": False, "keys": [], "hold_ms": 0,
           "gone": M["gone"], "elapsed": round(now - M["start"], 1)}
    if _full(gray):
        return {**out, "state": "full"}
    P = td.player_px(bgr.shape)
    tgt = M["target"] or (rocks[0] if rocks else None)
    if now - M["start"] >= fm.CFG["mining"]["max_mine_s"]:
        if tgt:
            td.remember_mined(tgt, T["skip_s"], hide_all=True)
        return {**out, "state": "gave_up"}
    if td._prev.get("closeup"):
        # the camera went into the rock: not it breaking. Stop swinging, step back, carry on - or leave it
        M["closeups"] += 1
        if M["closeups"] >= T.get("closeup_back_frames", 2) and tgt:
            M["closeups"], M["backs"] = 0, M["backs"] + 1
            if M["backs"] > T.get("closeup_max_backs", 3):
                td.remember_mined(tgt, T["skip_s"], hide_all=True)
                return {**out, "state": "closeup"}
            out["keys"] = sorted(td.safe_keys(td.keys_toward(P[0] - tgt[0], P[1] - tgt[1])))
            out["hold_ms"] = int(1000 * T.get("closeup_back_s", 0.2))
        return out
    if td._prev.get("inside_rock"):  # a rock spawned on us: swing our way out
        return {**out, "swing": True}
    near = [r for r in rocks if td.gap(r, P) <= 2 * T["touch_px"] and td.wanted(r)]
    if near:
        M["gone"], M["gone_since"], M["closeups"] = 0, None, 0
        out["swing"] = True
        tgt = M["target"] = min(near, key=lambda r: _dist(r, tgt)) if tgt else near[0]
        g = td.gap(tgt, P)
        if M["baseline"] is None:  # its normal size: the median while standing next to it
            if not M["first"] and g <= T["touch_px"]:
                M["sizes"].append(tgt[2])
                if len(M["sizes"]) >= 4:
                    M["baseline"] = statistics.median(M["sizes"])
        else:  # broken, but its base is left behind: the 'rock' got much smaller
            M["shrunk"] = M["shrunk"] + 1 if tgt[2] < T["base_area_frac"] * M["baseline"] else 0
            if M["shrunk"] >= 3:
                td.remember_mined(tgt, size=M["baseline"])
                return {**out, "state": "mined", "swing": False}
        dx, dy = tgt[0] - P[0], tgt[1] - P[1]
        want = td.sector_toward(dx, dy)
        if M["first"] or (g > T["touch_px"] and now >= M["next_nudge"]):
            # first a tiny step toward it so the character faces it; later only if it isn't touching
            out["keys"] = sorted(td.safe_keys(td.keys_toward(dx, dy)))
            out["hold_ms"] = int(1000 * (T["nudge_s"] if M["first"] else T["close_step_s"]))
            M["first"], M["next_nudge"], M["facing"] = False, now + 1.0, want
            M["next_reface"] = now + T["reface_every_s"]
        elif now >= M["next_reface"]:
            # touching, but is the rock still in FRONT of us? (adjusting while it is makes the swings miss)
            if now >= M["redo_at"]:
                td.log(f"[mine] still whole after {now - M['start']:.0f}s - not facing it? backing off and walking into it again")
                out["keys"] = sorted(td.safe_keys(td.keys_toward(-dx, -dy)))
                out["hold_ms"] = int(1000 * T.get("redo_back_s", 0.3))
                M["queue"].append((sorted(td.safe_keys(td.keys_toward(dx, dy))), int(1000 * T.get("redo_in_s", 0.5))))
                M["facing"], M["redo_at"] = want, now + T.get("redo_every_s", 10.0)
            elif M["facing"] is not None and min((want - M["facing"]) % 8, (M["facing"] - want) % 8) >= 2:
                td.log("[mine] the rock isn't in front of us - turning to face it")
                out["keys"] = sorted(td.safe_keys(td.keys_toward(dx, dy)))
                out["hold_ms"] = int(1000 * T["nudge_s"])
                M["facing"] = want
            M["next_reface"] = now + T["reface_every_s"]
        return out
    if M["gone"] == 0 and tgt:  # first look without it: say what could explain that
        spot = min(td.MINED, key=lambda m: _dist(m, tgt), default=None)
        td.log(f"[mine] rock out of sight after {now - M['start']:.1f}s (area {tgt[2]:.0f}, gap {td.gap(tgt, P):.0f}px): "
               f"{len(rocks)} rocks in view" + (f", nearest {min(td.gap(r, P) for r in rocks):.0f}px away" if rocks else "")
               + (f"; nearest remembered spot {_dist(spot, tgt):.0f}px away (size {spot[3] and round(spot[3])}, "
                  f"hides it: {td.hidden(tgt)})" if spot else ""))
    M["gone"] += 1  # (stop swinging while we make sure it's gone)
    M["gone_since"] = M["gone_since"] or now
    out["gone"] = M["gone"]
    if M["gone"] >= T["gone_checks"] and now - M["gone_since"] >= T.get("gone_min_s", 2.0) and tgt:
        td.remember_mined(tgt, size=max(M["baseline"] or 0, tgt[2]))
        return {**out, "state": "mined"}
    return out



def mine_check():
    M = S["mine"]
    out = _mine_check()
    if M is not None and out.get("state") == "mined" and M["baseline"] is not None:
        S.setdefault("mine_times", []).append(time.time() - M["start"])
    if M is not None and out.get("ok"):
        td.log(f"[mine] {out['state']} {out['elapsed']}s, swing {out['swing']}, keys {''.join(out['keys']) or '-'}"
               f"{' hold ' + str(out['hold_ms']) + 'ms' if out['hold_ms'] else ''}, gone {out['gone']}, "
               f"baseline {M['baseline'] and round(M['baseline'])}, shrunk {M['shrunk']}")
    elif not out.get("ok"):
        td.log(f"[mine] {out['error']}")
    if out.get("state") in ("mined", "full", "gave_up", "closeup"):  # done with this rock: the walk picks a new one
        S["target"], S["mine"] = None, None
    return out


def handle(req):
    cmd = req.get("cmd")
    if cmd == "quit":
        stop()
        return {"ok": True}
    if cmd == "ping":
        return {"ok": True}
    if cmd in ("reset", "stop", "walk", "mine_start", "mine_check"):
        return globals()[cmd]()
    if cmd in ("nearest_rock", "rocks", "player", "step"):
        look = _look()
        if look is None:
            return {"ok": False, "error": "roblox_not_in_front"}
        bgr, left, top = look
        if cmd == "nearest_rock":
            return {"ok": True, **nearest(bgr, left, top)}
        if cmd == "step":
            return {"ok": True, **step(bgr, left, top)}
        if cmd == "player":
            x, y = td.player_px(bgr.shape)
            return {"ok": True, "x": int(left + x), "y": int(top + y), "touch_px": td.T["touch_px"],
                    "window": [left, top, bgr.shape[1], bgr.shape[0]]}
        n = min(max(int(req.get("n", 5)), 1), 20)
        return {"ok": True, "rocks": [_rock(r, left, top) for r in _rocks(bgr)[:n]],
                "field": bool(td.FIELD["on"]), "danger": _danger()}
    return {"ok": False, "error": "unknown_cmd"}


def main():
    global _proto
    _proto = _quiet_stdout()
    try:
        _load()
    except Exception as ex:
        traceback.print_exc()
        send({"event": "fatal", "error": f"{type(ex).__name__}: {ex}"})
        return 1
    td.log(f"[helper] started, keys: {'pressed by the helper itself (--direct-keys)' if DIRECT_KEYS else 'pressed by AHK (events)'}")
    send({"event": "ready", "version": VERSION, "direct_keys": DIRECT_KEYS})
    try:
        for line in sys.stdin:  # ends when AHK closes the pipe (or dies): no orphan helper
            if not line.strip():
                continue
            try:
                req = json.loads(line)
                if not isinstance(req, dict):
                    raise ValueError
            except ValueError:
                send({"id": None, "ok": False, "error": "bad_json"})
                continue
            try:
                resp = handle(req)
            except Exception:
                traceback.print_exc()
                resp = {"ok": False, "error": "internal"}
            send({"id": req.get("id"), **resp})
            if req.get("cmd") == "quit":
                break
    finally:
        try:
            stop()  # however we end: let go of every key and button (in --direct-keys mode they are really down)
        except Exception:
            traceback.print_exc()
    return 0


if __name__ == "__main__":
    sys.exit(main())
