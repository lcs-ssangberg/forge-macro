"""
The Abyss: climbs the floors, picks the cards (Greed first), and starts again when a run has no Greed. Only reads the screen and presses keys / the mouse.
  python abyss.py               go (F6 = pause / go on, F8 = stop)
  python abyss.py --floors N    stop after N floors
Before a guild boss (the times in %LOCALAPPDATA%/ForgeMacro/guild_times.txt, as for the raids) it leaves, lets ahk/raids.ahk do the guild trip, and comes back.
Can be started anywhere: it looks at the screen to see where it is (main world, lobby, on a floor, card screen).
Log: %LOCALAPPDATA%/ForgeMacro/abyss.log, pictures of problems beside it in abyss/. All positions are in a 1440x900 picture (measured 2026-12-28 at 2880x1800); place() turns them into those of another screen.
"""
import ctypes
import json
import difflib
import math
import os
import re
import subprocess
import sys
import time
import traceback
from concurrent.futures import ThreadPoolExecutor

import packages  # noqa: F401 - installs a missing package into this Python first
import cv2
import numpy as np

import forge_macro as fm
import inventory
import setup_macro
from forge_macro import Ctl, Paused, key_down, key_up, mouse_down, mouse_up, release_all

DATA = os.path.join(os.environ.get("LOCALAPPDATA", "."), "ForgeMacro")
PICS = os.path.join(DATA, "abyss")
PLACE_ID = "76558904092080"
TURN_DEG_S = 120.0                 # the arrow keys (as TurnDeg in ahk/boss.ahk)
FOCAL = 450.0                      # pixels in view(): how far an x is from the middle -> degrees (a field of view of 90, which everything was measured at)

# ----------------------------------------------------------------------------- the cards (the user's rules, 2026-12-28)
CURSES = ["Glass Cannon", "Bloodlust", "Fragile Fortune", "Tunnel Vision"]  # never; the only curses we want are Greed, and Berserker once there are 2 Greeds
ORDER = ["Butcher", "Butchered", "Deadeye", "Second Wind", "Ironheart", "Bastion", "Phantom Step",
         "Titan", "Executioner", "Vampiric", "Bulwark",
         "Brutal", "Overcharge", "Frenzy", "Vital Core", "Mending", "Glide",
         "Sharpened", "Keen Eye", "Hardy", "Guarded", "Swift"]             # inside one rarity: damage, attack speed, crit, health, defence, the rest
TIERS = {"fusion": 4, "epic": 3, "rare": 2, "common": 1, "cursed": 0}
WANTED = 2                         # Greeds (it stacks twice)


def card(text):
    """(name, rarity) from what the OCR read on a card: 'Vital Core RARE'. A card nobody told us about keeps its own name and rarity."""
    words = text.split()
    rarity = next((t for w in reversed(words) for t in difflib.get_close_matches(w.lower(), TIERS, 1, 0.75)), None)
    name = " ".join(w for w in words if not difflib.get_close_matches(w.lower(), TIERS, 1, 0.75)).strip()
    known = {n.lower(): n for n in ["Greed", "Berserker", "Golden Tide", *CURSES, *ORDER]}
    close = difflib.get_close_matches(name.lower(), known, 1, 0.7)
    return (known[close[0]] if close else name), rarity


def best(cards, greeds, floor=0):
    """Which of the three (name, rarity) to take, or None when there is nothing but curses."""
    def worth(i):
        name, rarity = cards[i]
        if name == "Golden Tide":
            return (9, 0)
        if name == "Greed":
            return (8, 0) if greeds < WANTED else (-1, 0)
        if name == "Berserker":
            return (7, 0) if greeds >= WANTED else (-1, 0)
        if floor and floor % 50 == 0 and rarity != "cursed" and name not in CURSES:
            return (6, len(name) > 3)                # all three are green special cards there, powerful: take one, even when it can't be read (the user)
        if not name or name in CURSES or rarity in ("cursed", None):
            return (-1, 0)
        return (TIERS[rarity], -ORDER.index(name) if name in ORDER else -99)
    i = max(range(len(cards)), key=worth)
    return i if worth(i)[0] >= 0 else None


def skips_left(text):
    """From the button top left: "Skip (2)", "Sure? Skip" after one click (1: click again), nothing when they are used up."""
    n = re.search(r"\((\d)\)", text)
    return int(n[1]) if n else int("skip" in text.lower())


def plan(floor, cards, greeds, rerolls, skips=3, spent=False):
    """What to do on a card screen: ('pick', i), ('reroll', i), ('leave',), ('skip',) or ('wait',).
    rerolls = which cards still have a Reroll button; spent = this run used up rerolls we want back."""
    i = best(cards, greeds, floor)
    if i is not None and cards[i][0] in ("Golden Tide", "Greed"):
        return "pick", i
    if greeds < WANTED and (floor - 1) % 10 >= 4 and any(rerolls):   # from floor 5 (15) on, all of them: 3 a card for the whole run
        left = [k for k in range(3) if rerolls[k]]
        return "reroll", min(left, key=lambda k: (k == i, TIERS.get(cards[k][1], 0)))
    if (floor == 9 and greeds < 1) or (floor == 19 and greeds < WANTED):   # floor 10 (20) saves the cards: not without Greed
        return ("leave",)
    if spent and floor % 10 == 1 and floor > 10:     # just past a checkpoint: Retry starts here again, a new run with all rerolls (the user)
        return ("leave",)
    if i is not None:
        return "pick", i
    return ("skip",) if skips else ("wait",)         # nothing but curses and no skip left: the game decides when the time is up


def greed_count(held, bonuses):
    """The Greeds we have. YOUR CARDS folds the last ones into "+2" when it gets long (floor 27, 2026-12-28), the pickaxe's bonus stays: x2 for one, x4 for two."""
    listed = len(re.findall(r"(?i)greed", held)) + len(re.findall(r"(?i)greed\W*x\W*2", held))
    times = re.search(r"(?i)\bx\s*(\d)", bonuses)
    return max(listed, {2: 1, 4: 2}.get(int(times[1]), 0) if times else 0)


def totem_slot():
    """The hotbar slot of the Vitality Totem, "1" to "0", or "" = use none: set in the app (Settings, Abyss). Off by default: somebody else has another thing in that slot."""
    try:
        with open(os.path.join(DATA, "launcher.json"), encoding="utf-8") as f:
            return str(json.load(f).get("abyss_totem") or "")
    except (OSError, ValueError):
        return ""


def guild_clock(text, now):
    """The minute of the day on the clock the times were written in: "utc 540" = 540 minutes ahead of UTC; without it this PC's clock."""
    m = re.search(r"(?i)\butc (-?\d+)", text)
    return int(now // 60 + int(m[1])) % 1440 if m else time.localtime(now).tm_hour * 60 + time.localtime(now).tm_min


def guild_in(text, now):
    """Minutes until the next guild boss, from "2:00, 14:00" and the minute of the day; 9999 without times."""
    return min(((int(h) * 60 + int(m) - now) % 1440 for h, m in re.findall(r"(\d{1,2}):(\d\d)", text)), default=9999)


def guild_due(minutes, floor):
    """Leave now? The trip takes 1.5 min and we want to be there 5 min early (the user); from 13 min on right after a boss floor, which saves the cards."""
    return minutes <= 8 or (minutes <= 13 and floor % 10 == 0 and floor > 0)


def floor_number(text):
    m = re.search(r"(?i)floor\W*(\S+)", re.sub(r"(?i)\W*[b8][o0][s5]+\W*$", "", text))       # "FLOOR 10 · BOSS"
    n = m[1].translate(str.maketrans("gqOoIlSsB|", "9900115581")) if m else ""    # "FLOOR g CLEARED" cost the first run (2026-12-28)
    n = re.match(r"\d+", n)
    return int(n[0]) if n else 0


# ----------------------------------------------------------------------------- looking
def log(msg):
    line = time.strftime("%Y-%m-%d %H:%M:%S ") + msg
    print(line, flush=True)
    with open(os.path.join(DATA, "abyss.log"), "a", encoding="utf-8") as f:
        f.write(line + "\n")


def save(im, name):
    os.makedirs(PICS, exist_ok=True)
    cv2.imwrite(os.path.join(PICS, time.strftime("%m%d_%H%M%S_") + name + ".jpg"), cv2.resize(im, (1440, im.shape[0] * 1440 // im.shape[1]), interpolation=cv2.INTER_AREA))


# How the game lays things out on another screen (measured 2026-12-28 on 1920x1080, 1920x1200, 2560x1600 and windows of 1600x900 and 1366x768):
MID = "mid"        # windows: as big as the screen is wide, in the middle of its height
TOP = "top"        # the floor's name and count, and the Abyss Lobby window: as big as the screen is high
WIDE = "wide"      # the compass and the boss bars: a share of the width and of the height
RIGHT, RIGHT_LOW = "right", "right low"              # in the corners: always the same size, whatever the screen
QUESTS = "quests"  # the same width, but down by a share of the height
DPI = 144          # Windows' scaling, which those same sizes follow (grab() sets it)
LENS = FOCAL       # the same for the player's own Field of View, 70 to 90 in the game's settings (measure() sets it)


def place(w, h, at):
    """(x scale, y scale, x0, y0): where the 1440x900 picture lies on a game of w x h."""
    k, v, c = w / 1440, h / 900, DPI / 72
    return {MID: (k, k, 0, h / 2 - 450 * k), TOP: (v, v, w / 2 - 720 * v, 0), WIDE: (k, v, 0, 0), RIGHT: (c, c, w - 1440 * c, 0),
            RIGHT_LOW: (c, c, w - 1440 * c, h - 900 * c), QUESTS: (c, v, 0, 0)}[at]


def crop(im, x0, y0, x1, y1, at=MID):
    """That part of the screen, always 2 pixels for one of the 1440x900 picture: so the OCR and the counts of pixels are the same everywhere."""
    h, w = im.shape[:2]
    kx, ky, ox, oy = place(w, h, at)
    a, b, c, d = (max(0, round(v)) for v in (x0 * kx + ox, y0 * ky + oy, x1 * kx + ox, y1 * ky + oy))
    part = im[b:max(d, b + 1), a:max(c, a + 1)]
    size = round(2 * (x1 - x0)), round(2 * (y1 - y0))
    if not part.size:                                # off the screen
        return np.zeros((size[1], size[0], 3), np.uint8)
    return part if part.shape[1::-1] == size else cv2.resize(part, size, interpolation=cv2.INTER_CUBIC if part.shape[1] < size[0] else cv2.INTER_AREA)


def view(im):
    """The scene as on a 1440x900 screen with a field of view of 90, where the sizes were measured: that angle is from top to bottom, a wider screen only shows more at the sides."""
    h, w = im.shape[:2]
    tall = round(h * LENS / FOCAL)
    wide = round(tall * 1.6)
    if (wide, tall) != (w, h):
        x, y = (wide - w) // 2, (tall - h) // 2
        im = im[max(0, -y):max(0, -y) + tall, max(0, -x):max(0, -x) + wide]
        if x > 0 or y > 0:
            im = cv2.copyMakeBorder(im, max(0, y), max(0, y), max(0, x), max(0, x), cv2.BORDER_CONSTANT)
    return cv2.resize(im, (1440, 900), interpolation=cv2.INTER_AREA)


def hide(k, im, *boxes):
    """Blacks out parts of the HUD, (x0, y0, x1, y1, at), in a mask of view(im)."""
    h, w = im.shape[:2]
    z = 900 / h * FOCAL / LENS
    for x0, y0, x1, y1, at in boxes:
        kx, ky, ox, oy = place(w, h, at)
        a, c = (min(1440, max(0, round((x * kx + ox - w / 2) * z + 720))) for x in (x0, x1))
        b, d = (min(900, max(0, round((y * ky + oy - h / 2) * z + 450))) for y in (y0, y1))
        k[b:d, a:c] = 0


CORNER = (1195, 0, 1440, 145, RIGHT)
QUEST_TAB = (0, 260, 305, 310, QUESTS)


def read(im, *box, scale=2, at=MID):
    return inventory.ocr([crop(im, *box, at)], "plain", scale, 1).get(0, "")


def share(im, box, test, at=MID):
    c = crop(im, *box, at).astype(int)
    return float(test(c[:, :, 0], c[:, :, 1], c[:, :, 2]).mean())


def cards_up(im):
    """The gold title CHOOSE A CARD, read as well: our own golden attack effects in that spot "ended" floors 7, 9, 14, 15 and 16 mid-fight (2026-12-28)."""
    if share(im, (620, 178, 820, 202), lambda b, g, r: (r > 190) & (r > b + 40)) <= .15:
        return False
    title = read(im, 600, 172, 840, 208).lower()
    return "card" in title or "choose" in title


def lobby_panel(im):   # the green ENTER ABYSS button and the red corner of the Abyss Lobby window
    return share(im, (935, 650, 1125, 678), lambda b, g, r: (g > r + 10) & (g > b + 8), TOP) > .6 and share(im, (1075, 215, 1150, 250), lambda b, g, r: r > g + 30, TOP) > .4


def outlines(im):
    """Stuck enemies, outlined in red also through walls: [(x, width, height, pixels, lower edge)], biggest first."""
    c = view(im).astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((r > 200) & (g > 60) & (g < 150) & (b > 50) & (b < 140) & (abs(g - b) < 45) & (r - g > 90)).astype(np.uint8)
    hide(k, im, (0, 0, 720, 45, WIDE), (560, 0, 880, 80, WIDE), CORNER, QUEST_TAB, (-9999, 770, 1440, 900, RIGHT_LOW))   # the HUD only: a far enemy stands right under the floor's name (2026-12-28)
    # behind that name: the last enemy up on the pit's walkway stood there for 100 s on floors 15, 45 and 75. The name's red has less green (89 at most, an outline about 126)
    name = ((r > 195) & (g > 104) & (g < 150) & (b > 104) & (b < 165) & (abs(g - b) < 30) & (r - g > 70)).astype(np.uint8)
    rest = name.copy()
    hide(rest, im, (540, 0, 900, 90, WIDE))
    ys, xs = np.nonzero(name & ~rest & 1)
    st = cv2.connectedComponentsWithStats(cv2.dilate(k, np.ones((9, 9), np.uint8)))[2]
    found = [(int(x + w / 2), int(w), int(h), int(k[y:y + h, x:x + w].sum()), int(y + h)) for x, y, w, h, _ in st[1:] if w < 2.5 * h]    # (wide and flat: a health bar)
    found = [f for f in found if f[3] >= 15]
    if not found and len(xs) >= 8 and np.ptp(ys) >= 6:                       # (the letters cut it into pieces: taken together)
        found = [(int(np.median(xs)), int(np.ptp(xs)), int(np.ptp(ys)), len(xs), int(ys.max()))]
    return sorted(found, key=lambda f: -f[3])


def spikes(im):
    """The Galaxite Behemoth by the pink crystals on its head and shoulders: (x, height, pixels) of the biggest, or None. It has no outline and walks about."""
    c = view(im).astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((r > 135) & (b > 150) & (g > 70) & (r - g > 28) & (b - g > 45) & (b - r < 75) & (r - b < 25)).astype(np.uint8)
    k[330:] = 0
    hide(k, im, (0, 0, 900, 45, WIDE), CORNER, (430, 0, 1010, 160, WIDE), QUEST_TAB)
    best = None
    for x, y, w, h, _ in cv2.connectedComponentsWithStats(cv2.dilate(k, np.ones((61, 61), np.uint8)))[2][1:]:
        ys, xs = np.nonzero(k[y:y + h, x:x + w])
        if len(xs) > max(400, best[2] if best else 0):
            best = int(x + np.median(xs)), int(np.ptp(ys)), len(xs)
    return best


def golem(im, least=400, bottom=235):
    """The Spirit Golem, and with a lower least the light blue enemies far away: the colour of our own wings, so only above them.
    (x, height, pixels) of the biggest, or None."""
    c = view(im).astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((b > 150) & (g > 95) & (g < 195) & (r > 30) & (g - r > 40) & (b - g > 35) & (b - g < 105)).astype(np.uint8)
    k[:60] = k[bottom:] = 0
    hide(k, im, (430, 0, 1010, 110, WIDE), CORNER)
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((3, 3), np.uint8))
    best = None
    for x, y, w, h, _ in cv2.connectedComponentsWithStats(cv2.dilate(k, np.ones((25, 25), np.uint8)))[2][1:]:
        ys, xs = np.nonzero(k[y:y + h, x:x + w])
        if len(xs) > max(least, best[2] if best else 0):
            best = int(x + np.median(xs)), int(np.ptp(ys)), len(xs)
    return best


def planks(im):
    """The ramp of the pit map right in front, seen from its lower end: x of its top, or None. Planks lie flat (wide brown rows), posts stand."""
    c = view(im).astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((r > 38) & (r < 150) & (r > 1.25 * b) & (r > 1.3 * g)).astype(np.uint8)
    k[:45] = k[250:, :310] = k[270:] = 0
    hide(k, im, (430, 0, 1010, 100, WIDE), CORNER)
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((5, 31), np.uint8))
    parts = cv2.connectedComponentsWithStats(cv2.dilate(k, np.ones((17, 5), np.uint8)))[2][1:]
    for x, y, w, h, _ in parts:
        ys, xs = np.nonzero(k[y:y + h, x:x + w])
        if len(xs) > 18000:                          # 22,000 to 33,000; from beside it at most 2,000
            return int(x + np.median(xs[ys < ys.min() + 25]))
    return None


def ramp_line(im):
    """The same ramp, also in the dark and from further off (floors 15, 45 and 75): (x of its middle, lean), or None. Lean above 0: its lower end is further
    right than its top, so we stand left of it. Takes posts for it too: only for an enemy seen up there."""
    c = view(im).astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((r > 38) & (r < 150) & (r > 1.25 * b) & (r > 1.3 * g) | (r > 19) & (r < 70) & (r > 1.2 * g) & (r >= 0.95 * b) & (r - g > 4)).astype(np.uint8)
    k[:45] = k[250:, :310] = k[270:] = 0
    hide(k, im, (430, 0, 1010, 100, WIDE), CORNER)
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((5, 31), np.uint8))
    n, parts = cv2.connectedComponents(cv2.dilate(k, np.ones((17, 5), np.uint8)))
    size = np.bincount(parts[k > 0], minlength=n)
    if size.max() < 7000:                            # 7,400 from the far side of the pit
        return None
    ys, xs = np.nonzero((parts == size.argmax()) & (k > 0))
    rows = [(y, xs[ys == y].mean()) for y in np.unique(ys) if (ys == y).sum() > 40]
    if len(rows) < 20:
        return None
    lean, _ = np.polyfit(*zip(*rows), 1)
    return int(np.mean([x for _, x in rows])), float(lean)


def boss_name(im):
    return read(im, 560, 64, 880, 80, at=WIDE, scale=3).upper()


def boss_eye(im):
    """What finds the boss of this floor, by the name over its bar: spikes, golem, or None (Hellbringer, or not read). Which boss is on which floor changes with
    every reset, each 12 hours (the user, 2026-12-30); it went by the floor's number before and lost a Behemoth on floor 40."""
    name = boss_name(im)
    return spikes if "BEHEM" in name else golem if "GOLEM" in name else None


def boss_bars(im):
    """How full the red bars under the floor's name are: "100% 59%", or None. By colour: the text over the dark part was not read, so a
    fight that went well looked like no progress for 100 s (floor 85, 2026-12-28)."""
    found = []
    for mid in (90.5, 140.5, 190.5):
        c = crop(im, 446, mid - 12, 993, mid + 13, WIDE).astype(int)
        b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
        red = (r > 105) & (r > 1.9 * g) & (r > 1.9 * b) & (b < 110)
        h, n = red.shape
        full = red[int(h * 0.24):int(h * 0.76)].mean(axis=0) > 0.45
        edge = slice(2, max(3, n // 70))             # it starts at the left, with nothing red above and below it
        if full[edge].mean() < 0.8 or np.r_[red[:int(h * 0.1)], red[int(h * 0.93):]][:, edge].mean() > 0.3:
            break
        found.append(round(100 * (np.nonzero(full)[0].max() + 1) / n))
    return " ".join(f"{v}%" for v in found) or None


def health_bar(im):
    """(left, top, width, height) in pixels of the red part of our own health bar, or None. Looked for, by the blue bar right under it: a hotbar with
    fewer things in it has a shorter one, at another height (a tester's, 2026-12-20)."""
    h = im.shape[0]
    top = int(h * 0.78)
    c = im[top:].astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((r > 90) & (r > 1.8 * g) & (r > 1.8 * b) & (abs(g - b) < 30)).astype(np.uint8)
    k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((1, h // 30), np.uint8))           # the numbers on it
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((max(3, h // 200), 3), np.uint8))
    blue = (b > 110) & (b > 1.5 * r) & (b > 1.15 * g)
    best = None
    for x, y, w, t, _ in cv2.connectedComponentsWithStats(k)[2][1:]:
        under = blue[y + t:y + 2 * t, x + t // 2:x + max(w // 8, t)]
        if h / 130 < t < h / 28 and under.size and under.mean(axis=1).max() > 0.7 and (best is None or w > best[2]):
            best = int(x), int(top + y), int(w), int(t)
    return best


def health(im, seen):
    """How full it is, 0 to 1. seen: a dictionary that keeps the widest bar of this screen, the full one."""
    bar = health_bar(im)
    if bar is None:
        return 0.0
    if seen.get("on") != im.shape:
        seen.update(on=im.shape, full=0)
    seen["full"] = max(seen["full"], bar[2])
    return bar[2] / seen["full"]


def burning(im):
    """An enemy glowing orange right beside us (the high floors): the glow covers its health bar, so near() saw nobody with three giants on top of us
    and no skill was pressed (floors 77-84, 2027-01-01). Beside us 240 px high and more, across the room about 140."""
    c = cv2.resize(view(im), (720, 450), interpolation=cv2.INTER_NEAREST).astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((r > 225) & (g > 70) & (g < 215) & (b < 45)).astype(np.uint8)
    k[310:] = 0
    k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    return any(h >= 120 and n > 6000 for _, _, w, h, n in cv2.connectedComponentsWithStats(k)[2][1:])


def near(im):
    """An enemy close enough to hit: its health bar is over 110 px wide (1440 picture; about 60-100 across the room), or it glows."""
    if burning(im):
        return True
    c = view(im).astype(int)
    b, g, r = c[:, :, 0], c[:, :, 1], c[:, :, 2]
    k = ((r > 150) & (r < 225) & (abs(g - b) < 22) & (g > 85) & (g < 150) & (r - g > 45)).astype(np.uint8)
    hide(k, im, (0, 0, 720, 45, WIDE), CORNER, (-9999, 770, 1440, 900, RIGHT_LOW), (430, 0, 1010, 160, WIDE))  # (the last: the (mini) bosses' own bars, floor 55, 2026-12-28)
    k = cv2.morphologyEx(k, cv2.MORPH_OPEN, np.ones((1, 25), np.uint8))
    k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((1, 41), np.uint8))
    return any(w >= 110 and h <= 9 for _, _, w, h, _ in cv2.connectedComponentsWithStats(k)[2][1:])


def button_there(im, i):   # the purple edge of card i's Reroll button, its lower half: an epic card glows purple into the upper one
    x, y = ((503, 631), (719, 622), (936, 631))[i]
    return share(im, (x - 66, y + 4, x + 66, y + 22), lambda b, g, r: (b > 100) & (b > g + 60)) > .03


# ----------------------------------------------------------------------------- doing
GIVE_UP = 3        # deaths on the same floor above 80: enough, on to the raids (the user, 2026-12-31)


class Lost(Exception):
    pass


def idle_s():
    """Seconds since the last mouse or key input. The macro's own counts too, but it sends none while Roblox isn't in front."""
    class Info(ctypes.Structure):
        _fields_ = [("size", ctypes.c_uint), ("time", ctypes.c_uint)]
    i = Info(ctypes.sizeof(Info))
    ctypes.windll.user32.GetLastInputInfo(ctypes.byref(i))
    return ((ctypes.windll.kernel32.GetTickCount() - i.time) & 0xFFFFFFFF) / 1000


class Macro:
    def __init__(self):
        self.scr = fm.Screen()
        self.guesses = []                            # what measure() has yet to try
        self.measured = self.exact = False           # the number below and the Field of View / only the number, roughly, by the compass
        self.look_px = 0                             # mouse pixels a degree in first person: another sensitivity, another number, so zoom() measures it
        self.full = {}                               # how wide our health bar is when full
        self.floor = 0
        self.seen = 0               # the floor number twice() was given last
        self.rolls = [0, 0, 0]                       # rerolls used on each card in this run (purple scenery can look like the button)
        self.floors = 0
        self.ramped = False                          # came down the ramp of the pit map
        self.ready = False                           # zoomed in and armed during the countdown
        self.cast_at = 0                             # when the skills are back
        self.guild_at = self.greeds = 0
        self.deaths = {}            # floor: how often we died there
        self.fresh = False                           # this run started at the last checkpoint: nothing to win by leaving once more

    def grab(self):
        while not fm.roblox_in_front():
            release_all()
            log("Roblox isn't in front: waiting")
            while not fm.roblox_in_front():
                fm.wait(0.5)
            self.blank = time.time()                 # (a screensaver for 90 s counted as lost, 2026-12-28)
        global DPI
        DPI = ctypes.windll.user32.GetDpiForWindow(ctypes.windll.user32.GetForegroundWindow()) or DPI
        return self.scr.grab_color()

    def tap(self, k, s=0.08):
        key_down(k)
        try:
            fm.wait(s)
        finally:
            key_up(k)

    def turn(self, deg):       # right = plus
        if abs(deg) > 2:
            self.tap("right" if deg > 0 else "left", max(0.02, abs(deg) / TURN_DEG_S))

    def swing(self):
        mouse_down()
        try:
            fm.wait(0.12)
        finally:
            mouse_up()
        fm.wait(0.06)

    def spot(self, x, y, at=MID):  # a place in a window -> the mouse's
        kx, ky, ox, oy = place(self.scr.w, self.scr.h, at)
        return self.scr.to_abs(int(x * kx + ox), int(y * ky + oy))

    def click(self, x, y, at=MID):
        ax, ay = self.spot(x, y, at)
        p = fm.pydirectinput
        p.moveTo(ax - 20, ay - 10)
        for _ in range(4):
            p.moveRel(5, 2, relative=True)
            fm.wait(0.04)
        p.moveTo(ax, ay)
        fm.wait(0.2)
        mouse_down()
        fm.wait(0.08)
        mouse_up()

    def park(self):            # the mouse beside the cards: a swing in the middle of the screen picked the middle card as it came up (2026-12-28)
        fm.pydirectinput.moveTo(*self.spot(1150, 500))

    def equip(self):           # it is put away on every new floor; 1 first: 2 alone toggles
        self.tap("1")
        fm.wait(0.35)
        self.tap("2")
        fm.wait(0.4)

    def totem(self):           # one Vitality Totem for the golem of floor 90 (the user said yes, 2026-12-28)
        left = lambda: read(self.grab(), 505, 872, 558, 892)     # shortcut: right on a 16:10 screen with 13 things in the hotbar only, it is just for the log
        was = left()
        self.tap(totem_slot())
        fm.wait(0.5)
        self.click(720, 450)
        fm.wait(0.8)
        save(self.grab(), "totem_f90")
        log(f"  Vitality Totem: {was} -> {left()}")

    def zoom(self, way, measure=False):       # "i" = all the way in (first person; the key alone stops short of it), "o" = back out
        if way == "o":
            self.tap("o", 0.55)                      # far enough to see the enemies and their red outlines (the user)
            fm.wait(0.4)                             # (in first person the mouse steers the camera: moving it too soon tilted the view to the ceiling)
            return self.park()
        self.scroll_in()
        if measure and not self.measured:            # only when it did not start in the lobby, or could not measure there
            self.measure()
        self.level()

    def level(self):
        self.mouse(0, 4000)                          # all the way down (it stops there), then up to 22 degrees under the horizon
        fm.wait(0.15)                                # (at once, the last of the way down ate 5 degrees of it: floor walked over for bars, 2026-12-28)
        self.look(0, -77.5)                          # (up and down it turns 3/4 as far as sideways)
        fm.wait(0.1)

    def scroll_in(self):
        fm.pydirectinput.moveTo(*(int(v) for v in self.scr.to_abs(self.scr.w // 2, self.scr.h * 7 // 15)))
        for _ in range(25):
            ctypes.windll.user32.mouse_event(0x800, 0, 0, 120, 0)
            fm.wait(0.01)
        fm.wait(0.25)

    def measure(self, limit=3):
        """How many mouse pixels turn the camera a degree (the player's sensitivity), and how wide it sees (their Field of View): turn it and see how the picture went."""
        global LENS

        def small():
            im = self.grab()
            return cv2.resize(im, (im.shape[1] * 900 // im.shape[0], 900), interpolation=cv2.INTER_AREA)

        turned = 0

        def turn(px):
            nonlocal turned
            before = small()
            self.mouse(round(px), 0)
            turned += round(px)
            fm.wait(0.12)
            return before, small()

        def median(v):
            return sorted(v)[len(v) // 2]
        good = 0.5
        usual = 8 * self.scr.w / 2880                # this PC's (sensitivity 0.52); it goes with the width of the screen
        first = self.look_px or usual                # or what the compass said
        if not self.guesses:
            self.guesses = [first] * 6 if self.exact else [usual * v for v in (1, 1, 0.7, 1.4, 0.5, 2, 0.35, 2.8, 0.25, 4, 5.6)]      # level() works only with about the right number
        failed = None
        t = time.time()
        while self.guesses and time.time() - t < limit:              # (the next floor goes on with the other guesses: 25 s of guessing on floor 103 killed us, 2026-12-28)
            self.look_px = guess = self.guesses.pop(0)
            self.level()
            pair = turn(guess * 28)
            score, deg, lens = fit(*pair, np.arange(19, 40, 1.5), LENSES[::4])
            if score < good:
                failed = failed or pair
                continue
            for near in (2, 0.8):                    # and closer, now that it looks where it should
                self.look_px *= 28 / deg
                self.level()
                pairs = [turn(self.look_px * 28) for _ in range(3)]
                with ThreadPoolExecutor(3) as pool:
                    got = list(pool.map(lambda p: fit(*p, np.linspace(28 - near * 2, 28 + near * 2, 9), LENSES[::2] if near == 2 else LENSES), pairs))
                got = [v for v in got if v[0] > good]
                if len(got) < 2:
                    failed = failed or pairs[0]
                    break
                deg, lens = median([v[1] for v in got]), median([v[2] for v in got])
            else:
                self.look_px *= 28 / deg
                self.mouse(-turned, 0)               # (it faces where it did)
                LENS, self.measured = lens, True
                log(f"the camera turns a degree every {self.look_px:.2f} mouse pixels, field of view {2 * math.degrees(math.atan(450 / LENS)):.0f}")
                return
        self.look_px = first
        self.mouse(-turned, 0)
        if failed:
            save(np.hstack(failed), "camera")
        log(f"could not measure the camera, taking {first:.2f} mouse pixels a degree")     # (the next floor tries again)

    def look(self, right, down=0):   # degrees, with the mouse: at once, but only in first person
        if abs(right) > 20 and not (self.exact or self.measured):
            self.turn(right)                         # the arrow keys turn as far on every PC
            right = 0
        self.mouse(round(right * (self.look_px or 8)), round(down * (self.look_px or 8)))

    def mouse(self, x, y):
        n = max(1, math.ceil(max(abs(x), abs(y)) / 40))
        for i in range(n):
            dx, dy = (v * (i + 1) // n - v * i // n for v in (x, y))
            ctypes.windll.user32.mouse_event(1, ctypes.c_uint(dx & 0xFFFFFFFF).value, ctypes.c_uint(dy & 0xFFFFFFFF).value, 0, 0)
            fm.wait(0.004)

    # ---- the way in
    def hud(self, im):         # a loaded game: the Leaderboard tab, top right
        return "leader" in read(im, 1200, 45, 1320, 82, at=RIGHT).lower()       # (with Minimap beside it the read came back empty for minutes, 2026-12-28)

    def heading(self, im):
        """Degrees on the compass (N 0, E 90, S 180), or None. The letters run the other way round on this compass: turning right goes E, NE, N."""
        dirs = {"N": 0, "NE": 45, "E": 90, "SE": 135, "S": 180, "SW": 225, "W": 270, "NW": 315}
        c = crop(im, 575, 38, 870, 68, WIDE).astype(int)
        grey = c[:, :, 1].copy()                                           # green: a purple aura is as bright as the letters in blue (2026-12-30)
        grey[c[:, :, 2] - c[:, :, 0] > 40] = int(np.median(grey))          # the gold marks (quests, the forge) lie on the letters
        grey = np.clip((grey - np.median(grey)) * 1.5, 0, 255).astype(np.uint8)
        for x, y, w, h, t in inventory.loot.ocr(cv2.cvtColor(255 - cv2.copyMakeBorder(grey, 40, 40, 0, 0, cv2.BORDER_CONSTANT), cv2.COLOR_GRAY2BGR), 2.5):
            t = re.sub("[^A-Z]", "", t.upper())
            if t in dirs:
                return (dirs[t] + (575 + (x + w / 2) / 2 - 720) / 2.25) % 360
        return None

    def south_x(self, im):     # the middle of the big letter nearest to the arrow
        c = cv2.resize(crop(im, 640, 38, 800, 63, WIDE), (640, 100), interpolation=cv2.INTER_AREA).astype(int)
        grey = c[:, :, 1] - np.median(c[:, :, 1])
        grey[c[:, :, 2] - c[:, :, 0] > 40] = 0
        st = cv2.connectedComponentsWithStats((grey > 45).astype(np.uint8))[2][1:]
        st = [q for q in st if q[3] > 40 and 20 < q[2] < 90]
        return 640 + min((q[0] + q[2] / 2 for q in st), key=lambda x: abs(x - 320)) / 4 if st else None

    def go_in(self):
        """From the main world or the lobby: Events, The Abyss, TELEPORT, south, over the bridge into the cage lift, E, ENTER ABYSS."""
        log("going to the Abyss")
        self.zoom("o")                               # (after a try that failed it is in first person, where the click on TELEPORT did nothing: 2026-12-30)
        fresh = False
        for _ in range(6):
            if "event" not in read(self.grab(), 285, 225, 480, 270).lower():
                self.tap("f3")
                fm.wait(1.5)
            words = inventory.loot.ocr(crop(self.grab(), 275, 300, 480, 680), 2)
            hit = next((w for w in words if "abyss" in w[4].lower()), None)
            if not hit:
                continue
            self.click(275 + (hit[0] + hit[2] / 2) / 2, 300 + hit[1] / 2)
            button, t = "", time.time()              # TELEPORT to the Abyss lobby, or IN LOBBY (at a high ping it comes up late: an empty one is no answer, 2026-12-28)
            while not re.search("teleport|in lob", button) and time.time() - t < 5:
                fm.wait(0.4)
                button = read(self.grab(), 690, 605, 945, 660).lower()
            if "teleport" in button:                 # and look again afterwards whether we got there
                self.click(815, 633)
                fresh = True
                fm.wait(9)
            elif "in lob" in button:
                self.tap("f3")
                fm.wait(1)
                if fresh:
                    return self.walk_to_gate()
                self.reset()                         # it stands where the last try got stuck. This ends in the main world, not at the lobby's start point (2026-12-28): TELEPORT again
                fresh = True
                fm.wait(9)
        raise Lost("did not get to the Abyss lobby")

    def hide_bar(self):
        """Roblox's title bar lies over the compass once the free mouse was pushed against the top edge (looking up before the view is in first person), until the mouse goes over it and away."""
        r = self.grab()[8:20, self.scr.w // 5:self.scr.w * 2 // 5].reshape(-1, 3)
        if r.std(axis=0).max() > 1.5:
            return
        self.tap("o", 0.55)
        for y in (2, 30, self.scr.h // 2):
            fm.pydirectinput.moveTo(*(int(v) for v in self.scr.to_abs(self.scr.w // 2, y)))
            for _ in range(10):
                self.mouse(1, 0)
                fm.wait(0.04)
        fm.wait(0.8)

    def walk_to_gate(self):
        self.hide_bar()
        self.scroll_in()                             # the mouse turns in eighths of a degree there; an arrow key 1.6 degrees or more, which went past south for ever
        self.level()

        def roughly():                               # to the south, by the letters
            for _ in range(14):                      # (it arrives facing between E and N, where the letters can't be read)
                h = self.heading(self.grab())
                if h is not None:
                    break
                self.turn(30)
                fm.wait(0.25)
            else:
                raise Lost("no compass in the lobby")
            for _ in range(8):
                off = (h % 360) - 180                # turning right makes the number smaller
                if abs(off) < 8:
                    break
                self.turn(off)                       # by the arrow keys: the same on every PC (the user)
                fm.wait(0.25)
                h = self.heading(self.grab()) or h
        roughly()
        if not self.exact:                           # how far does the mouse turn? By the S on the compass: it is too dark here to go by the scene
            x, px = self.south_x(self.grab()), 40
            for _ in range(2):                       # (roughly, then over 15 degrees)
                self.mouse(-round(px), 0)
                fm.wait(0.2)
                deg = ((self.south_x(self.grab()) or 0) - (x or 0)) / 2.12        # (near the middle; the letters further out are at 2.25 a degree)
                self.mouse(round(px), 0)
                fm.wait(0.2)
                if not 1.2 < deg < 21:
                    break
                self.look_px, px = px / deg, 15 * px / deg
            else:
                self.exact = True
                log(f"by the compass the camera turns a degree every {self.look_px:.2f} mouse pixels")      # (up to 7% off: measure() goes on from here)
        if not self.measured:
            self.measure(60)                         # here nothing attacks
            fm.wait(0.25)
            roughly()                                # (it did not turn all the way back once: south_x() took the S of SE, and it missed the lift)
        for _ in range(12):                          # then exactly, by the S itself: 1.4 degrees off already ends on a post of the bridge
            x = self.south_x(self.grab())
            if x is None:
                self.hide_bar()
                self.scroll_in()
                x = self.south_x(self.grab())
            if x is None:
                raise Lost("lost the S on the compass")
            if abs(x - 720) <= 0.4:
                break
            self.look((x - 720) / 2.25)
            fm.wait(0.25)
        self.zoom("o")
        log(f"in the lobby, the S is {x - 720:+.1f} px from the middle")
        fast = 1.5 if "comet" in read(self.grab(), 590, 90, 850, 130, at=TOP).lower() else 1       # the Comet Star event: +50% move speed, past the lift after 17 s (2026-12-28)
        self.tap("a", 0.35 / fast)                   # (straight ahead ends on the right-hand post of the bridge)
        t = time.time()
        key_down("w")
        try:
            while time.time() - t < 50:
                fm.wait(0.25)
                if time.time() - t > 20 / fast:      # not before: the Abyss Trader has an E too
                    fm.press("e")
                    if lobby_panel(self.grab()):
                        log(f"at the lift after {time.time() - t:.0f} s")
                        break
            else:
                raise Lost("never got the Abyss Lobby window")
        finally:
            key_up("w")
        self.enter()

    def enter(self):
        log("ENTER ABYSS")
        self.rolls, self.greeds, self.fresh = [0, 0, 0], 0, True
        self.click(1031, 664, TOP)
        t = time.time()
        while time.time() - t < 60:
            fm.wait(1)
            f = self.floor_now(self.grab())
            if f:
                return
        raise Lost("no floor after ENTER ABYSS")

    def close_events(self, im):
        """The Events window comes up by itself after joining while there is a daily reward, and hides the HUD: claim it (the user: always), then close it."""
        if "event" not in read(im, 285, 225, 480, 270).lower():
            return False
        for x, y, w, h, t in inventory.loot.ocr(crop(im, 490, 550, 1142, 590), 2):
            if t.lower() == "claim":
                self.click(490 + (x + w / 2) / 2, 550 + (y + h / 2) / 2)
                fm.wait(1.5)
        self.tap("f3")
        fm.wait(1)
        return True

    def reset(self):
        """Roblox's own Reset Character."""
        release_all()
        for k in ("esc", "r", "enter"):
            fm.press(k)
            fm.wait(0.7)

    def die(self):
        """Out of a floor without leaving the game. True: the screen with Retry is up."""
        self.reset()
        t = time.time()
        while time.time() - t < 25:
            fm.wait(0.5)
            if self.over(self.grab()):
                fm.wait(1)
                return True
        return False

    def home(self):
        """Out of the Abyss to the main world."""
        if self.over(self.grab()) or self.die():
            log("Go To Island")
            self.click(976, 750)
            t = time.time()
            while time.time() - t < 60:
                fm.wait(1)
                im = self.grab()
                if self.hud(im) or self.close_events(im):
                    return fm.wait(2)
        self.rejoin()

    def recover(self, lost):
        """Lost: get going again, by joining the game anew only when nothing else helps (the user: keep leaving to a minimum)."""
        w = self.where(self.grab())
        if w in ("cards", "over", "panel") or w == "world" and lost < 4:
            return
        if w == "floor" and lost < 4:
            log("dying on purpose, for Retry")
            if self.die():
                return
        self.rejoin()

    def rejoin(self):
        """Leave the game (Esc, L, Enter) and join it again by Roblox's link, as RejoinTry in ahk/raids.ahk."""
        for n in range(30):
            if n > 2:                                # no internet, or Roblox is down: that must not end the night
                log("the game does not come back: trying again in 5 minutes")
                fm.wait(300)
            while not fm.roblox_in_front() and idle_s() < 120:       # somebody uses the PC: joining would pull Roblox over their window
                fm.wait(1)
            log("leaving the game and joining again")
            release_all()
            if fm.roblox_in_front():
                for k in ("esc", "l", "enter"):
                    fm.press(k)
                    fm.wait(0.7)
                fm.wait(4)
            if n:                                    # an outdated Roblox (error 280, 2026-12-30) only updates when it is started anew
                subprocess.run(["taskkill", "/f", "/im", "RobloxPlayerBeta.exe"], capture_output=True, creationflags=subprocess.CREATE_NO_WINDOW)
                fm.wait(3)
            os.startfile("roblox://placeId=" + PLACE_ID)
            t = time.time()
            while time.time() - t < 150:             # ("Waiting for an available server" took longer than 90 s, and leaving starts the queue again)
                fm.wait(2)
                if not fm.roblox_in_front() or time.time() - t < 6:
                    continue
                im = self.grab()
                if self.hud(im) or self.close_events(im):
                    fm.wait(2.5)
                    return
        raise Lost("the game did not come back")

    # ---- a floor
    def floor_now(self, im):
        """The number after the red FLOOR, top middle (0 = none). A white clock lies over the word, and the OCR skips a digit standing alone: so only the red, with a new word in front."""
        c = cv2.resize(crop(im, 700, 8, 920, 46, TOP), (660, 114), interpolation=cv2.INTER_CUBIC).astype(int)
        red = ((c[:, :, 2] > 110) & (c[:, :, 2] > 1.7 * c[:, :, 1])).astype(np.uint8)
        g = sorted(tuple(int(v) for v in q[:4]) for q in cv2.connectedComponentsWithStats(red)[2][1:] if 35 < q[3] < 90 and q[2] < 70)
        for i in range(1, len(g)):
            if g[i][0] - g[i - 1][0] - g[i - 1][2] > 16:              # the space after FLOOR
                x0 = x1 = g[i][0]
                for q in g[i:]:
                    if q[0] - x1 > 16:                                # "10 . BOSS"
                        break
                    x1 = q[0] + q[2]
                if x1 - x0 > 220:                                     # wider than any number: red things of the fight behind it
                    return 0
                sheet = np.full((174, 520), 255, np.uint8)
                cv2.putText(sheet, "FLOOR", (40, 110), cv2.FONT_HERSHEY_SIMPLEX, 2, 0, 7)
                num = red[:, x0 - 3:x1 + 3]
                sheet[30:30 + len(num), 290:290 + num.shape[1]][num > 0] = 0
                return floor_number(inventory.ocr([cv2.cvtColor(sheet, cv2.COLOR_GRAY2BGR)], "plain", 1, 1).get(0, ""))
        return 0

    def twice(self, f):
        """The same number as the last time? One look in about 100 misreads it: 75 as 76 and then as 761 (2026-12-28)."""
        same, self.seen = f == self.seen, f
        return same

    def left(self, im):
        m = re.search(r"(\d+)\s*$", read(im, 640, 48, 800, 76, at=TOP))
        return int(m[1]) if m else None

    def bosses(self, im):      # the health of the (mini) bosses: their names lie over ENEMIES LEFT
        return boss_bars(im)

    def panorama(self):
        """A full circle in first person: four pictures a quarter turn apart, as 360 degrees side by side (from 45 left of straight ahead)."""
        views = []
        for _ in range(4):
            views.append(unroll(self.scr.grab_color()))
            self.look(90)
            fm.wait(0.08)
        return np.hstack(views)

    def leave_cage(self, out=False):      # first person only to find the gate, then out a little and straight on (the user)
        t, again = time.time(), out
        if not self.ready or self.bosses(self.grab()):   # a boss's introduction puts the camera back out
            self.zoom("i")
        self.ready = False
        pano = self.panorama()
        deg, wide = exit_angle(pano)
        cage = wide < (60 if out and self.floor % 10 else 0 if out else 90)     # some floors start in the open: nothing to get out of. Later on, bars all round = still inside (floor 59)
        if not cage:
            deg = light_angle(pano)                  # the pit map can start on the walkway: over the fence and down (the user: "go down to the lower middle area")
        self.look((deg + 180) % 360 - 180)
        fm.wait(0.08)
        out = self.grab()
        self.look(0, 10)                             # over the wings, not through them
        s = time.time() - t
        key_down("w")                                # already on the way while it zooms out
        if self.floor % 10:
            self.zoom("o")
        else:                                        # the boss: as far out as the raids do (ZOOM_OUT in ahk/turnaim.ahk), so its name plate is in the picture
            for _ in range(7):
                self.tap("o", 0.05)
                fm.wait(0.05)
            self.park()
        log(f"  the exit is at {deg:.0f} degrees ({wide:.0f} wide), {s:.1f} s" + ("" if cage else f": no cage, to the lights at {deg:.0f}"))
        self.ramped = not again and cage and ramp(pano, deg)
        pit = not cage or self.ramped or self.floor % 10 == 0        # (a boss: to the middle of its arena)
        drop = self.ramped and self.floor > 80
        self.forward(1.3 if again and not cage else 2.3 if drop else 3.5 if pit else 1.2, jump=not cage)   # to the BOTTOM of the ramp: stopping higher up they get stuck below you; elsewhere just clear of the gate, they come (the user)
        if drop:                                     # halfway down, then off its right side: at the bottom all 13 hit at once, dead in 5 s (floor 85, 2027-01-02: 3 of 6 cleared, with this 7 of 8; the user's idea)
            self.tap("d", 1.0)
            log("  off the ramp to the right")
        save(pano, f"pano_f{self.floor}_exit{deg:.0f}_wide{wide:.0f}")
        save(out, f"exit_f{self.floor}")
        save(self.grab(), f"spot_f{self.floor}")     # where it stands and spins

    def forward(self, s, jump=False):
        key_down("w")
        try:
            t = time.time()
            ran = 0
            while ran < s and time.time() - t < s + 5:   # only the sprinting counts: swinging at somebody in the gate used up the time, and it stayed in the cage (2026-12-28)
                if jump:
                    self.tap("space", 0.06)
                a, close = time.time(), near(self.grab())
                self.step(close)
                ran += 0 if close else time.time() - a
        finally:
            self.stop()

    def step(self, close):     # on the way: swinging slows the walk down (the user), so sprint until somebody is close
        if close:
            key_up("shift")
            self.swing()
        else:
            key_down("shift")
            fm.wait(0.03)

    def spin(self, close=False):   # `close`: somebody is within reach, on a boss floor both skills first, when they are back (see cast; elsewhere they only cost time, the user, 2027-01-01). As in the raids: the attack held, W A S D 70 ms each (equal, or it drifts): hits all round without leaving the spot
        if close and self.floor % 10 == 0 and time.time() > self.cast_at:
            self.cast()
        mouse_down()
        for k in "wasd":
            self.tap(k, 0.07)

    def cast(self):
        """Both skills, most of a Greataxe's damage. None starts during a swing: pressed with the attack held, they stood ready from full health until we were dead (filmed, floors 82 and 83, 2027-01-01)."""
        self.stop()
        fm.wait(0.6)                                 # the swing ends (SKILL_PRE_MS in ahk/raids.ahk)
        for k in "xz":
            self.tap(k, 0.12)
            fm.wait(1.7)                             # shortcut: the cast of Windcaller and Mightfall, a few others take up to 2.7 s; read the labels as the raids do if somebody's second skill gets lost
        log("  both skills")
        self.cast_at = time.time() + 6               # (x is back after 5-9 s, z after 8-10)

    def stop(self):
        mouse_up()
        key_up("shift")
        key_up("w")

    def meet(self):
        """Floors above 90 (from 81 it was no better: 4 deaths in 9 floors and slower, 2027-01-01): they are at the gate at once, and 46,273 health went down to 1,574 while we looked for the way out (floor 97,
        2026-12-28). Hitting them heals: so fight in the cage until nobody has died or lost health for 3 s. True: all of them dead."""
        start = time.time()
        moved, n = start + 4, None                   # the first ones may have to come up the ramp: 7 s for those (floor 94)
        close = False
        while time.time() - moved < 3 and time.time() - start < 40:
            self.spin(close)
            im = self.grab()
            if cards_up(im) or (n is None and self.over(im)):
                break
            was, n = n, self.bosses(im) or self.left(im) or n
            close = near(im) or golem(im, 6000)
            if n != was and was is not None or close or health(im, self.full) < 0.93:
                moved = max(moved, time.time())      # still at it: it walked off with a giant right in front of it (floor 92)
        self.stop()
        self.ready = False                           # still zoomed out
        log(f"  met them in the cage for {time.time() - start:.0f} s, {n} left")
        return cards_up(self.grab()) or self.over(self.grab())

    def fight(self):
        """Until the card screen is up. The enemies mostly come by themselves; the stuck ones get a red outline and are run down."""
        start = moved = time.time()
        n = looked = None
        steps = last = tries = seen = 0
        grew = start
        walker = None
        if self.floor == 90:
            moved -= 2                               # it stays at the far end: straight to it, no waiting on the spot
        while True:
            im = self.grab()
            if cards_up(im):
                self.stop()                          # held on to the next floor it walked out of the cage, or into its bars, before the look round (2026-12-28)
                return
            now = time.time()
            if looked is None or now - looked > (0.5 if self.floor == 90 else 1):
                looked, was, n = now, n, self.bosses(im) or self.left(im) or n
                if n != was:
                    moved, steps, tries = now, 0, 0
                if self.twice(self.floor_now(im)) and self.seen == self.floor + 1:             # its card screen went by unseen (the green cards of floor 50, 2026-12-28)
                    self.stop()
                    self.fresh = self.fresh and self.floor % 10 != 0
                    log(f"floor {self.floor}: the next floor has begun without a card screen")
                    return
                if self.floor % 50 == 0 and self.bosses(im) is None and self.left(im) is None:
                    self.green(im)
                if self.bosses(im) is None and self.left(im) is None and self.over(im):
                    self.stop()
                    log(f"died on floor {self.floor}, {n} left, after {now - start:.0f} s")
                    return False
                if now - moved > 100 or now - start > 420:
                    raise Lost(f"floor {self.floor}: still {n} enemies left")
            if self.floor % 10 == 0 and not walker and looked == now:
                walker = boss_eye(im)
            # the golem at once: beside it 40% in 8 s and our health back to full, away from it dead in 5 s (14:43)
            if walker and now - moved > (1.3 if walker is golem else 3):           # 722,849 health on floor 70, 4,342,029 on 90: 100 s without finding it (2026-12-28)
                o = walker(im)
                if not o and now - seen < 0.8:       # its flashes hid it for a moment: on, not a whole turn round (14:51: 20 s lost)
                    key_down("w")
                    self.step(False)
                    continue
                if not o:
                    self.stop()
                    self.turn(90)
                    fm.wait(0.1)
                    continue
                seen = now
                deg = math.degrees(math.atan((o[0] - 720) / FOCAL))
                if abs(deg) > 6:
                    mouse_up()
                    self.turn(deg)
                if o[2] > 25000 if walker is golem else o[1] > 140 or o[2] > 4500:        # beside it
                    self.stop()
                    self.spin(True)
                    self.spin()
                else:
                    key_down("w")
                    self.step(False)
                continue
            # shot at from afar with nobody in reach: spinning on, half the health went in 6 s and the last one stood there in sight (floor 78, 2027-01-01)
            shot = now - moved > 1 and self.floor % 10 and 0 < health(im, self.full) < 0.6 and not near(im) and outlines(im)
            if not shot and now - moved < 5 or now - moved < (15 if self.floor % 10 == 0 else 10 if self.floor % 5 == 0 or near(im) or self.floor > 90 and golem(im, 6000) else 0):      # they come and die: stay on the spot (the user). A boss walks about: 5 s sent us off to the edge (floor 30, 2026-12-28); and a mini boss's name hides the count, so the others die unseen (floor 55)
                key_up("w")
                key_up("shift")
                self.spin(near(im) or self.floor > 90 and golem(im, 6000))
                continue
            o = outlines(im)
            if o:
                mouse_up()
                x, w, h, px, low = o[0]
                top = ramp_line(im) if low < 150 else None
                if top and abs(top[0] - x) < 400:                  # up on the walkway, and here is the ramp: straight at it there is only the wall below (floor 15, 2026-12-29)
                    log("  the last ones stand up on the walkway: up the ramp")
                    self.climb()
                    continue
                deg = math.degrees(math.atan((x - 720) / FOCAL))
                if abs(deg) > 4:
                    self.turn(deg)
                if h > 220:                          # close enough to hit (at 105 it stood swinging at a pillar, 2026-12-28)
                    self.stop()
                    self.swing()
                    self.swing()
                    if now - moved > 4 + 4 * steps:              # it is above or below us, not in front
                        steps += 1
                        self.forward(1.5)
                    continue
                key_down("w")
                self.step(h > 130 or near(im))
                if h > last * 1.02 or h < last * 0.8:            # getting nearer, or another one
                    last, grew = h, time.time()
                elif time.time() - grew > 1.2:                   # something is in the way (the tree, a pillar): round it, further out to each side in turn
                    self.tap("space", 0.06)
                    self.tap("da"[tries % 2], 0.6 * (tries + 1))
                    tries, last = min(tries + 1, 5), 0
                continue
            key_up("w")
            key_up("shift")
            self.spin()
            if now - moved > 5 + 4 * steps:          # nobody comes: once round for a red outline, then further on (the ramp of the pit, the hallway)
                steps += 1
                self.stop()
                up = None
                for k in range(4):
                    self.turn(90)
                    fm.wait(0.1)
                    im = self.grab()
                    if outlines(im) or cards_up(im):
                        break
                    save(im, f"search_f{self.floor}")
                    if self.floor % 10 and self.run_at(im):
                        break
                    x = planks(im) if self.ramped else None
                    if x is not None:
                        up = (k - 3) * 90 + math.degrees(math.atan((x - 720) / FOCAL))
                else:
                    if up is not None:               # nobody down here: they stand up on the walkway, by the cage (floor 82, 2026-12-28)
                        log("  nobody below: back up the ramp")
                        self.ramped = False          # once
                        self.turn((up + 180) % 360 - 180)
                        self.forward(3.5)
                    elif steps % 2:
                        self.forward(1.3)
                    else:
                        self.leave_cage(out=True)    # aim again from here

    def raid_boss(self):
        """A boss with the logic of the raids (the user, 2026-12-30): its name plate, turning only until it hits, both skills. fight() goes on afterwards, whatever came of it."""
        ahk = setup_macro.find_ahk()
        if not ahk:
            return
        self.stop()
        t, here = time.time(), os.path.dirname(os.path.abspath(__file__))
        run = subprocess.Popen([ahk, os.path.join(here, "ahk", "raids.ahk"), "--abyss-boss", str(self.floor)])
        while run.poll() is None and not Ctl.quit:   # (F6 and F8 are its own keys too)
            time.sleep(0.05)
        if run.poll() is None:
            subprocess.run([ahk, os.path.join(here, "tools", "quit_raids.ahk")])
        self.park()
        log(f"  the boss as in the raids: {time.time() - t:.0f} s" + ("" if run.returncode == 0 else ", did not get it: the old way"))

    def climb(self):
        """Up the ramp of the pit map: sideways until it stands upright in the picture, then straight on. From beside it, it ran underneath (floor 15, 2026-12-30)."""
        self.stop()
        for k in range(10):
            im = self.grab()
            line = ramp_line(im)
            save(im, f"climb_f{self.floor}")
            if not line:
                break
            deg = math.degrees(math.atan((line[0] - 720) / FOCAL))
            if abs(deg) > 4:
                self.turn(deg)
                fm.wait(0.1)
                line = ramp_line(self.grab()) or line
            if abs(line[1]) < 0.12:
                break
            self.tap("d" if line[1] > 0 else "a", min(0.6, 0.15 + 0.6 * abs(line[1])))
        log(f"  the ramp leans {line[1]:.2f} after {k} steps" if line else f"  lost the ramp after {k} steps")
        self.forward(3.5)
        for _ in range(5):                               # started further off, it stopped one step short of the walkway and fell back down (floor 88, 2026-12-30)
            line = ramp_line(self.grab())
            if not line or abs(line[0] - 720) > 300:
                break
            self.forward(0.4)
        save(self.grab(), f"climbed_f{self.floor}")
        self.ramped = False

    def run_at(self, im):
        """To a light blue enemy standing far off (two stayed up by the ramp of floor 82 for 80 s, 2026-12-28). True: there was one."""
        for k in range(6):
            o = golem(im, 110, 200)
            if not o:
                return k > 0
            log(f"  a blue enemy at x {o[0]}, {o[2]} px: to it")
            self.turn(math.degrees(math.atan((o[0] - 720) / FOCAL)))
            if o[2] > 6000:
                return True
            self.forward(0.7)
            im = self.grab()
        return True

    def green(self, im):
        """The special cards of floor 50, 100...: that screen has another title. shortcut: never seen yet (2026-12-28), so the names are looked for
        anywhere in the middle and a picture is kept; when nothing is found the game picks one of them itself. Read it like the others once we have the picture."""
        self.stop()
        save(im, f"green_f{self.floor}")
        words = [(x / 2, t.lower()) for x, y, w, h, t in inventory.loot.ocr(crop(im, 0, 225, 1440, 630), 1)]
        gold = [x for x, t in words if "golden" in t or "tide" in t]
        if gold or any("abyssal" in t for _, t in words):
            pick = 1 if not gold else 1 if gold[0] < 600 else 2 if gold[0] < 820 else 3
            log(f"  floor {self.floor}, the green cards: " + " ".join(t for _, t in words)[:200] + f" | pick {pick}")
            self.tap(str(pick))
            fm.wait(1.5)

    def choose(self):
        """The card screen: about 12 s, then the game picks by itself; each reroll gives 4 more."""
        t = time.time()
        fm.wait(0.8)                                 # the third Reroll button comes up last
        used = 0
        while time.time() - t < 45:
            im = self.grab()
            if not cards_up(im):
                return
            self.floor = floor_number(read(im, 620, 150, 820, 172, scale=3)) or self.floor
            got = inventory.ocr([cv2.resize(crop(im, a, 345, b, 402), (384, 114)) for a, b in ((412, 588), (624, 816), (852, 1028))], "plain", 2, 3)
            cards = [card(got.get(i, "")) for i in range(3)]
            if any(r is None for _, r in cards) and time.time() - t < 8 + 3 * used:    # one still lies face down
                fm.wait(0.15)
                continue
            held = read(im, 250, 705, 1100, 742)
            # one look in ten misses them, so: the most we saw in this run, and above 20 always both (it leaves at 19 without)
            greeds = self.greeds = max(self.greeds, greed_count(held, read(im, 250, 655, 1100, 692)), WANTED if self.floor > 20 else 0)
            skips = skips_left(read(im, 190, 172, 352, 206))
            # not for skips: leaving takes 29 s, a skip saves 6 (three curses: "let the timer run out to take no card", 2026-12-28)
            spent = not self.fresh and greeds < WANTED and any(self.rolls)
            do = plan(self.floor, cards, greeds, [self.rolls[i] < 3 and button_there(im, i) for i in range(3)], skips, spent)
            log(f"  floor {self.floor}: " + " | ".join(f"{n} ({r})" for n, r in cards) + f" | held: {held} | skips {skips} | {do}")
            if do[0] == "reroll":
                x, y = ((503, 631), (719, 622), (936, 631))[do[1]]
                self.click(x, y)
                self.rolls[do[1]] += 1
                used += 1
                fm.wait(0.7)
                continue
            save(im, f"cards_f{self.floor}")
            if self.floor % 10 == 0:
                self.fresh = False
            if do[0] == "wait":
                fm.wait(4)
                continue
            if do[0] == "leave":
                self.leave()
                return
            if do[0] == "pick":
                self.tap(str(do[1] + 1))
            else:
                self.click(270, 190)
            fm.wait(1.5)
            if not cards_up(self.grab()):
                self.greeds += do[0] == "pick" and cards[do[1]][0] == "Greed"
                return
        raise Lost("the card screen does not go away")

    def leave(self):
        log("leaving the Abyss, to start again from the checkpoint")
        self.click(1129, 723)
        fm.wait(0.4)
        self.click(1129, 723)                        # it asks "Sure? Leave" first
        fm.wait(2)
        im = self.grab()
        save(im, "leaving")
        if cards_up(im):
            raise Lost("Leave Abyss did not work")

    def again(self):           # the screen after leaving or dying: Retry goes straight to the start, no lobby
        log("Retry")
        save(self.grab(), "over")
        self.click(488, 750)
        self.rolls, self.greeds, self.fresh = [0, 0, 0], 0, True
        t = time.time()
        while time.time() - t < 45:
            fm.wait(0.5)
            if self.floor_now(self.grab()):
                return
        raise Lost("no floor after Retry")

    # ---- the guild boss
    def guild_now(self):
        try:
            text = open(os.path.join(DATA, "guild_times.txt"), encoding="utf-8").read()
        except OSError:
            return False
        return time.time() - self.guild_at > 3600 and guild_due(guild_in(text, guild_clock(text, time.time())), self.floor)

    def guild(self):
        """The guild trip of the raids macro, once: loadout 1, the guild island, the boss, back, loadout 2. The Abyss goes on from the last checkpoint."""
        self.guild_at = time.time()                  # (first: an error must not send us there again and again)
        ahk = setup_macro.find_ahk()
        if not ahk:
            return log("guild boss: AutoHotkey is not installed, staying here")
        log(f"guild boss soon: leaving the Abyss after floor {self.floor}")
        release_all()
        if not self.hud(self.grab()):
            self.home()
        here = os.path.dirname(os.path.abspath(__file__))
        trip = subprocess.Popen([ahk, os.path.join(here, "ahk", "raids.ahk"), "--live", "--guild-now"])
        while trip.poll() is None and not Ctl.quit:  # (F6 and F8 are its own keys too; no fm.wait: a pause must not leave it running beside us)
            time.sleep(0.5)
            if time.time() - self.guild_at > 2400:
                log("guild boss: the trip does not end, stopping it")
                subprocess.run([ahk, os.path.join(here, "tools", "quit_raids.ahk")])
                trip.wait(30)
        log("guild boss: done (what happened is in raids.log), back to the Abyss")
        self.floor, self.ready, self.ramped = 0, False, False
        self.deaths = {}                             # (at 2:00 every floor pays again)

    # ---- everything
    def over(self, im):
        # the green of the button first: reading takes 0.3 s, and with one read in every look the countdown was over before it had zoomed in (4 s at the gate, floor 84, 2027-01-01)
        return share(im, (320, 722, 655, 780), lambda b, g, r: (g > b + 12) & (g > r + 12)) > .1 and "retry" in read(im, 320, 722, 655, 780, scale=1).lower()

    def where(self, im):
        if cards_up(im):
            return "cards"
        if self.over(im):
            return "over"
        if self.floor_now(im) or self.left(im) is not None or self.bosses(im):
            return "floor"
        if lobby_panel(im):
            return "panel"
        if self.close_events(im):
            return "world"
        return "world" if self.hud(im) else None

    def run(self, floors=0):
        """True: it gave up, the raids are next."""
        self.blank, lost = time.time(), 0
        while not floors or self.floors < floors:
            try:
                w = self.where(self.grab())
                if w:
                    self.blank = time.time()
                if w == "cards":
                    self.choose()
                    self.floors += 1
                    lost = 0
                    if self.guild_now():
                        self.guild()
                elif w == "floor":
                    im = self.grab()
                    f = self.floor_now(im) or ((self.floor + 1 if self.floor else 10) if self.bosses(im) else 0)
                    if f and f not in (self.floor, self.floor + 1) and not self.twice(f):
                        continue                     # (after Retry it is another floor: that one reads the same again)
                    boss, n = self.bosses(im), self.left(im)
                    if not f or (n is None and not boss):      # still counting down
                        if f and not self.ready:
                            self.equip()
                            if f <= 90 or not self.measured:
                                self.zoom("i", True)
                                if f > 90:           # there it fights in the cage first, zoomed out
                                    self.zoom("o")
                            self.ready = True
                        fm.wait(0.05)
                        continue
                    self.floor = f
                    t = time.time()
                    log(f"floor {f}: " + (f"boss {boss}" if boss else f"{n} enemies"))
                    if f == 90 and totem_slot():     # (a boss floor has no countdown; the gate is open, but the golem waits at the far end)
                        self.totem()
                    if not self.ready or f == 90 or "ttack" not in read(im, 1095, 868, 1175, 897, at=RIGHT_LOW):     # the hint for the weapon in hand
                        self.equip()
                    if f % 10 == 0 or f <= 90 and not (f > 70 and near(self.grab())) or not self.meet():
                        self.leave_cage()
                    # only him: he died in 17 s; golems and Behemoths took longer than the old way, and floor 90 killed us 8 times in a row (2026-12-30)
                    if f % 10 == 0 and "HELLB" in boss_name(self.grab()):
                        self.raid_boss()
                    if self.fight() is not False:
                        log(f"floor {f} done in {time.time() - t:.0f} s")
                    elif f > 80:
                        self.deaths[f] = self.deaths.get(f, 0) + 1
                elif w == "over":
                    worst = max(self.deaths, key=self.deaths.get, default=0)
                    if self.deaths.get(worst, 0) >= GIVE_UP:
                        log(f"died {self.deaths[worst]} times on floor {worst}: enough, on to the raids")
                        self.home()
                        return True
                    self.again()
                elif w == "panel":
                    self.enter()
                elif w == "world":
                    if self.guild_now():
                        self.guild()
                        continue
                    self.go_in()
                elif time.time() - self.blank > 90:
                    raise Lost("nothing known on the screen for 90 s")
                else:
                    fm.wait(0.5)
            except Paused:
                raise
            except Exception as e:                   # (any other mistake too: one of them ended a night's run on floor 80, 2026-12-28)
                release_all()
                lost += 1
                log(f"LOST ({lost}): {e}" if isinstance(e, Lost) else f"ERROR ({lost}), going on: " + " | ".join(traceback.format_exc().split("\n")[-4:]))
                save(self.scr.grab_color(), "lost")
                if lost >= 6:
                    raise
                if isinstance(e, Lost) or lost > 2:
                    self.recover(lost)
                self.blank = time.time()


def unroll(im, lens=0):
    """The 90 degrees in front, 600 px wide."""
    k, lens = im.shape[0] / 900, lens or LENS
    a = np.radians((np.arange(600) + 0.5) * 0.15 - 45)
    x = np.tile((im.shape[1] / 2 + lens * np.tan(a) * k).astype(np.float32), (300, 1))
    y = np.tile(((450 + (165 + (np.arange(300) + 0.5) * 605 / 300 - 450) * lens / FOCAL) * k).astype(np.float32)[:, None], (1, 600))
    return cv2.remap(im, x, y, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


LENSES = range(410, 681, 10)       # a field of view of 95 to 67: a bit past the game's 70 to 90, so that the ends are met as well


def fit(a, b, yaws, lenses=LENSES):
    """(how alike, degrees, lens): the turn to the right from screen a to screen b, after level(). Every guess turns b back and lays it on a."""
    def small(im):
        g = cv2.resize(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (320 * im.shape[1] // im.shape[0], 320), interpolation=cv2.INTER_AREA)
        g = cv2.GaussianBlur(g, (7, 7), 0).astype(np.float32)
        g -= cv2.GaussianBlur(g, (0, 0), 25)         # the light evened out: in the dark lobby a wrong turn was as alike (0.7) as the right one; now 0.3 at most against 0.66 (2026-12-28)
        return g / (np.sqrt(cv2.GaussianBlur(g * g, (0, 0), 25)) + 2)
    a, b = small(a), small(b)
    h, w = a.shape
    inside = np.zeros((h, w), np.uint8)
    inside[int(h * 0.22):int(h * 0.8), int(w * 0.03):int(w * 0.97)] = 1               # not the HUD
    best = (0.0, 0.0, FOCAL)
    for deg in yaws:
        down, y = math.radians(80 - 58 * deg / 28), math.radians(deg)                 # level() goes 58 up when it knows the sensitivity, more or less with a wrong one, and so does a turn of 28
        tilt = np.array([[1, 0, 0], [0, math.cos(down), -math.sin(down)], [0, math.sin(down), math.cos(down)]])
        turn = np.array([[math.cos(y), 0, -math.sin(y)], [0, 1, 0], [math.sin(y), 0, math.cos(y)]])
        for lens in lenses:
            k = np.array([[lens * h / 900, 0, w / 2], [0, lens * h / 900, h / 2], [0, 0, 1]])
            to_b = k @ tilt @ turn @ tilt.T @ np.linalg.inv(k)
            on = (cv2.warpPerspective(inside, to_b, (w, h), flags=cv2.INTER_NEAREST | cv2.WARP_INVERSE_MAP) & inside) > 0
            if on.sum() < 0.08 * h * w:
                continue
            p, q = a[on], cv2.warpPerspective(b, to_b, (w, h), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)[on]
            if p.std() > 0.05 and q.std() > 0.05:
                best = max(best, (float(np.corrcoef(p, q)[0, 1]), deg, lens))
    return best


def exit_angle(pano):
    """(degrees, width) of the widest stretch without a bar in the 360 degrees (from -45). A bar is darker in blue than what is on both
    sides of it: a fixed darkness failed, an enemy's red light on the bars or a dark wall behind them (floor 1, 2026-12-28)."""
    blue = cv2.GaussianBlur(pano[90:190, :, 0], (5, 5), 0)
    blue = np.hstack([blue[:, -300:], blue, blue[:, :300]])
    around = cv2.morphologyEx(blue, cv2.MORPH_CLOSE, np.ones((1, 241), np.uint8)).astype(float)
    bar = ((around - blue) > 0.35 * around)[:, 300:-300].mean(axis=0).reshape(480, 5).mean(axis=1) > 0.4
    bar |= around[:, 300:-300].mean(axis=0).reshape(480, 5).mean(axis=1) < 10    # pitch black behind the bars: they don't stand out, but the gate is never there (floor 31, 2026-12-28)
    if not bar.any():
        return 0.0, 360.0
    best_k = best_n = n = 0
    first = int(np.argmax(bar))
    for k in range(first, first + 481):
        n = 0 if bar[k % 480] else n + 1
        if n > best_n:
            best_k, best_n = k, n
    wide = best_n * 0.75
    if wide < 30:                                    # only a gap between two bars: something dark behind the gate cut it in two (the pit map)
        return open_angle(pano), wide
    deg = ((best_k + 0.5 - best_n / 2) % 480) * 0.75 - 45
    if wide < 50:                                    # narrow, and the other rule points elsewhere: that one was right (floors 55, 58, 59 and 78: dark bars before a dark wall)
        other = open_angle(pano)
        if abs((deg - other + 180) % 360 - 180) > 20:
            return other, wide
    return deg, wide


def open_angle(pano):
    """The 36 degrees with the fewest upright edges and the most light. Right on 16 of 17 recorded floors; the other had a mini boss in the gate."""
    blue = cv2.GaussianBlur(pano[:, :, 0], (5, 5), 0).astype(float)
    edge = np.abs(cv2.Sobel(np.hstack([blue[:, -60:], blue, blue[:, :60]]), cv2.CV_64F, 1, 0, ksize=3))[100:160, 60:-60]
    for x in range(0, 2400, 600):                    # the seams of the four pictures
        edge[:, x:x + 6] = edge[:, x - 6 if x else 2394:x or 2400] = 0

    def around(v):
        v = v.reshape(480, 5).mean(axis=1)
        v = np.convolve(np.r_[v[-49:], v, v[:49]], np.ones(49) / 49, "same")[49:-49]
        return (v - v.mean()) / (v.std() + 1e-9)
    score = around(np.log(blue[20:90].mean(axis=0) + 5)) - around(np.log1p(edge).mean(axis=0))
    return float(np.argmax(score)) * 0.75 - 45


def ramp(pano, deg):
    """The pit map: a red-brown wooden beam right across the gate, below eye level, with bare floor under it (floors 6 and 8, above 10 also
    12, 14, 16, 18). Without the bare floor it is the cage's own boards in an enemy's red light."""
    w = np.roll(pano, 1200 - int((deg + 45) / 0.15), axis=1)[72:190, 1090:1310].astype(int)
    row = ((w[:, :, 2] > 1.15 * w[:, :, 0]) & (w[:, :, 2] > 20)).mean(axis=1)
    beam = np.convolve(row[:70], np.ones(12) / 12, "valid")
    k = int(beam.argmax()) + 12
    return bool(beam.max() > 0.52 and np.convolve(row[k:k + 48], np.ones(8) / 8, "valid").min() < 0.4)


def light_angle(pano):
    """Where most of the lamps and glowing crystals are: the pit, seen from the walkway above it."""
    c = pano[:90].astype(int)                        # above eye level: a pool on the ground glows too
    lit = ((c[:, :, 0] > 150) & (c[:, :, 0] > c[:, :, 1] + 40)).sum(axis=0).reshape(120, 20).sum(axis=1)
    near = [lit[np.arange(k - 7, k + 8) % 120].sum() for k in range(120)]             # 45 degrees together
    return int(np.argmax(near)) * 3 - 43.5


def raids():
    """The raids macro, with the settings of the app. It goes to the guild boss by itself."""
    ahk = setup_macro.find_ahk()
    if not ahk:
        return log("the raids need AutoHotkey, which is not installed")
    try:
        with open(os.path.join(DATA, "launcher.json"), encoding="utf-8") as f:
            prefs = json.load(f)
    except (OSError, ValueError):
        prefs = {}
    here = os.path.dirname(os.path.abspath(__file__))
    log("starting the raids macro")
    subprocess.Popen([ahk, os.path.join(here, "ahk", "watchdog.ahk"), "--live", "--cycles", "0", "--max-hours", str(prefs.get("raid_hours", 8))]
                     + ["--old-aim"] * (prefs.get("raid_turn_aim") is False) + ["--gather"] * (prefs.get("raid_gather") is True), cwd=here)


def main():
    os.makedirs(PICS, exist_ok=True)
    fm.bind_key(fm.CFG["hotkeys"]["quit"], fm.quit_macro)
    fm.bind_key(fm.CFG["hotkeys"]["toggle"], fm.toggle)
    if "--launcher" in sys.argv:
        fm.listen_to_launcher()
    m = Macro()
    floors = int(sys.argv[sys.argv.index("--floors") + 1]) if "--floors" in sys.argv else 0
    Ctl.running, next_up = True, False
    log("started (F6 = pause, F8 = stop)")
    try:
        while not Ctl.quit:
            try:
                next_up = m.run(floors)
                break
            except Paused:
                release_all()
                log("stopping" if Ctl.quit else "paused (F6 goes on)")
                while not Ctl.running and not Ctl.quit:
                    time.sleep(0.2)
    finally:
        release_all()
        log(f"stopped after {m.floors} floors")
    if next_up and not Ctl.quit:
        raids()


if __name__ == "__main__":
    main()
