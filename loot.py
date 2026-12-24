"""What the macro picked up: raid rewards and Eclipse Temple pop-ups, for the app (forge_app.py).

- Every raid's reward panel is in raid_wins.log as OCR text: gold, tier, time and the item names (the amounts are too small for the OCR).
- raids.ahk saves a picture of the panel and forge_topdown.py one of the pick-up pop-up, in %LOCALAPPDATA%\\ForgeMacro\\loot.
  Those are read here, names with Windows' OCR (ahk/loot_ocr.ahk) and amounts by comparing the digits with templates/loot_digits.png.
  A picture that was read is deleted, one that couldn't be is kept in loot\\unread.
- loot\\stash.png is everything in the inventory (forge_topdown.py's read_stash): inventory.py reads it, and the next one replaces it.
Everything read goes to loot.json. Nothing here looks at the screen."""
import contextlib
import datetime
import difflib
import functools
import glob
import json
import msvcrt
import os
import re
import subprocess
import sys
import tempfile
import time

import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.environ.get("LOCALAPPDATA") or HERE, "ForgeMacro")
PICS = os.path.join(DATA, "loot")
STORE = os.path.join(DATA, "loot.json")
RUNES = ["Miner Shard", "Frost Speck", "Flame Spark", "Venom Crumb", "Chill Dust", "Blast Chip", "Drain Edge", "Thunder Shard",
         "Briar Notch", "Rage Mark", "Rot Stitch", "Ward Patch"]
EXTRA = {"Rune Enhancer": "Mythic", "Raid Ticket": "", "Eclipse Stone": "Legendary", "Resurrection Stone": "Legendary",
         "Weapon Mold": "Legendary", "Armor Mold": "Legendary"}
LEVELS = {"RARE": "II", "EPIC": "III"}  # a rune's level by the rarity on its card, for when the OCR drops the "II"
GLYPH = (16, 24)


def squash(s):
    """For comparing with OCR text: letters only, with the ones it mixes up (l, 1, I, |) made the same."""
    return re.sub(r"[^a-z]", "", re.sub(r"[l1|!]", "i", s.lower()))


@functools.lru_cache(None)
def known():
    with open(os.path.join(HERE, "app", "data.json"), encoding="utf-8") as f:
        ores = json.load(f)["ores"]
    out = {squash(n): n for n in list(ores) + list(EXTRA) if n != "Gold"}  # (the money on the panel, not the ore)
    for r in RUNES:
        for lv in ("", " I", " II", " III"):
            out[squash(r + lv)] = r + lv
    return out


@functools.lru_cache(None)
def item_name(text):
    """The item whose name these OCR words are, or None. ("Nanegos" -> Vanegos)"""
    s = squash(text)
    if len(s) < 4:
        return None
    if s in known():
        return known()[s]
    if s[0] == "n" and "v" + s[1:] in known():  # (a big V is often read as N: Nooite)
        return known()["v" + s[1:]]
    near = difflib.get_close_matches(s, [k for k in known() if abs(len(k) - len(s)) <= 2], 1, 0.84)
    return known()[near[0]] if near else None


# ----------------------------------------------------------------------------- raid_wins.log

LINE = re.compile(r"^\ufeff?(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)  raid (\d+): (FAILED )?(.*)$")


def level_of(name, after):
    """The rune's level: read, or from the rarity word that follows it."""
    base = re.sub(r" I$", "", name)  # ("II" is read as "I" as well)
    if base in RUNES:
        for w in after:
            if w.strip(".,/'*-").upper() in LEVELS:
                return f"{base} {LEVELS[w.strip('.,/*-').upper()]}"
    return name


def names_in(text):
    """Every item named in the OCR text of a panel (each once: a panel has one card per item)."""
    words, out, i = text.split(), [], 0
    while i < len(words):
        for n in (4, 3, 2, 1):
            chunk = words[i:i + n]
            if len(chunk) < n or any(w.isupper() and len(squash(w)) > 3 for w in chunk):
                continue
            name = item_name(" ".join(chunk))
            if name:
                name = level_of(name, words[i + n:i + n + 1])
                if name not in out:
                    out.append(name)
                i += n - 1
                break
        i += 1
    return out


def parse_win(line):
    m = LINE.match(line)
    if not m:
        return None
    t, n, failed, text = m.groups()
    # what's outside the panel (the hotbar, the player list) names potions and totems, never these items
    gold = re.search(r"\+\s*\$\s*([\d,.]{4,})", text)
    tier = re.search(r"TIER\s+(\d+)", text)
    clear = re.search(r"CLEARED IN\s+([\dO]{1,2})[:.]([\dO]{2})", text)
    secs = int(clear[1].replace("O", "0")) * 60 + int(clear[2].replace("O", "0")) if clear else None
    count = re.search(r"(\d+)\s*/?\s*(\d+)\s*REVEALED", text)
    return {"t": t, "kind": "raid", "raid": int(n), "won": not failed, "gold": int(re.sub(r"\D", "", gold[1])) if gold else None,
            "tier": int(tier[1]) if tier else None, "secs": secs, "cards": int(count[2]) if count else None,
            "items": [[x, None] for x in names_in(text)]}


# ----------------------------------------------------------------------------- the pictures

def ahk_exe():
    for p in (os.path.join(os.path.dirname(sys.executable), "runtime", "AutoHotkey64.exe"),  # (Forge.exe brings its own)
              r"C:\Program Files\AutoHotkey\v2\AutoHotkey64.exe",
              os.path.join(os.environ.get("LOCALAPPDATA", ""), r"Programs\AutoHotkey\v2\AutoHotkey64.exe")):
        if os.path.exists(p):
            return p
    raise RuntimeError("AutoHotkey v2 isn't installed")


def ocr(img, scale, smooth=cv2.INTER_LINEAR):
    """[(x, y, w, h, text)] of the words in the picture, in its own pixels."""
    with tempfile.TemporaryDirectory() as d:
        pic, out = os.path.join(d, "p.png"), os.path.join(d, "o.txt")
        cv2.imwrite(pic, cv2.resize(img, None, fx=scale, fy=scale, interpolation=smooth))
        r = subprocess.run([ahk_exe(), "/ErrorStdOut", os.path.join(HERE, "ahk", "loot_ocr.ahk"), out, "1", pic],
                           capture_output=True, text=True, timeout=60, creationflags=0x08000000)
        if r.returncode:
            raise RuntimeError(r.stdout.strip() or r.stderr.strip() or "the OCR script failed")
        with open(out, encoding="utf-8") as f:
            rows = [ln.rstrip("\n").split("\t") for ln in f]
    return [(*(float(v) / scale for v in r[1:5]), r[5]) for r in rows]


def groups(words):
    """Words that stand next to each other on a line, joined: [(x, y, w, h, text)]."""
    out = []
    for x, y, w, h, t in sorted(words, key=lambda r: (r[0])):
        for g in out:
            if abs((g[1] + g[3] / 2) - (y + h / 2)) < 0.5 * max(h, g[3]) and -5 < x - (g[0] + g[2]) < 0.9 * max(h, g[3]):
                top, bottom = min(g[1], y), max(g[1] + g[3], y + h)
                g[:] = [g[0], top, x + w - g[0], bottom - top, g[4] + " " + t]
                break
        else:
            out.append([x, y, w, h, t])
    return out


def glyphs(img):
    """The bright characters in a small picture, left to right, each as a GLYPH-sized mask with its height."""
    v = img.min(axis=2)
    if v.size == 0 or v.max() < 150:
        return []
    mask = (v > max(130, 0.62 * v.max())).astype(np.uint8)
    n, _, st, _ = cv2.connectedComponentsWithStats(mask)
    H = img.shape[0]
    boxes = sorted((x, y, w, h) for x, y, w, h, a in st[1:] if 0.18 * H <= h <= 0.8 * H and w <= 1.3 * h and w >= 2 and a > 6 and x + w < img.shape[1])
    if boxes:  # they share a line: drop specks and card borders at another height
        low = np.median([y + h for _, y, _, h in boxes])
        boxes = [b for b in boxes if abs(b[1] + b[3] - low) <= 0.15 * H]
    return [(b[3], b[2] / b[3], cv2.resize(mask[b[1]:b[1] + b[3], b[0]:b[0] + b[2]] * 255, GLYPH, interpolation=cv2.INTER_AREA)) for b in boxes]


@functools.lru_cache(None)
def digits():
    strip = cv2.imread(os.path.join(HERE, "templates", "loot_digits.png"), 0)  # 0-9, then x
    return [(c, strip[:, i * GLYPH[0]:(i + 1) * GLYPH[0]].astype(np.float32)) for i, c in enumerate("0123456789x")]


def amount(img):
    """"x12" -> 12. No text there = one (the panel leaves "x1" out). Not readable -> None."""
    gs = glyphs(img)
    if not gs:
        return 1
    text = ""
    for _, ratio, g in gs:
        if ratio < 0.45:  # stretched to the box every thin glyph looks alike: only a 1 is this thin
            text += "1"
            continue
        c, d = min(((c, float(np.abs(t - g).mean())) for c, t in digits() if c != "1"), key=lambda r: r[1])
        text += c if d < (100 if c == "x" else 75) else "?"
    m = re.fullmatch(r"x(\d{1,4})", text)
    return int(m[1]) if m else None


def read_raid(img):
    """[[item, amount]] of the raid win panel, from a picture of the whole game."""
    H, W = img.shape[:2]
    x0, y0 = int(0.15 * W), int(0.40 * H)
    crop = img[y0:int(0.86 * H), x0:int(0.85 * W)]
    cards, scale = [], 2 if W >= 2400 else 3
    for smooth in (cv2.INTER_LINEAR, cv2.INTER_CUBIC):  # the OCR skips a row now and then, seldom the same one twice
        words = ocr(crop, scale, smooth)
        for x, y, w, h, t in groups(words):
            name, cx, cy = item_name(t), x + w / 2, y + h / 2
            if name and not any(abs(cx - c[0]) < 0.03 * W and abs(cy - c[1]) < 0.02 * H for c in cards):
                below = [r[4] for r in words if abs(r[0] + r[2] / 2 - cx) < w and 0 < r[1] - y < 3 * h]
                cards.append((cx, cy, level_of(name, below)))
    if not cards:
        return []
    steps = [abs(a[0] - b[0]) for a in cards for b in cards if abs(a[1] - b[1]) < 0.03 * H and abs(a[0] - b[0]) > 0.04 * W]
    pitch = min(steps) if steps else 0.0677 * W  # a card's width, by the distance to its neighbour
    out = []
    for cx, cy, name in sorted(cards, key=lambda c: (round(c[1] / pitch), c[0])):
        a = crop[max(0, int(cy - 0.95 * pitch)):int(cy - 0.76 * pitch), int(cx + 0.10 * pitch):int(cx + 0.45 * pitch)].copy()
        a[a.min(axis=2) < 0.65 * a.max(axis=2)] = 0  # the card's coloured corner is not a 1 ("x6" was read as 61); the amount is cream
        out.append([name, amount(a)])
    return out


def read_popup(img):
    """[[item, amount]] of a pick-up pop-up (the bottom-left corner that forge_topdown.py's popup_crop cuts out)."""
    w = img.shape[1]
    out = []
    for x, y, gw, h, t in groups(ocr(img, 2)):
        name = item_name(t)
        if name:
            # the amount is in the middle of the row, which reaches a little below the name (its rarity is there)
            a = img[max(0, int(y - 0.02 * w)):int(y + h + 0.035 * w), int(0.50 * w):int(0.63 * w)]
            out.append([name, amount(a) if glyphs(a) else None])
    return out


# ----------------------------------------------------------------------------- keeping it

def load():
    try:
        with open(STORE, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        pass
    except ValueError:  # damaged: kept beside it, the raids themselves are read again from raid_wins.log
        os.replace(STORE, STORE + ".damaged")
    return {"at": 0, "raids": [], "eclipse": []}  # (any other error goes up: starting empty would write over everything that was kept)


def when(t):
    return datetime.datetime.strptime(t, "%Y-%m-%d %H:%M:%S")


@contextlib.contextmanager
def only_one():
    """The app and the raids macro's messages (raid_report.py) both read new loot: at the same time, one would undo what the other wrote."""
    os.makedirs(DATA, exist_ok=True)
    with open(os.path.join(DATA, "loot.lock"), "w") as f:
        end = time.time() + 120
        while True:
            try:
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
                break
            except OSError:
                if time.time() > end:
                    raise RuntimeError("the loot is still being read by another program") from None
                time.sleep(0.3)
        try:
            yield
        finally:
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)


def update():
    """Read what's new. Returns the store (written to loot.json when something changed)."""
    with only_one():
        return _update()


def _update():
    s = load()
    s.pop("problem", None)
    changed = False
    log = os.path.join(DATA, "raid_wins.log")
    if os.path.exists(log):
        if os.path.getsize(log) < s["at"]:
            s["at"] = 0  # a new log: what was read from the old one stays
        with open(log, "rb") as f:
            f.seek(s["at"])
            new = f.read()
        new = new[:new.rfind(b"\n") + 1]  # (not a line that's still being written)
        have = {r["t"] for r in s["raids"]}
        for line in new.decode("utf-8", "replace").splitlines():
            r = parse_win(line)
            if r and r["t"] not in have:
                s["raids"].append(r)
        if new:
            s["at"] += len(new)
            changed = True
    for pic in sorted(glob.glob(os.path.join(PICS, "*.*"))):
        m = re.fullmatch(r"(raid|eclipse)_(\d{8}_\d{6})\.(?:png|jpg)", os.path.basename(pic))
        if not m or datetime.datetime.now().timestamp() - os.path.getmtime(pic) < 5:
            continue  # (still being written)
        t = datetime.datetime.strptime(m[2], "%Y%m%d_%H%M%S")
        img = cv2.imread(pic)
        try:
            items = (read_raid if m[1] == "raid" else read_popup)(img) if img is not None else []
        except (RuntimeError, OSError, subprocess.SubprocessError) as ex:
            s["problem"] = f"Can't read the pictures of the loot: {ex}"  # (kept, for when it works again)
            break
        if m[1] == "eclipse" and items:
            s["eclipse"].append({"t": str(t), "kind": "eclipse", "items": items})
        elif items:
            r = next((r for r in reversed(s["raids"]) if 0 <= (when(r["t"]) - t).total_seconds() <= 60), None)
            if r is None:
                if datetime.datetime.now() - t < datetime.timedelta(minutes=2):
                    continue  # its line in raid_wins.log comes a few seconds later
                items = []
            else:  # the picture has the amounts; the text also has what was further down a long list
                r["items"] = items + [i for i in r["items"] if i[0] not in {n for n, _ in items}]
        if items:
            os.remove(pic)
        else:
            os.makedirs(os.path.join(PICS, "unread"), exist_ok=True)
            os.replace(pic, os.path.join(PICS, "unread", os.path.basename(pic)))
        changed = True
    stash = os.path.join(PICS, "stash.png")
    t = str(datetime.datetime.fromtimestamp(int(os.path.getmtime(stash)))) if os.path.exists(stash) else None
    if t and t != s.get("stash", {}).get("t"):
        import inventory  # (it uses this file)
        try:
            items = inventory.read(cv2.imread(stash))
            s["stash"] = {"t": t, "items": items or s.get("stash", {}).get("items", [])}
            changed = True
        except (RuntimeError, OSError, subprocess.SubprocessError) as ex:
            s["problem"] = f"Can't read the picture of the inventory: {ex}"
    if changed:
        os.makedirs(DATA, exist_ok=True)
        with open(STORE + ".new", "w", encoding="utf-8") as f:
            json.dump(s, f, ensure_ascii=False)
        os.replace(STORE + ".new", STORE)
    return s
