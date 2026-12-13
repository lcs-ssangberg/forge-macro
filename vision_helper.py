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


def nearest(bgr, left=0, top=0):
    """The nearest wanted rock in a picture whose top-left is at screen (left, top).
    Same chain scan() uses (find_rocks, then not_by_pillar), nearest edge first."""
    rocks = [r for r in td.not_by_pillar(bgr, td.find_rocks(bgr)) if td.wanted(r)]
    out = {"rock": None, "rocks": len(rocks), "field": bool(td.FIELD["on"])}
    if rocks:
        r = rocks[0]
        out["rock"] = {"x": int(left + r[0]), "y": int(top + r[1]),
                       "kind": "yellow" if r[4] else "grey", "distance": round(float(r[3]), 1)}
    return out


def handle(req):
    global _scr
    cmd = req.get("cmd")
    if cmd in ("ping", "quit"):
        return {"ok": True}
    if cmd == "nearest_rock":
        if fm.roblox_window() is None:  # (Screen would quietly keep looking at the last area)
            return {"ok": False, "error": "roblox_not_in_front"}
        _scr = _scr or fm.Screen()
        bgr = _scr.grab_color()
        return {"ok": True, **nearest(bgr, _scr.mon["left"], _scr.mon["top"])}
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
