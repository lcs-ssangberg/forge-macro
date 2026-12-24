"""Test: reading a picture of the stash (inventory.py). Drawn pictures, and the maker's own one if it is here (that needs AutoHotkey for the OCR).
python tests/test_inventory.py"""
import os
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import inventory  # noqa: E402

S, rng = inventory.SIZE, np.random.default_rng(1)


def card(n, star=True):
    """A card with a frame, some picture in it, xN bottom right and the favourite star over its left side."""
    c = np.full((S, S, 3), 25, np.uint8)
    c[30:85, 30:105] = cv2.resize(rng.integers(0, 255, (6, 8, 3), np.uint8), (75, 55))
    cv2.rectangle(c, (1, 1), (S - 2, S - 2), (60, 150, 160), 3)
    x = 122
    for ch in reversed(("x" + str(n)) if n else ""):
        w, box = inventory.digits()["0123456789x".index(ch)]
        a = (box[:, -w:, None] > 0.5).astype(np.float32)  # (the templates are softened, the game's digits are crisp)
        c[97:119, x - w:x] = (c[97:119, x - w:x] * (1 - a) + 200 * a).astype(np.uint8)
        x -= w + 1  # (the game leaves a gap too)
    if star:
        cv2.fillPoly(c, [np.array([[14, 106], [27, 103], [32, 92], [37, 103], [50, 106], [41, 113], [44, 124], [32, 118], [21, 124], [24, 113]])], (70, 190, 250))
    return c


# --- the amounts, with and without the star, from none to six digits
for n in (None, 1, 4, 7, 10, 17, 71, 88, 154, 407, 1234, 9056, 18530, 38919, 120412, 176915):
    for star in (True, False):
        assert inventory.amount(card(n, star)) == (n or 1), (n, star, inventory.amount(card(n, star)))

# --- a list of 45 cards, seen four rows at a time: put together, every card once, also on a small screen
want = [int(v) for v in rng.integers(1, 9999, 45)]
whole = np.zeros((10 + 153 * 8, 924, 3), np.uint8)
for i, n in enumerate(want):
    x, y = 9 + i % 6 * 153, 10 + i // 6 * 153
    whole[y:y + S, x:x + S] = card(n)[:, :924 - x]
tops = [0, 300, 600, len(whole) - 597]
looks = [whole[t:t + 597] for t in tops]
assert [inventory.shift(a, b, 300) for a, b in zip(looks, looks[1:])] == [300, 300, len(whole) - 1197]
long = inventory.stitch(looks + looks[-1:], 300)
assert long.shape == whole.shape and (long == whole).all()
for f in (1, 1920 / 2880):
    got = [inventory.amount(c) for c in inventory.cards(cv2.resize(long, None, fx=f, fy=f, interpolation=cv2.INTER_AREA))]
    assert got == want, (f, got)
assert inventory.cards(np.zeros((597, 924, 3), np.uint8)) == [] == inventory.read(np.zeros((597, 924, 3), np.uint8))

# --- the list in a picture of the game
game = np.full((1800, 2880, 3), 30, np.uint8)
game[648:1245, 684:1608] = whole[:597]
assert inventory.find_list(game) == (693, 658, 152.5)
assert (inventory.view(game, (693, 658, 152.5))[1:590, 1:] == whole[:589, 1:]).all()
assert inventory.find_list(np.zeros((1800, 2880, 3), np.uint8)) is None

# --- names as the OCR gives them
for text, name in (("Tiny Essence", "Tiny Essence"), ("LuckRotion II", "Luck Potion II"), ("Fichilliumorite", "Fichilliumorite"), ("Tin", "Tin"), ("Gold", "Gold"), ("Drain Edge Ill", "Drain Edge III"), ("zzzzzz", None)):
    assert inventory.item_name(text) == name, (text, inventory.item_name(text))

pic = os.path.join(HERE, "research", "stash", "stash_2880.png")
if os.path.exists(pic):
    got = dict(map(tuple, inventory.read(cv2.imread(pic))))
    assert len(got) == 78 and got["Anti Matter"] == 13 and got["Drain Edge III"] == 9 and got["Medium Essence"] == 140626 and got["Supermassive Black Hole"] == 76, got
    assert got["Singularity"] == 152 and got["Fichilliumorite"] == 154 and got["Portal"] == 1 and got["Weapon Mold"] == 3615, got
print("all good")
