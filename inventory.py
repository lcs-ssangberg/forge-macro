"""What is in your stash, read from pictures of the inventory (T, Stash): names and amounts, for the app.

forge_topdown.py scrolls through the list (read_stash) and saves the long picture that stitch() makes; loot.py reads that with read().
Nothing here looks at the screen or presses anything. Test: python tests/test_inventory.py"""
import collections
import functools
import json
import os

import cv2
import numpy as np

import loot

COLS = 6
SIZE = 137  # a card's width at 2880 pixels: every card is brought to this before its number is read
TOP, BOX = 90, 14  # where the number is on a card; the width of a digit's picture in templates/stash_digits.png (0 to 9, then x)
FIT = 0.12  # how different a digit may look (the right one: 0.09 at most, also at 1920 pixels wide)
# what can be in a stash besides what loot.py and the app's data know
OTHER = ["Tiny Essence", "Small Essence", "Medium Essence", "Large Essence", "Greater Essence", "Superior Essence", "Epic Essence", "Legendary Essence", "Mythical Essence",
         "Christmas Potion", "2x Gold Potion", "Fungi's Potion", "XP Potion", "Portal", "Hollow Lantern", "Simple Lantern", "Snow Star", "Golem Snack", "Skull", "Warrior Skull",
         "Gold Raid Shard", "Silver Raid Shard", "Abyss Shard", "Mastery Scroll", "Double Mastery Scroll"]
OTHER += [f"{a} {b} {n}" for a in ("Luck", "Miner", "Damage", "Health", "Vitality", "Warrior", "XP") for b in ("Potion", "Totem") for n in ("I", "II", "III")]
OTHER += [f"Abyss Ore Chest {n}" for n in ("I", "II", "III")]


# ----------------------------------------------------------------------------- the pictures

def find_list(screen):
    """(x, y, step) of the first card in the open inventory, on a picture of the whole game; step = from one card to the next. None = no cards."""
    W = screen.shape[1]
    st = cv2.connectedComponentsWithStats((screen.max(axis=2) > 60).astype(np.uint8))[2][1:]
    st = [s for s in st if 0.035 * W < s[2] < 0.065 * W and 0.92 < s[2] / s[3] < 1.09]
    best = []
    for a in st:  # the most that stand in one grid (the hotbar has squares too)
        p = a[2] * 152.5 / SIZE
        grid = [s for s in st if abs(s[2] / a[2] - 1) < 0.05 and all(abs((s[k] - a[k]) / p - round((s[k] - a[k]) / p)) < 0.08 for k in (0, 1))]
        best = max(best, grid, key=len)
    if len(best) < 3:
        return None
    return int(min(s[0] for s in best)), int(min(s[1] for s in best)), float(np.median([s[2] for s in best])) * 152.5 / SIZE


def view(screen, at):
    """The part of the game's picture that scrolls: six cards wide, almost four high."""
    x, y, p = at
    return screen[int(y - 0.066 * p):int(y + 3.843 * p), int(x - 0.059 * p):int(x + 6 * p)].copy()


def shift(a, b, guess=None):
    """How far the list moved up from picture a to b, in pixels. Rows of the same rune look alike: of near-equal answers the one nearest guess."""
    a, b = (cv2.cvtColor(p, cv2.COLOR_BGR2GRAY)[:, ::4].astype(np.int16) for p in (a, b))
    cost = np.array([np.abs(a[d:] - b[:len(b) - d]).mean() for d in range(int(0.85 * len(a)))])
    good = np.flatnonzero(cost <= cost.min() * 1.25 + 0.6)
    return int(good[0] if guess is None else good[np.argmin(np.abs(good - guess))])


def stitch(pictures, step=None):
    """One long picture of the list, from pictures taken while scrolling down by about step pixels each time."""
    out, last = [pictures[0]], pictures[0]
    for p in pictures[1:]:
        d = shift(last, p, step)
        if d:
            out.append(p[len(p) - d:])
            last = p
    return np.vstack(out)


def cards(img):
    """The item cards on a picture of the list, left to right and down, each SIZE x SIZE."""
    W, top = img.shape[1], img.max(axis=2)
    st = cv2.connectedComponentsWithStats((top > 60).astype(np.uint8))[2][1:]
    st = [s for s in st if 0.12 * W < s[2] < 0.17 * W and 0.92 < s[2] / s[3] < 1.09]
    if len(st) < 3:
        return []
    size = int(round(np.median([s[2] for s in st])))
    pitch = size * 152.5 / SIZE  # (the columns and the rows are equally far apart)

    def line(v):  # where the first one is, and how far apart they are
        v = np.array(sorted(set(v)), float)
        near = [d for d in np.diff(v) if abs(d / pitch - 1) < 0.06]
        p = np.mean(near) if near else pitch
        k = (v - v[len(v) // 2]) / p
        v = v[np.abs(k - np.round(k)) < 0.08]
        k = np.round((v - v[0]) / p)
        p, o = np.polyfit(k, v, 1) if k.max() > 0 else (p, v[0])
        return p, o - p * int((o + 0.1 * p) / p)
    (px, x0), (py, y0) = line([s[0] for s in st]), line([s[1] for s in st])
    out, end, edge = [], 0, max(3, size // 22)
    for r in range(int((len(img) - y0) / py) + 1):
        for c in range(COLS):
            x, y = max(0, int(round(x0 + c * px))), max(0, int(round(y0 + r * py)))
            card = img[y:y + size, x:x + size]
            if card.shape[0] < 0.9 * size or card.shape[1] < 0.9 * size:
                continue
            v = card.max(axis=2)
            out.append(cv2.resize(card, (SIZE, SIZE), interpolation=cv2.INTER_CUBIC))
            if np.median(np.concatenate([v[:, :edge].max(axis=1), v[:, -edge:].max(axis=1)])) > 28:  # (an empty place has no edge; they are all at the end)
                end = len(out)
    return out[:end]


# ----------------------------------------------------------------------------- the amounts

def ink(card):
    """Where a card's number can be, as (how much each pixel looks like its grey, 200; what the favourite star does not cover)."""
    z = card[TOP:TOP + 36].astype(np.int16)
    like = np.clip(1.25 - np.abs(z - 200).max(axis=2) / 80, 0, 1).astype(np.float32)
    star = ((z[:, :, 2] - z[:, :, 0] > 90) & (z[:, :, 2] > 150)).astype(np.uint8)
    star[:, 62:] = 0
    return cv2.GaussianBlur(like, (0, 0), 0.8), cv2.dilate(star, np.ones((5, 5), np.uint8)) == 0


@functools.lru_cache(None)
def digits():
    """[(width, picture)] of 0 to 9 and x: each stands at the right side of its box."""
    strip = cv2.imread(os.path.join(loot.HERE, "templates", "stash_digits.png"), 0).astype(np.float32) / 255
    boxes = [strip[:, i * BOX:(i + 1) * BOX] for i in range(11)]
    return [(BOX - int(np.flatnonzero(b.max(axis=0) > 0.3)[0]), b) for b in boxes]


def amount(card, known=None):
    """The number after the x; 1 when the card has none. None = there is one, but it can't be read.
    Read from the right, where it always ends: the first digits of a long one are half behind the star."""
    like, free = ink(card)
    known = known or digits()

    def best(ends, downs):
        """(how different, digit, its left side, y) of the digit that fits best with its right side at one of these places."""
        found = (9.0, None, 0, 0)
        for e in ends:
            for y in downs:
                for d, (w, box) in enumerate(known):
                    x = e - w - 1
                    if x < 0 or e > like.shape[1]:
                        continue
                    see = free[y:y + 22, x:e]
                    if see.mean() < 0.3:
                        continue
                    diff = float((np.abs(like[y:y + 22, x:e] - np.pad(box, ((0, 0), (1, 0)))[:, -(w + 1):]) * see).sum() / see.sum())
                    if diff < found[0]:
                        found = (diff, d, e - w, y)
        return found
    diff, d, left, y = best(range(SIZE - 18, SIZE - 10), range(4, 12))
    if d is None or d == 10 or diff > FIT:
        return None if (like[8:28, SIZE - 26:SIZE - 13] > 0.8).mean() > 0.12 else 1  # (something is there, or nothing)
    text = ""
    while d is not None and d < 10 and diff < FIT:
        last = left
        text, (diff, d, left, y) = str(d) + text, best(range(left - 5, left + 1), range(y - 1, y + 2))
    # it must end at its x, or where the star hides the rest  (shortcut: over 999,999 the first digit is behind the star, and isn't seen)
    return int(text) if d == 10 and diff < 0.2 or free[y:y + 22, max(0, last - 9):last - 1].mean() < 0.5 else None


# ----------------------------------------------------------------------------- the names

@functools.lru_cache(None)
def known():
    with open(os.path.join(loot.HERE, "app", "data.json"), encoding="utf-8") as f:
        d = json.load(f)
    return {loot.squash(n): n for n in [*d["items"], *OTHER, *loot.known().values(), *d["ores"]]}


@functools.lru_cache(None)
def item_name(text):
    """The item whose name this is, or None when it isn't close to any."""
    s = loot.squash(text)
    return known().get(s) or loot.item_name(text) or next(
        (known()[k] for k in known() if len(s) > 5 and s[-3:] == k[-3:] and loot.difflib.SequenceMatcher(None, s, k).ratio() > 0.86), None)


def look_at(crop, how):
    """A name in grey, with the contrast the OCR needs: white on black, or black on white."""
    c = crop.astype(np.float32)
    g = c.max(axis=2)
    if how == "local":  # what stands out from its surroundings
        g = g - cv2.GaussianBlur(g, (0, 0), 6)
    elif how == "black":  # Anti Matter: black letters in a faint glow
        g = -np.minimum(g, np.percentile(g[:len(g) // 2], 70))
    lo, hi = np.percentile(g, (3, 99.5))
    g = np.clip((g - lo) / max(4, hi - lo), 0, 1) * 255
    return (255 - g if how == "dark" else g).astype(np.uint8)


def ocr(crops, look, scale, across):
    """The text on each small picture: all in one sheet for the OCR. {number: text}"""
    pad = 24
    H, W = max(len(c) for c in crops) + 2 * pad, crops[0].shape[1] + 2 * pad
    sheet = np.full((-(-len(crops) // across) * H, across * W), 255 if look == "dark" else 0, np.uint8)
    if look == "plain":
        sheet = cv2.cvtColor(sheet, cv2.COLOR_GRAY2BGR)
    for i, c in enumerate(crops):
        y, x = i // across * H + pad, i % across * W + pad
        sheet[y:y + len(c), x:x + c.shape[1]] = c if look == "plain" else look_at(c, look)
    got = collections.defaultdict(list)
    for x, y, w, h, t in loot.ocr(sheet, scale):
        got[int((y + h / 2) // H) * across + int((x + w / 2) // W)].append((y + h / 2, x, h, t))
    out = {}
    for i, words in got.items():
        words.sort()
        lines = [[words[0]]]
        for q in words[1:]:
            (lines[-1].append(q) if q[0] - lines[-1][-1][0] < 0.5 * q[2] else lines.append([q]))
        out[i] = " ".join(q[3] for ln in lines for q in sorted(ln, key=lambda q: q[1]))
    return out


LOOKS = [("plain", 2, 6), ("dark", 2, 6), ("local", 2, 6), ("light", 3, 5), ("local", 3, 5), ("black", 2, 4), ("dark", 3, 3), ("black", 3, 3), ("local", 2, 2), ("plain", 3, 2)]


def names(all_cards):
    """The name on each card. The OCR skips one now and then, but seldom the same one twice: ask again, in another way, for what is missing."""
    crops, seen = [c[7:44, 5:SIZE - 5] for c in all_cards], [[] for _ in all_cards]
    for n, look in enumerate(LOOKS):
        left = [i for i, s in enumerate(seen) if n < 2 or not any(item_name(t) for t in s)]
        if left:
            for k, text in ocr([crops[i] for i in left], *look).items():
                if k < len(left):
                    seen[left[k]].append(text)
    out = []
    for s in seen:
        good = [known()[loot.squash(t)] for t in s if loot.squash(t) in known()] or [item_name(t) for t in s if item_name(t)]
        # (a level loses an I sooner than it gains one: of Drain Edge II and III it is the longer)
        out.append(max(good, key=lambda g: (good.count(g.rstrip("I")), len(g))) if good else max(s, key=len, default=None))
    return out


def read(img):
    """[[name, amount]] of everything on a long picture of the stash, in its order; the same rune twice is one line with 2.
    An amount that can't be read is None. A name nobody knows is as the OCR saw it, or "?"."""
    found, out = cards(img), {}
    if not found:
        return []
    for name, n in zip(names(found), [amount(c) for c in found]):
        name = name or "?"
        out[name] = None if n is None or name in out and out[name] is None else out.get(name, 0) + n
    return [[k, v] for k, v in out.items()]
