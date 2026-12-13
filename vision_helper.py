"""
Vision helper for the AutoHotkey side (hybrid step 1). Started once by AHK; reads one JSON request
per line on stdin and answers one JSON line on stdout. See docs/protocol.md.

It only LOOKS: it reuses forge_topdown's rock finding and never presses a key or clicks.
Everything else that gets printed (the macro's own print/log lines, pip) goes to
%LOCALAPPDATA%\\ForgeMacro\\vision_helper.log so it can't corrupt the JSON.
"""
import json
import os
import sys
import traceback

VERSION = 1
fm = td = None  # forge_macro / forge_topdown, imported by _load() (after stdout is made safe)
_scr = None     # the Screen, made on the first nearest_rock


def _quiet_stdout():
    """Keep the real stdout for protocol lines only; send fd 1 and fd 2 (and so every print, and
    child processes like pip) to the log file. Returns the protocol stream."""
    proto = os.fdopen(os.dup(1), "w", buffering=1, newline="\n", encoding="utf-8")  # (python -u doesn't cover this one)
    base = os.environ.get("LOCALAPPDATA") or os.path.dirname(os.path.abspath(__file__))
    os.makedirs(os.path.join(base, "ForgeMacro"), exist_ok=True)
    fd = os.open(os.path.join(base, "ForgeMacro", "vision_helper.log"), os.O_WRONLY | os.O_CREAT | os.O_APPEND)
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

    def refuse(*a, **k):
        raise RuntimeError("vision_helper never sends keys or clicks")
    for mod, names in ((fm.pydirectinput, "keyDown keyUp press typewrite write hotkey mouseDown mouseUp click "
                        "leftClick rightClick middleClick doubleClick tripleClick moveTo moveRel move scroll "
                        "vscroll hscroll drag dragTo dragRel"),
                       (fm.keyboard, "press release send write press_and_release play")):
        for n in names.split():
            if hasattr(mod, n):
                setattr(mod, n, refuse)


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


def handle(req):
    cmd = req.get("cmd")
    if cmd in ("ping", "quit"):
        return {"ok": True}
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
    proto = _quiet_stdout()

    def send(obj):
        proto.write(json.dumps(obj) + "\n")
        proto.flush()

    try:
        _load()
    except Exception as ex:
        traceback.print_exc()
        send({"event": "fatal", "error": f"{type(ex).__name__}: {ex}"})
        return 1
    send({"event": "ready", "version": VERSION})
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
    return 0


if __name__ == "__main__":
    sys.exit(main())
