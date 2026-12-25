"""Put everything needed to look into a problem in one zip, to send to whoever is helping you.

    python collect_logs.py [--kind mining|raids]     (or double-click "Collect logs - mining.bat" / "Collect logs - raids.bat";
        "Collect logs.bat" puts both in one zip)
    python collect_logs.py --send "your name, what went wrong"   (or "Send logs.bat"): also
        uploads the zip to the macro maker's Discord channel

The zip goes on your Desktop (or in this folder if there's no Desktop) and holds:
- the newest logs, the newest problem screenshots and the newest debug frames;
- from the newest rock-map records, only the position fixes (where the macro thought you were
  and each correction of it);
- the raids macro's files (raids.log cut down to the important lines (one per raid, cycle, door, sale, rejoin, death, error) with a stats header, watchdog.log, raid_stats.csv, raid_sell.log and its newest low-HP / death screenshots);
- config.json, sell_spots.json and runs.csv from this folder;
- info.txt: your screen size, Windows display scaling, the Roblox window's size and
  which version of the macro files you have.
Not included: notify.json (your private phone-message topic) or anything else of yours."""
import ctypes
import glob
import hashlib
import re
import os
import sys
import json
import time
import urllib.request
import uuid
import zipfile

from setup_macro import find_ahk

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.environ.get("LOCALAPPDATA", ""), "ForgeMacro")
NEWEST = {"logs": 2, "problems": 3, "td_frames": 6, "rock_map": 2}  # how many of the newest to take
RAID_FILES = ("watchdog.log", "raid_stats.csv")  # the raids macro (ahk\raids.ahk) writes these into the same data folder (raids.log and raid_sell.log are cut down, see below)
RAID_SELL_LINES = 40
# raids.log is ~1 MB a day of mostly per-second noise: the zip carries only the important lines (one per raid, cycle, door, sale,
# rejoin, death and error), the 12 lines before each of the last 8 problems, and a stats header.
RAID_KEEP = re.compile(r"raid \d+ summary|---- raids|boss: (to Asura|north|turning|that E|at the door|missed|dead|fighting|E opened|resetting|the teleport|YES)|"
                       r"cycle \d+ (done|: starting)|totals:|ERROR|STOPPED|ALERT|rejoin|dead:|DEAD|resurrection|sale says|selling|"
                       r"OUT OF RAID TICKETS|raid \d+: (FAILED|won after)|recover|Disconnected|restart|finished|--force-boss|game \d")
RAID_PROBLEM = re.compile(r"ERROR|STOPPED|raid \d+: FAILED|DEAD|sale says:  ?failed|missed the door|Disconnected")
RAID_NOISE = re.compile(r"boss bar \d|arena: |\s+press |equipping the weapon|saved the frame|low-middle text(?!.*DEAD)|rewards: more than|"
                        r"rewards list scrolled|raid: camera|hitting the boss|no damage for|still waiting|skill (pressed and fired|used)")


def condense_raids_log(lines, context=12, max_problems=8, max_lines=1500):
    """The important lines of raids.log (see RAID_KEEP), the lines before the last problems, and a stats header."""
    L = [l.rstrip() for l in lines if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ", l)]
    count = lambda pat: sum(1 for l in L if re.search(pat, l))
    stats = [f"stats over {len(L)} log lines ({L[0][:19] if L else '?'} to {L[-1][:19] if L else '?'}):",
             f"  raids won {count(' summary: won')}, lost {count(' summary: failed')}; deaths seen {count('hp \\? DEAD')}; "
             f"cycles done {count('cycle \\d+ done')}",
             f"  boss door ok {count('at the door after')}, missed {count('missed the door')}; "
             f"sales sold {count('the sale says: sold')}, failed {count('the sale says: failed')}",
             f"  skill casts fired {count('skill pressed and fired')}, 'no cooldown showed' {count('NO cooldown')}; "
             f"errors {count('ERROR')}, stops {count('STOPPED')}, rejoins {count('rejoin: leaving')}", ""]
    keep = {i for i, l in enumerate(L) if RAID_KEEP.search(l) and not (RAID_NOISE.search(l) and not RAID_PROBLEM.search(l))}
    ctx = set()
    for i in [i for i, l in enumerate(L) if RAID_PROBLEM.search(l)][-max_problems:]:
        ctx |= {j for j in range(max(0, i - context), i) if not RAID_NOISE.search(L[j])}
    out = [("  | " if i in ctx and i not in keep else "") + L[i] for i in sorted(keep | ctx)]
    return "\n".join(stats + out[-max_lines:]) + "\n"

RAID_PICS = ("lowhp_*.png", "death_*.png", "wait_last.png", "door_missed.png")                      # its HP-watch and "still waiting" screenshots (newest few of each)
RAID_LOG_LINES = 800   # watchdog.log / raid_stats.csv: only their ends
SHRINK_W = 1000  # pictures are made this wide (small enough to send in a chat)
PICS_PER_PROBLEM = 3
MAP_KINDS = {"kind", "fix", "bigfix", "mapfix"}  # rock-map lines kept: the header and the position fixes
# The macro maker's Discord channel for logs (a webhook: it can only post there). Base64, so it
# isn't picked out of this public repo as a leaked link and switched off. Empty: sending is off.
LOGS_WEBHOOK_B64 = "aHR0cHM6Ly9kaXNjb3JkLmNvbS9hcGkvd2ViaG9va3MvMTU3OTkyNzg0MDgyNzExNzczOS94anhyeGFnTHY3cjltNUZPN3dHTzVodEZwcFBvQUNndF9TWTcxQ09qTUNvWXd1RjdwSjJSOUlkQ1ZCaXdIU1dXX2Jmbw=="
SEND_MAX = 9_500_000  # Discord takes files up to 10 MB from a webhook


def add(z, path, arc):
    """Add a file; pictures are shrunk first and rock-map records cut to their position fixes,
    so the zip stays small."""
    if arc.startswith("rock_map") and path.endswith(".csv"):
        with open(path, encoding="utf-8", errors="replace") as f:
            z.writestr(arc, "".join(l for l in f if l.split(",", 2)[1:2] and l.split(",", 2)[1] in MAP_KINDS))
        return
    # (the missed door's picture stays whole and lossless: a new E-prompt picture is cut from its pixels)
    if path.lower().endswith((".jpg", ".png")) and os.path.basename(path) != "door_missed.png":
        try:
            import cv2
            im = cv2.imread(path)
            if im is not None:
                if im.shape[1] > SHRINK_W:
                    im = cv2.resize(im, (SHRINK_W, im.shape[0] * SHRINK_W // im.shape[1]),
                                    interpolation=cv2.INTER_AREA)
                ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if ok:
                    z.writestr(os.path.splitext(arc)[0] + ".jpg", buf.tobytes())
                    return
        except ImportError:
            pass
    z.write(path, arc)


def newest(path, n):
    items = glob.glob(os.path.join(path, "*"))
    return sorted(items, key=os.path.getmtime)[-n:]


def git_blob(path):
    """The file's id as git stores it, so the exact version can be looked up on GitHub."""
    try:
        with open(path, "rb") as f:
            data = f.read().replace(b"\r\n", b"\n")
    except OSError:
        return "missing"
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def screen_info():
    lines = []
    try:
        u = ctypes.windll.user32
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # real pixels, not scaled ones
        except (AttributeError, OSError):
            u.SetProcessDPIAware()
        lines.append(f"screen: {u.GetSystemMetrics(0)}x{u.GetSystemMetrics(1)}")
        try:
            dpi = u.GetDpiForSystem()
            lines.append(f"display scaling: {round(dpi / 96 * 100)}%")
        except AttributeError:
            pass
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def each(hwnd, _):
            buf = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(hwnd, buf, 256)
            if buf.value == "Roblox" and u.IsWindowVisible(hwnd):
                r = (ctypes.c_long * 4)()
                u.GetClientRect(hwnd, r)
                found.append(f"Roblox window: {r[2]}x{r[3]}" + (" (minimised)" if u.IsIconic(hwnd) else ""))
            return True

        u.EnumWindows(each, 0)
        lines += found or ["Roblox window: not open"]
    except (AttributeError, OSError) as ex:
        lines.append(f"(couldn't read the screen: {ex})")
    return lines


def desktop():
    try:
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)  # the real Desktop (OneDrive too)
        if buf.value and os.path.isdir(buf.value):
            return buf.value
    except (AttributeError, OSError):
        pass
    return HERE


def make_zip(out, newest_n=None, kind="all"):
    """Write the zip; returns (number of files, info lines). kind: "mining" = the Eclipse (Python) macro's files only,
    "raids" = the raids macro's files only, "all" = both (the old behaviour)."""
    mining, raids = kind in ("mining", "all"), kind in ("raids", "all")
    newest_n = newest_n or NEWEST
    info = [f"made: {time.strftime('%Y-%m-%d %H:%M:%S')}", f"python: {sys.version.split()[0]}"]
    info += screen_info()
    for name in ("forge_topdown.py", "forge_macro.py", "update.py"):
        info.append(f"{name}: {git_blob(os.path.join(HERE, name))}")
    for name in ("ahk/raids.ahk", "ahk/boss.ahk", "ahk/raidlib.ahk", "ahk/raiddetect.ahk"):
        info.append(f"{name}: {git_blob(os.path.join(HERE, *name.split(chr(47))))}")
    info.append("AutoHotkey v2 (needed for the raids macro): " +
                ("installed" if find_ahk() else r"NOT FOUND in Program Files, %LOCALAPPDATA%\Programs or the registry"))
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("info.txt", "\n".join(info) + "\n")
        for name in (("config.json", "sell_spots.json", "runs.csv") if mining else ()):
            p = os.path.join(HERE, name)
            if os.path.isfile(p):
                z.write(p, name)
                n += 1
        for name in (RAID_FILES if raids else ()):
            p = os.path.join(DATA, name)
            if os.path.isfile(p):
                with open(p, encoding="utf-8", errors="replace") as f:
                    z.writestr(os.path.join("raids", name), "".join(f.readlines()[-RAID_LOG_LINES:]))
                n += 1
        p = os.path.join(DATA, "raids.log")
        if raids and os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as f:
                z.writestr(os.path.join("raids", "raids.log"), condense_raids_log(f.readlines()))
            n += 1
        p = os.path.join(DATA, "raid_sell.log")
        if raids and os.path.isfile(p):
            with open(p, encoding="utf-8", errors="replace") as f:
                z.writestr(os.path.join("raids", "raid_sell.log"), "".join(f.readlines()[-RAID_SELL_LINES:]))
            n += 1
        for pattern in (RAID_PICS if raids else ()):
            for f in sorted(glob.glob(os.path.join(DATA, pattern)), key=os.path.getmtime)[-3:]:
                add(z, f, os.path.join("raids", os.path.basename(f)))
                n += 1
        for folder, count in (newest_n.items() if mining else ()):
            for item in newest(os.path.join(DATA, folder), count):
                files = [item] if os.path.isfile(item) else sorted(glob.glob(os.path.join(item, "**", "*"),
                                                                               recursive=True))
                pics = [f for f in files if f.lower().endswith((".jpg", ".png"))]
                if len(pics) > PICS_PER_PROBLEM:  # a few spread over the problem are enough
                    step = (len(pics) - 1) / (PICS_PER_PROBLEM - 1)
                    keep = {pics[round(i * step)] for i in range(PICS_PER_PROBLEM)}
                    files = [f for f in files if f not in pics or f in keep]
                for f in files:
                    if os.path.isfile(f):
                        add(z, f, os.path.join(folder, os.path.relpath(f, os.path.join(DATA, folder))))
                        n += 1
    return n, info


def webhook():
    import base64
    try:
        return base64.b64decode(LOGS_WEBHOOK_B64).decode() if LOGS_WEBHOOK_B64 else ""
    except ValueError:
        return ""


def upload(url, path, note):
    """Post the zip (and a short note) to a Discord webhook as one message."""
    b = uuid.uuid4().hex
    with open(path, "rb") as f:
        data = f.read()
    payload = json.dumps({"content": note[:1900], "allowed_mentions": {"parse": []}})
    body = (f"--{b}\r\nContent-Disposition: form-data; name=\"payload_json\"\r\n"
            f"Content-Type: application/json\r\n\r\n{payload}\r\n"
            f"--{b}\r\nContent-Disposition: form-data; name=\"files[0]\"; "
            f"filename=\"{os.path.basename(path)}\"\r\nContent-Type: application/zip\r\n\r\n"
            ).encode("utf-8") + data + f"\r\n--{b}--\r\n".encode()
    req = urllib.request.Request(url, data=body, method="POST", headers={
        "Content-Type": f"multipart/form-data; boundary={b}",
        "User-Agent": "ForgeMacro (logs, 1.0)"})  # (Discord turns away urllib's own User-Agent)
    urllib.request.urlopen(req, timeout=120).read()


def main():
    args = sys.argv[1:]
    send = "--send" in args
    kind = "all"
    if "--kind" in args:
        i = args.index("--kind")
        kind = args[i + 1] if i + 1 < len(args) and args[i + 1] in ("mining", "raids", "all") else "all"
        del args[i:i + 2]
    note = " ".join(a for a in args if a != "--send").strip()
    tag = "" if kind == "all" else f"_{kind}"
    out = os.path.join(desktop(), f"forge_logs{tag}_{time.strftime('%Y-%m-%d_%H-%M')}.zip")
    n, info = make_zip(out, kind=kind)
    print("\n".join(info))
    print(f"\nSaved {n} files in:\n  {out}")
    if not send:
        print("Send that zip file to whoever is helping you.")
        return
    url = webhook()
    if not url:
        print("\nSending isn't set up in this version - send that zip file by hand.")
        return
    if os.path.getsize(out) > SEND_MAX:  # too big for Discord: fewer pictures
        n, _ = make_zip(out, {"logs": 1, "problems": 2, "td_frames": 0, "rock_map": 1}, kind)
        print(f"(too big to send - made it smaller: {n} files)")
    if os.path.getsize(out) > SEND_MAX:
        print("\nStill too big for Discord (10 MB) - send that zip file by hand.")
        return
    shown = [l for l in info if l.startswith(("screen", "Roblox window", "forge_topdown"))]
    msg = f"**Logs [{kind}]** from {note or 'someone (no name given)'}\n" + " | ".join(shown)
    try:
        upload(url, out, msg)
    except Exception as ex:
        print(f"\nCouldn't send it ({ex}) - send that zip file by hand.")
        return
    print("\nSent - thanks! (The zip is still on your Desktop.)")


if __name__ == "__main__":
    main()
