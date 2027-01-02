"""Test: the card rules of the Abyss macro and finding the gate in the round picture (abyss.py). No game needed.
python tests/test_abyss.py"""
import time
import os
import sys

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import abyss as A  # noqa: E402

SWIFT, TITAN, GLIDE, GLASS, GREED = ("Swift", "common"), ("Titan", "epic"), ("Glide", "rare"), ("Glass Cannon", "cursed"), ("Greed", "cursed")
ALL, NONE = [True] * 3, [False] * 3

for text, want in (("Vital Core RARE", ("Vital Core", "rare")), ("Glass Cannon CURSED", GLASS), ("Greed CURSED", GREED), ("Tltan EPIC", TITAN)):
    assert A.card(text) == want, (text, A.card(text))

for args, want in (
        ((2, [SWIFT, GLASS, TITAN], 0, ALL), ("pick", 2)),                      # the best rarity, no reroll before floor 5
        ((4, [SWIFT, GLASS, TITAN], 0, ALL), ("pick", 2)),
        ((5, [SWIFT, GREED, TITAN], 0, ALL), ("pick", 1)),                      # Greed over everything, the second one too
        ((5, [SWIFT, GREED, TITAN], 1, ALL), ("pick", 1)),
        ((5, [SWIFT, GREED, TITAN], 2, NONE), ("pick", 2)),                     # but not a third
        ((5, [SWIFT, GLIDE, TITAN], 0, ALL), ("reroll", 0)),                    # from floor 5: every reroll there is, the worst card first
        ((5, [SWIFT, GLIDE, TITAN], 0, [False, True, True]), ("reroll", 1)),
        ((5, [SWIFT, GLIDE, TITAN], 2, ALL), ("pick", 2)),                      # two Greeds: keep them
        ((9, [SWIFT, GLIDE, TITAN], 0, NONE), ("leave",)),                      # floor 10 saves the cards
        ((9, [SWIFT, GLIDE, TITAN], 1, NONE), ("pick", 2)),
        ((19, [SWIFT, GLIDE, TITAN], 1, NONE), ("leave",)),
        ((19, [SWIFT, GLIDE, TITAN], 2, NONE), ("pick", 2)),
        ((50, [TITAN, ("Golden Tide", None), GLIDE], 2, NONE), ("pick", 1)),
        ((12, [TITAN, ("Berserker", "cursed"), GLIDE], 2, NONE), ("pick", 1)),    # Berserker only with two Greeds
        ((12, [TITAN, ("Berserker", "cursed"), GLIDE], 1, NONE), ("pick", 0)),
        ((50, [GLASS, ("Silver Moon Abyssal", None), GLIDE], 2, NONE), ("pick", 1)),    # floor 50 without Golden Tide: another special card
        ((50, [("", None)] * 3, 2, NONE), ("pick", 0)),
        ((49, [GLASS, ("Silver Moon Abyssal", None), GLIDE], 2, NONE), ("pick", 2)),
        ((3, [GLASS, GLASS, GLASS], 0, NONE), ("skip",))):                      # never another curse
    assert A.plan(*args) == want, (args, A.plan(*args))

for text, want in (("FLOOR 9 CLEARED", 9), ("FLOOR g CLEARED", 9), ("FLOOR lO", 10), ("FLOOR 10 · BOSS", 10), ("FLOOR BOSS", 0), ("FLOOR 19 CLEARED", 19), ("", 0)):
    assert A.floor_number(text) == want, text

for gate in (0, 90, 252, 315):                                                  # a cage: a bar every 12 degrees, none in the 60 of the gate, half of it in red light
    pano = np.full((300, 2400, 3), 60, np.uint8)
    for a in range(-42, 315, 12):
        if abs((a - gate + 180) % 360 - 180) > 30:
            x = round((a + 45) * 2400 / 360)
            pano[:, x - 10:x + 10] = (15, 15, 90 if a > 100 else 15)
    deg, wide = A.exit_angle(pano)
    assert abs((deg - gate + 180) % 360 - 180) < 8 and 50 < wide < 85, (gate, deg, wide)
assert A.exit_angle(np.full((300, 2400, 3), 60, np.uint8))[1] == 360            # no cage
beam = np.full((300, 2400, 3), 60, np.uint8)
beam[100:125] = (20, 30, 70)                     # the red-brown beam of the ramp map, bare floor under it
assert A.ramp(beam, 90)
beam[125:] = (20, 30, 70)                        # boards all the way down to our feet: just the cage in red light
assert not A.ramp(beam, 90)

assert [A.greed_count(*q) for q in (("Titan Greed", "+35%"), ("Titan Greed x2", ""), ("Titan Hardy +2", "-35% x4 +69%"), ("Titan +2", "x2"), ("", "+5%"))] == [1, 2, 2, 1, 0]
CURSED = [GLASS] * 3
assert [A.plan(f, c, 2, NONE, k, u) for f, c, k, u in ((34, CURSED, 3, False), (35, CURSED, 0, False), (41, CURSED, 0, True), (41, CURSED, 3, False), (42, CURSED, 1, True), (31, [TITAN] * 3, 2, True))] \
    == [("skip",), ("wait",), ("leave",), ("skip",), ("skip",), ("leave",)]
for y, close in ((90, False), (300, True)):      # a mini boss's bar at the top is no enemy close by
    bar = np.full((900, 1440, 3), 40, np.uint8)
    bar[y:y + 4, 600:760] = (100, 105, 190)
    assert A.near(bar) == close
bar = np.full((900, 1440, 3), 25, np.uint8)
assert A.boss_bars(bar) is None
bar[83:99, 446:993] = bar[133:149, 446:720] = (70, 80, 210)
assert A.boss_bars(bar) == "100% 50%", A.boss_bars(bar)
for dx, lean in ((0, 0), (80, 0.5), (-80, -0.5)):       # the ramp of the pit map in the dark, seen from in front, from the left, from the right
    im = np.full((900, 1440, 3), (45, 12, 10), np.uint8)
    cv2.fillPoly(im, [np.array([(660, 100), (740, 100), (780 + dx, 260), (620 + dx, 260)])], (28, 20, 31))
    assert abs(A.ramp_line(im)[1] - lean) < 0.05, A.ramp_line(im)
    im[20:60, 640:660] = (130, 125, 215)         # and an enemy up there, behind the floor's name
    assert A.outlines(im)[0][4] < 100
assert A.ramp_line(np.zeros((900, 1440, 3), np.uint8)) is None
T = "2:00,8:00,14:00,20:00"
assert [A.guild_in(T, m) for m in (13 * 60 + 52, 14 * 60, 14 * 60 + 1, 23 * 60)] == [8, 0, 359, 180] and A.guild_in("", 5) == 9999
assert [A.guild_clock(t, 12 * 3600 - 300) for t in ("20:00,utc 480", "7:00,utc -300", "0:00,utc 780")] == [1195, 415, 55]  # 11:55 UTC
assert A.guild_clock(T, 0) == time.localtime(0).tm_hour * 60 + time.localtime(0).tm_min
assert [A.guild_due(*q) for q in ((8, 23), (9, 23), (13, 30), (14, 30), (13, 0), (8, 0))] == [True, False, True, False, False, True]
assert [A.skips_left(t) for t in ("skip (3)", "Skip (1)", "Sure? Skip", "")] == [3, 1, 1, 0]

# other screens. Where things were on pictures of 2026-12-28 at 1920x1080 (100%), 1366x768 (150%: 2049x1152) and 2560x1600 (100%), as (x, y) in the picture
for (w, h, dpi), at, (x, y), want in (((1920, 1080, 96), A.MID, (488, 750), (651, 940)), ((1920, 1080, 96), A.TOP, (1031, 664), (1333, 797)), ((2049, 1152, 144), A.MID, (1129, 723), (1606, 965)),
                                      ((2560, 1600, 96), A.RIGHT, (1270, 63), (2333, 84)), ((2880, 1800, 144), A.RIGHT_LOW, (1135, 882), (2270, 1764)), ((1920, 1080, 96), A.WIDE, (720, 90), (960, 108))):
    A.DPI = dpi
    kx, ky, ox, oy = A.place(w, h, at)
    assert abs(x * kx + ox - want[0]) <= 4 and abs(y * ky + oy - want[1]) <= 4, (w, h, at, x * kx + ox, y * ky + oy)
    im = np.zeros((h, w, 3), np.uint8)
    im[want[1] - 4:want[1] + 4, want[0] - 4:want[0] + 4] = 255
    assert A.crop(im, x - 10, y - 10, x + 10, y + 10, at).shape == (40, 40, 3) and A.crop(im, x - 10, y - 10, x + 10, y + 10, at)[20, 20, 0] > 200
A.DPI = 144
for w, slots in ((1920, 392), (1440, 322)):      # our own health bar, wherever it is: the full one first, then half of it gone
    im, seen = np.full((w * 9 // 16, w, 3), 30, np.uint8), {}
    y = len(im) - 90
    im[y:y + 15, 500:500 + slots] = (30, 35, 150)
    im[y + 17:y + 23, 500:500 + slots] = (180, 100, 50)
    assert A.health(im, seen) == 1
    im[y:y + 15, 500 + slots // 2:500 + slots] = 20
    assert abs(A.health(im, seen) - 0.5) < 0.02
rng = np.random.default_rng(3)                   # an enemy's outline 200 px right of the middle, on any screen and with any field of view
for w, h, lens in ((2880, 1800, 643), (1920, 1080, 643), (1920, 1080, 450), (3440, 1440, 520), (1280, 1024, 643)):
    A.LENS, z = lens, h / 900 * lens / A.FOCAL
    im = np.zeros((h, w, 3), np.uint8)
    im[int(h / 2 - 60 * z):int(h / 2 + 60 * z), int(w / 2 + 180 * z):int(w / 2 + 220 * z)] = (100, 100, 240)
    (x, _, high, _, _), = A.outlines(im)
    assert abs(x - 920) < 5 and abs(high - 128) < 8, (w, h, lens, x, high)


class Camera(A.Macro):
    """A room of random patches, turned and tilted by the mouse as Roblox does it: does measure() find its sensitivity and field of view?"""
    room = cv2.resize(rng.integers(20, 200, (22, 45, 3), np.uint8), (1440, 720), interpolation=cv2.INTER_CUBIC)

    def __init__(self, each, lens, size):
        self.each, self.lens, self.size, self.yaw, self.pitch, self.look_px, self.exact, self.measured = each, lens, size, 0.0, -20.0, 0, False, False
        self.scr = type("", (), {"w": size[0], "h": size[1]})
        self.guesses = []

    def scroll_in(self):
        pass

    def mouse(self, x, y):
        self.yaw += x / self.each
        self.pitch = min(80, max(-80, self.pitch - y / self.each * 0.75))

    def grab(self):
        w, h = self.size
        x, y = np.meshgrid(np.arange(w) + 0.5 - w / 2, np.arange(h) + 0.5 - h / 2)
        f, t = self.lens * h / 900, np.radians(self.pitch)
        y, z = y * np.cos(t) - f * np.sin(t), y * np.sin(t) + f * np.cos(t)
        yaw, up = np.degrees(np.arctan2(x, z)) + self.yaw, np.degrees(np.arctan2(-y, np.hypot(x, z)))
        return cv2.remap(self.room, (yaw % 360 * 4).astype(np.float32), ((90 - up) * 4).astype(np.float32), cv2.INTER_LINEAR, borderMode=cv2.BORDER_WRAP)


A.fm.wait, A.log, A.save = lambda s: None, lambda m: None, lambda *a: None
for each, lens, size in ((4, 450, (720, 450)), (2, 643, (640, 360)), (9.5, 520, (720, 405)), (1.6, 450, (960, 540))):
    A.LENS, cam = A.FOCAL, Camera(each, lens, size)
    cam.measure(60)
    assert cam.measured and abs(cam.look_px / each - 1) < 0.015 and abs(A.LENS / lens - 1) < 0.05, (each, lens, cam.look_px, A.LENS)
    assert abs(cam.yaw) < 0.01, cam.yaw              # facing where it did
    A.LENS, cam.exact, cam.measured, cam.look_px = A.FOCAL, True, False, each * 0.93  # and going on from what the compass said
    cam.measure(60)
    assert cam.measured and abs(cam.look_px / each - 1) < 0.015 and abs(A.LENS / lens - 1) < 0.05, (each, lens, cam.look_px, A.LENS)
cam.exact = cam.measured = False
cam.guesses, cam.look_px, yaw = [], 0, cam.yaw
cam.measure(0)                                       # no time left: it fights with this PC's number and does not turn away
assert not cam.measured and cam.yaw == yaw and abs(cam.look_px - 8 * 960 / 2880) < 0.01
wide = np.zeros((900, 1440, 3), np.uint8)             # red things of a boss fight in line with the floor's number: no number, and no crash (floor 80, 2026-12-28)
for x in [705, *range(725, 910, 12)]:
    cv2.rectangle(wide, (x, 18), (x + 8, 34), (0, 0, 230), -1)
assert A.Macro.floor_now(None, wide) == 0
m = A.Macro.__new__(A.Macro)
m.seen = 0
assert [m.twice(f) for f in (75, 76, 761, 75, 76, 76)] == [False] * 5 + [True]      # floor 75 read as 76, then as 761; the last two are really 76


class Fake(A.Macro):
    """Dies on the floors of a list; again() goes to the next one."""
    def __init__(self, floors):
        self.todo, self.retries, self.dead = list(floors), 0, False
        self.floor = self.seen = self.floors = 0
        self.deaths = {}
        self.ready, self.measured = True, True

    def grab(self): return np.zeros((900, 1440, 3), np.uint8)
    def where(self, im): return "over" if self.dead else "floor"
    def floor_now(self, im): return self.todo[0]
    def left(self, im): return 9
    def bosses(self, im): return None
    def equip(self): pass
    def meet(self): return True
    def leave_cage(self): pass
    def fight(self): self.dead = True; return False
    def home(self): self.went = True

    def again(self):
        self.todo.pop(0)
        self.retries, self.dead = self.retries + 1, False
        if not self.todo:
            raise A.Paused


A.log = lambda msg: None
A.setup_macro.find_ahk = lambda: None                # never start the real raids.ahk from here: it played in the running game for 5 s (2026-12-30)
for floors, tries in (([91, 91, 93, 94, 91, 96], 4), ([81, 76, 81, 81, 79], 3), ([80, 76, 80, 80, 79, 80], None), ([84, 85, 84, 91, 85, 91, 92], None)):      # the third death on one floor above 80, whatever came between
    m = Fake(floors)
    try:
        gave_up = m.run()
    except A.Paused:
        gave_up = False
    assert (m.retries if gave_up else None) == tries, (floors, gave_up, m.retries)
for name in ("golem", "behemoth", "hellbringer"):     # the boss of a floor by its name: another one after every reset
    bar = np.zeros((1800, 2880, 3), np.uint8)
    bar[120:170, 1120:1760] = cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)), f"abyss_boss_{name}.png"))
    assert A.boss_eye(bar) is {"golem": A.golem, "behemoth": A.spikes}.get(name), name
# the compass with the player's purple aura behind it: the letters say E, a little to the left of the arrow (2026-12-30)
sky = np.zeros((900, 1440, 3), np.uint8)
sky[34:72, 560:885] = cv2.imread(os.path.join(os.path.dirname(os.path.abspath(__file__)), "abyss_compass_purple.png"))
assert abs(A.Macro.heading(None, sky) - 85) < 3 and abs(A.Macro.south_x(None, sky) - 707.5) < 2, (A.Macro.heading(None, sky), A.Macro.south_x(None, sky))
class Ramp(A.Macro):
    """leave_cage without a game: what it does with the keys."""
    def __init__(self, floor): self.floor, self.ready, self.did = floor, True, []
    def grab(self): return np.zeros((900, 1440, 3), np.uint8)
    def bosses(self, im): return None
    def panorama(self): return None
    def look(self, *a): pass
    def zoom(self, *a): pass
    def forward(self, s, jump=False): self.did.append(s)
    def tap(self, k, s=0.08): self.did.append((k, s))


kept = {n: getattr(A, n) for n in ("exit_angle", "ramp", "save", "key_down")}
A.exit_angle, A.save, A.key_down = lambda pano: (0, 60), lambda *a: None, lambda k: None
for floor, slope, did in ((89, True, [2.3, ("d", 1.0)]), (88, False, [1.2]), (77, True, [3.5])):       # above 80 halfway down the ramp, then off it to the right (the user, 2027-01-02)
    A.ramp = lambda pano, deg: slope
    m = Ramp(floor)
    m.leave_cage()
    assert m.did == did, (floor, m.did)
for n, f in kept.items():
    setattr(A, n, f)
print("abyss: all right")
