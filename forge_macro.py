"""
Forge mining macro - screen reading + simulated keyboard/mouse only.

Loop:  look for a rock on screen -> turn camera toward it -> walk up -> mine it
       -> when the "stash full" notification shows -> run the sell sequence -> repeat.

Hotkeys (change in config.json):  F6 = start / pause,  F8 = quit.
Run with  --test  to only show what the detector sees (writes debug.png), no inputs sent.
"""
import ctypes
import glob
import json
import math
import os
import sys
import threading
import time
import wave

import cv2
import keyboard
import mss
import numpy as np
import pydirectinput

try:  # make screen pixels and mouse pixels the same on scaled (125%, 150%) displays
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

pydirectinput.PAUSE = 0.0
pydirectinput.FAILSAFE = True  # slam the mouse into the top-left corner to abort

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "config.json"), encoding="utf-8") as f:
    CFG = json.load(f)


# --------------------------------------------------------------------------- control
class Paused(Exception):
    pass


class Ctl:
    running = False
    quit = False
    resume_at = 0.0
    equipped = CFG["mining"].get("start_equipped", True)  # pickaxe already in hand at start
    shiftlock = CFG["camera"]["shift_lock"]  # assumed state when you press start


def set_shiftlock(on):
    """Toggle shift lock to the wanted state with its key (Ctrl by default)."""
    if Ctl.shiftlock != on:
        press(CFG["camera"]["shift_lock_key"])
        Ctl.shiftlock = on
        time.sleep(0.3)


def toggle():
    Ctl.running = not Ctl.running
    if Ctl.running:
        Ctl.resume_at = time.time() + 2.0
        print("[macro] RUNNING in 2s - click into Roblox now")
    else:
        print("[macro] PAUSED")


def quit_macro():
    Ctl.quit = True
    Ctl.running = False
    print("[macro] quitting")


def bind_key(key, fn):
    """Run fn when `key` is pressed, even while the macro is holding other keys (W/A/S/D...).
    keyboard.add_hotkey would ignore F6 while W is held, since 'F6+W' isn't 'F6'."""
    last = [0.0]

    def handler(_event):
        if time.time() - last[0] > 0.4:  # ignore key-repeat while the key is held down
            last[0] = time.time()
            fn()
    keyboard.on_press_key(key, handler)


def log(msg):
    if CFG.get("verbose", True):
        print(time.strftime("%H:%M:%S ") + msg)


def wait(seconds):
    """Sleep that aborts immediately when the macro is paused."""
    end = time.time() + seconds
    while True:
        if not Ctl.running:
            raise Paused
        left = end - time.time()
        if left <= 0:
            return
        time.sleep(min(0.03, left))


# --------------------------------------------------------------------------- input
HELD_KEYS, HELD_BUTTONS = set(), set()


def key_down(k):
    if k not in HELD_KEYS:
        pydirectinput.keyDown(k)
        HELD_KEYS.add(k)


def key_up(k):
    if k in HELD_KEYS:
        pydirectinput.keyUp(k)
        HELD_KEYS.discard(k)


def press(k):
    pydirectinput.press(k)


def mouse_down(b="left"):
    pydirectinput.mouseDown(button=b)
    HELD_BUTTONS.add(b)


def mouse_up(b="left"):
    pydirectinput.mouseUp(button=b)
    HELD_BUTTONS.discard(b)


def release_all():
    for k in list(HELD_KEYS):
        key_up(k)
    for b in list(HELD_BUTTONS):
        mouse_up(b)


def turn(px):
    """Rotate the Roblox camera horizontally by dragging the mouse (positive = right)."""
    px = int(px)
    if abs(px) < 2:
        return
    C = CFG["camera"]
    btn = None if Ctl.shiftlock else C["drag_button"]  # shift lock: plain mouse movement turns
    if btn:
        mouse_down(btn)
        time.sleep(0.03)
    step = C["max_step_px"]
    while px:
        d = max(-step, min(step, px))
        pydirectinput.moveRel(d, 0, relative=True)
        px -= d
        time.sleep(0.01)
    if btn:
        time.sleep(0.03)
        mouse_up(btn)


# --------------------------------------------------------------------------- vision
def roblox_window():
    """Where the game is drawn: the inside of the Roblox window (no title bar or borders) as
    (left, top, width, height) in screen pixels - or None if Roblox isn't the window in front.
    In full screen that's the whole monitor."""
    try:
        from ctypes import wintypes
        u = ctypes.windll.user32
        hwnd = u.GetForegroundWindow()
        buf = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(hwnd, buf, 256)
        if "roblox" not in buf.value.lower() or u.IsIconic(hwnd):
            return None
        rect = wintypes.RECT()
        if not u.GetClientRect(hwnd, ctypes.byref(rect)):
            return None
        pt = wintypes.POINT(0, 0)
        if not u.ClientToScreen(hwnd, ctypes.byref(pt)):
            return None
        w, h = rect.right - rect.left, rect.bottom - rect.top
        if w < 400 or h < 300:  # a tiny window can't be played (or isn't the game)
            return None
        return int(pt.x), int(pt.y), int(w), int(h)
    except Exception:
        return None


class Screen:
    """Takes the screenshots and turns positions in them into mouse positions. Looks only at the
    Roblox window's game area, so the game doesn't have to be full screen (set
    "follow_roblox_window": false in config.json to always use the whole monitor)."""

    def __init__(self):
        self.sct = (getattr(mss, "MSS", None) or mss.mss)()
        self.monitor = self.sct.monitors[CFG["monitor"]]
        self.mon = dict(self.monitor)
        self.w, self.h = self.mon["width"], self.mon["height"]
        self.follow = CFG.get("follow_roblox_window", True)
        self.told = False
        self.update_area()

    def update_area(self):
        """Follow the Roblox window (it may be moved or resized while running)."""
        area = roblox_window() if self.follow else None
        if area is None:
            return  # Roblox isn't in front: keep the last area (nothing is looked at meanwhile)
        mon = {"left": area[0], "top": area[1], "width": area[2], "height": area[3]}
        if mon == self.mon and self.told:
            return
        resized = (mon["width"], mon["height"]) != (self.w, self.h)
        self.mon = mon
        self.w, self.h = mon["width"], mon["height"]
        full = all(mon[k] == self.monitor[k] for k in ("left", "top", "width", "height"))
        print(f"[screen] watching the Roblox window: {self.w}x{self.h}"
              + (" (full screen)" if full else f" at ({mon['left']}, {mon['top']}) - not full screen"))
        self.told = True
        if resized:  # the game draws its menus to fit the window
            MENU["sizes"] = _menu_sizes(self.w, self.h)
            MENU["ref"] = _is_ref_screen(self.w, self.h)

    def grab_color(self):
        self.update_area()
        return cv2.cvtColor(np.array(self.sct.grab(self.mon)), cv2.COLOR_BGRA2BGR)

    def grab(self):
        global LAST_FRAME
        self.update_area()
        img = np.array(self.sct.grab(self.mon))
        LAST_FRAME = img  # colour copy for the HP-bar check
        return cv2.cvtColor(img, cv2.COLOR_BGRA2GRAY)

    def to_abs(self, x, y):
        """A point in the screenshot -> where to put the mouse."""
        return int(self.mon["left"] + x), int(self.mon["top"] + y)


def load_templates(pattern):
    out = []
    for p in sorted(glob.glob(os.path.join(HERE, pattern))):
        img = cv2.imread(p, cv2.IMREAD_GRAYSCALE)
        if img is None:
            print(f"[warn] could not read template {p}")
            continue
        out.append((os.path.basename(p), img))
    return out


def bright_only(img, level):
    """Keep only bright pixels (e.g. white nameplate text) so the background behind them doesn't matter."""
    return cv2.GaussianBlur((img > level).astype(np.float32), (3, 3), 0)


LAST_FRAME = None  # last screenshot in colour (BGRA), set by Screen.grab


def has_hp_bar(c):
    """True if there is a red HP bar just under the matched name text - every real rock
    nameplate has one; HUD text, chat and other windows don't."""
    img = LAST_FRAME
    if img is None:
        return True
    # the bar empties from the right as the rock loses HP: look only at its left end (under the
    # start of the name), which stays red until the rock is nearly broken
    x0, x1 = int(c["x"] - 0.42 * c["w"]), int(c["x"] - 0.12 * c["w"])
    y0, y1 = int(c["y"] + 0.1 * c["h"]), int(c["y"] + 0.8 * c["h"]) + 1
    patch = img[max(0, y0):y1, max(0, x0):x1, :3].astype(np.int16)
    if patch.size == 0:
        return False
    b, g, r = patch[..., 0], patch[..., 1], patch[..., 2]
    # the bar is a pinkish red (green ~= blue); orange/yellow rocks have green >> blue
    red = (r - np.maximum(g, b) > CFG["rocks"].get("bar_redness", 35)) & (r > 100) & (np.abs(g - b) < 25)
    rows = red.mean(axis=1) > 0.8  # rows that are a solid red line (red text is patchier)
    if not rows.any():
        return False
    # the bar is a thin line - a thick red block (e.g. a red accessory) is not a nameplate
    longest = run = 0
    for v in rows:
        run = run + 1 if v else 0
        longest = max(longest, run)
    return longest <= max(2, 0.4 * c["h"])


def bar_fill(c):
    """How full the rock's HP bar is (0-1), measured along the bar under its nameplate.
    The bar starts under the name and is about 2.1 name-widths long."""
    img = LAST_FRAME
    if img is None or "plate_x" not in c:
        return None
    w, h = c["w"], c["h"]
    x0 = int(c["plate_x"] - 0.45 * w)
    x1 = int(x0 + 2.1 * w)
    y0, y1 = int(c["plate_y"] + 0.1 * h), int(c["plate_y"] + 0.8 * h) + 1
    patch = img[max(0, y0):y1, max(0, x0):x1, :3].astype(np.int16)
    if patch.size == 0:
        return None
    b, g, r = patch[..., 0], patch[..., 1], patch[..., 2]
    red = (r - np.maximum(g, b) > CFG["rocks"].get("bar_redness", 35)) & (r > 100) & (np.abs(g - b) < 25)
    return float(red.mean(axis=1).max())  # fill of the reddest row = the bar


def outside_player(c):
    """Ignore matches on your own character (always at the same spot with shift lock)."""
    box = CFG["rocks"].get("ignore_region")
    if not box or LAST_FRAME is None:
        return True
    H, W = LAST_FRAME.shape[:2]
    return not (box[0] * W <= c["x"] <= box[2] * W and box[1] * H <= c["y"] <= box[3] * H)


def is_nameplate(c):
    return outside_player(c) and has_hp_bar(c)


# --- other screen sizes: the menu pictures in templates/ were taken on this screen. On a
# different screen the game draws its menus bigger or smaller, so the pictures are also tried
# resized to the new screen's height and width. The first size that matches is kept for the rest
# of the run. On the screen they were taken on, nothing changes.
MADE_ON_SCREEN = CFG.get("made_on_screen", [2880, 1800])


def _screen_size():
    area = roblox_window() if CFG.get("follow_roblox_window", True) else None
    if area:
        return area[2], area[3]
    try:
        with (getattr(mss, "MSS", None) or mss.mss)() as sct:
            m = sct.monitors[CFG["monitor"]]
            return m["width"], m["height"]
    except Exception:
        return tuple(MADE_ON_SCREEN)


def _menu_sizes(w, h):
    sizes = [1.0]
    for r in (h / MADE_ON_SCREEN[1], w / MADE_ON_SCREEN[0]):
        if all(abs(r - s) > 0.03 * s for s in sizes):
            sizes.insert(0, r)
    return sizes


def _is_ref_screen(w, h):
    """Is this the screen size the pictures were taken on? There, menus match at their own size."""
    return abs(w / MADE_ON_SCREEN[0] - 1) <= 0.03 and abs(h / MADE_ON_SCREEN[1] - 1) <= 0.03


MENU = {"sizes": _menu_sizes(*_screen_size()), "ref": _is_ref_screen(*_screen_size())}  # menu size vs the pictures
# On another screen, when a menu button isn't found at the menus' size, try this wide range too:
# the game doesn't shrink every button alike. On a tester's 1920x991 window the Stash tab showed
# at 0.75x the picture, SELL at 0.81x and the X at 0.63x. Once the tab had set the size, SELL
# was just outside every size tried, and selling never got past it.
# (it needs a surer match: on their mining frames, with no menu open, the Sell button's picture
# scored 0.78 at 0.42x; the real buttons scored 0.87-0.96)
WIDE_MENU_SCALES = [round(0.45 * 1.03 ** i, 3) for i in range(38)]  # 0.45 - 1.35, 3% apart
WIDE_MENU_MIN_SCORE = 0.82


def match(gray, templates, region, threshold, scales, report=None, ds=None, bright=None,
          accept=None, peaks=1, return_all=False, menu=False):
    """Best match of any template inside region (fractions x0,y0,x1,y1 of the screen).
    Returns {score, name, x, y, w, h} in screen pixels, or None.
    If report is a dict, it is filled with each template's best (score, scale), even below threshold.
    bright: if set, match only pixels brighter than this (0-255).
    accept: optional check each candidate must pass; peaks: candidates kept per template size.
    menu: the templates are pictures of the game's menus (see MENU above)."""
    if not templates:
        return None
    sizes = MENU["sizes"] if menu else [1.0]
    tries = [s * m for m in sizes for s in scales]
    H, W = gray.shape
    x0, y0 = int(region[0] * W), int(region[1] * H)
    x1, y1 = int(region[2] * W), int(region[3] * H)
    ds = CFG["detect_scale"] if ds is None else ds
    roi = gray[y0:y1, x0:x1]
    if ds != 1:
        roi = cv2.resize(roi, None, fx=ds, fy=ds, interpolation=cv2.INTER_AREA)
    if bright:
        roi = bright_only(roi, bright)
    cands = []
    for name, t in templates:
        for s in tries:
            f = s * ds
            tw, th = int(t.shape[1] * f), int(t.shape[0] * f)
            if tw < 6 or th < 6 or tw > roi.shape[1] or th > roi.shape[0]:
                continue
            ts = cv2.resize(t, (tw, th), interpolation=cv2.INTER_AREA)
            if bright:
                ts = bright_only(ts, bright)
            res = cv2.matchTemplate(roi, ts, cv2.TM_CCOEFF_NORMED)
            for k in range(peaks):
                _, score, _, loc = cv2.minMaxLoc(res)
                if k == 0 and report is not None and score > report.get(name, (-1, 0))[0]:
                    report[name] = (score, s)
                if score < threshold:
                    break
                cands.append({
                    "score": score, "name": name,
                    "x": x0 + (loc[0] + tw / 2) / ds, "y": y0 + (loc[1] + th / 2) / ds,
                    "w": tw / ds, "h": th / ds, "tpl_w": t.shape[1],
                })
                # blank out this spot so the next peak is somewhere else
                res[max(0, loc[1] - th):loc[1] + th, max(0, loc[0] - tw):loc[0] + tw] = -1
    cands.sort(key=lambda c: -c["score"])
    if return_all:
        kept = []
        for c in cands:  # best first; skip overlapping duplicates of an already kept match
            if any(abs(c["x"] - k["x"]) < k["w"] and abs(c["y"] - k["y"]) < 2 * k["h"] for k in kept):
                continue
            if accept is None or accept(c):
                kept.append(c)
        return kept
    for c in cands:
        if accept is None or accept(c):
            if len(sizes) > 1:  # found the menus' size on this screen: only use that from now on
                # (the size it was really found at, as some pictures are also tried a bit bigger
                # and smaller)
                size = min(sizes, key=lambda z: abs(z - c["w"] / c["tpl_w"]))
                MENU["sizes"] = [size]
                print(f"[screen] the game's menus are {size:.2f}x the size of the pictures "
                      f"on this screen - using that size from now on")
            return c
    if menu and not MENU.get("ref", True) and not return_all:
        # another screen and nothing at the menus' size: once more over a wide range of sizes
        # (not changing the size kept for the other menus)
        return match(gray, templates, region, max(threshold, WIDE_MENU_MIN_SCORE), WIDE_MENU_SCALES, report, ds, bright,
                     accept, peaks, return_all, menu=False)
    return None


ROCKS = load_templates(CFG["rocks"]["templates"])
STASH = load_templates(CFG["stash_full"]["templates"])


def find_rocks(gray, report=None, region=None):
    """Every rock nameplate on screen (name text with an HP bar under it). Each result has
    plate_x/plate_y (the name) and x/y (estimated rock position below it).
    region: only look inside this part of the screen (much faster)."""
    R = CFG["rocks"]
    found = match(gray, ROCKS, region or R["search_region"], R["threshold"], R["scales"], report,
                  R.get("detect_scale"), R.get("bright_text"), accept=is_nameplate, peaks=3,
                  return_all=True) or []
    for r in found:
        r["plate_x"], r["plate_y"] = r["x"], r["y"]
        r["y"] += R["rock_offset_frac"] * r["w"]
        r["x"] += R.get("rock_offset_x_frac", 0) * r["w"]
    return found


def mine_spot(shape):
    """Where the nameplate of the rock you're mining sits on screen: just above your character
    (measured from your recording)."""
    H, W = shape[:2]
    R = CFG["rocks"]
    return R["player_x"] * W, R["mine_plate_y"] * H


def same_rock(r, ref, max_dx, max_dy):
    """Is nameplate r the tracked one? Close to where we expect it AND about the same size
    (neighbouring rocks are often near each other on screen, but at a different distance)."""
    if abs(r["plate_x"] - ref["plate_x"]) > max_dx or abs(r["plate_y"] - ref["plate_y"]) > max_dy:
        return False
    return 0.75 < r["w"] / ref["w"] < 1.33


def find_rock(gray, report=None, near=None):
    """The rock to go for: the one tracked so far (near = its last nameplate, a rock dict), or
    else the nameplate closest to where a rock you're mining would be, i.e. the nearest rock."""
    H, W = gray.shape
    R = CFG["rocks"]
    region = None
    if near:  # tracking: only scan a small window around where the nameplate should be
        jx, jy = R["track_jump"], R["track_jump_y"]
        region = [max(0.0, near["plate_x"] / W - jx), max(0.0, near["plate_y"] / H - jy),
                  min(1.0, near["plate_x"] / W + jx), min(1.0, near["plate_y"] / H + jy)]
    rocks = find_rocks(gray, report, region)
    if not rocks:
        return None
    if near:
        mine = [r for r in rocks if same_rock(r, near, R["track_jump"] * W, R["track_jump_y"] * H)]
        if not mine:
            return None  # only other rocks in view - the tracked one is gone
        return min(mine, key=lambda r: math.hypot(r["plate_x"] - near["plate_x"],
                                                  r["plate_y"] - near["plate_y"]))
    sx, sy = mine_spot(gray.shape)
    return min(rocks, key=lambda r: math.hypot(r["plate_x"] - sx, r["plate_y"] - sy))


def stash_full(gray):
    S = CFG["stash_full"]
    return match(gray, STASH, S["region"], S["threshold"], S["scales"], menu=True) is not None


def template_finder(step):
    """Detector for a sell-sequence step that names its own templates."""
    tpls = load_templates(step["templates"])
    if not tpls:
        print(f"[warn] no templates match {step['templates']}")
    region = step.get("region", [0, 0, 1, 1])
    thr = step.get("threshold", 0.75)
    scales = step.get("scales", [0.5, 0.7, 1.0, 1.4])
    return lambda gray: match(gray, tpls, region, thr, scales, menu=True)


# --------------------------------------------------------------------------- audio
SOUND_PROFILE = os.path.join(HERE, "sound_profile.npz")
LISTENER = None  # HitListener while farming, if a sound profile exists
TURN_RATIO = None  # learned screen px per mouse px while walking to rocks
SR, HOP = 48000, 1024  # sample rate, samples per analysis step (~21 ms)
_FREQS = np.fft.rfftfreq(2 * HOP, 1 / SR)
_WINDOW = np.hanning(2 * HOP)
HIT_GAP_S = 0.15  # two clinks closer than this count as one


def clink_level(frame):
    """Loudness of the high-pitched part of the sound (3-13 kHz by default). A pickaxe
    clinking on a rock is ~15x louder there than a swing at air (measured on your recording)."""
    lo, hi = CFG["sound"]["band_hz"]
    spec = np.abs(np.fft.rfft(frame * _WINDOW)) ** 2
    return float(np.log10(spec[(_FREQS >= lo) & (_FREQS < hi)].sum() + 1e-10))


def clink_levels(samples):
    return np.array([clink_level(samples[i:i + 2 * HOP])
                     for i in range(0, len(samples) - 2 * HOP, HOP)])


def hit_times(levels, threshold):
    """Times (s) where the clink level jumps above threshold, one per clink."""
    out, last = [], -1.0
    for i in range(1, len(levels)):
        t = i * HOP / SR
        if levels[i] > threshold >= levels[i - 1] and t - last > HIT_GAP_S:
            out.append(t)
            last = t
    return out


class HitListener(threading.Thread):
    """Listens to the game's sound output (speaker loopback, no microphone) and counts
    pickaxe clinks: high-pitched sound louder than the learned threshold."""

    def __init__(self, profile=None):
        super().__init__(daemon=True)
        self.threshold = float(profile["threshold"]) if profile is not None else None
        self.last_hit = 0.0
        self.hits = 0
        self.raw = None  # list -> keep raw audio (for a .wav while learning)
        self.error = None
        self.stop_flag = False
        self.ready = threading.Event()

    def run(self):
        try:
            import soundcard as sc
            import warnings
            # Windows reports a tiny audio gap now and then (busy CPU); harmless - don't print it
            warnings.filterwarnings("ignore", message="data discontinuity in recording")
            spk = sc.default_speaker()
            mic = sc.get_microphone(id=str(spk.name), include_loopback=True)
            prev = np.zeros(HOP, np.float32)
            was_above = False
            with mic.recorder(samplerate=SR, channels=2, blocksize=HOP) as rec:
                self.ready.set()
                while not self.stop_flag:
                    block = rec.record(numframes=HOP).mean(axis=1).astype(np.float32)
                    if self.raw is not None:
                        self.raw.append(block)
                    level = clink_level(np.concatenate([prev, block]))
                    prev = block
                    if self.threshold is None:
                        continue
                    above = level > self.threshold
                    now = time.time()
                    if above and not was_above and now - self.last_hit > HIT_GAP_S:
                        self.last_hit = now
                        self.hits += 1
                    was_above = above
        except Exception as ex:  # no audio device, package missing, ...
            self.error = ex
            self.ready.set()


def load_sound_profile():
    if not os.path.exists(SOUND_PROFILE):
        return None
    d = np.load(SOUND_PROFILE)
    return {k: d[k] for k in d.files}


def start_listener():
    prof = load_sound_profile()
    if prof is None:
        print("[sound] no sound_profile.npz - mining uses the HP bar instead "
              "(run: python forge_macro.py --learn-sound)")
        return None
    lis = HitListener(prof)
    lis.start()
    lis.ready.wait(5)
    if lis.error:
        print(f"[sound] can't listen to game audio ({lis.error}) - using the HP bar instead")
        return None
    print("[sound] listening for pickaxe hits")
    return lis


def save_wav(path, blocks):
    data = np.concatenate(blocks) if blocks else np.zeros(1, np.float32)
    pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def learn_sound():
    """Learn what a pickaxe hitting a rock sounds like, compared to swinging at nothing."""
    secs = CFG["sound"]["learn_s"]
    lis = HitListener()
    lis.start()
    lis.ready.wait(5)
    if lis.error:
        print(f"[sound] can't listen to game audio: {lis.error}")
        return
    go = threading.Event()
    bind_key("f7", go.set)
    Ctl.running = True
    sets = {}  # raw audio per recording
    for key, where in (("miss", "AWAY from any rock (swinging at air)"),
                       ("hit", "RIGHT NEXT to a rock, close enough to mine it")):
        go.clear()
        print(f"\n[sound] Stand {where}. Click into Roblox and press F7.")
        go.wait()
        time.sleep(0.5)
        lis.raw = []
        print(f"[sound] recording {secs}s while swinging...")
        mouse_down("left")
        time.sleep(secs)
        mouse_up("left")
        sets[key] = np.concatenate(lis.raw)
        save_wav(os.path.join(HERE, f"learn_{key}.wav"), lis.raw)
        lis.raw = None
        print(f"[sound] saved learn_{key}.wav")
    lis.stop_flag = True
    make_sound_profile(sets["miss"], sets["hit"])


def load_wav(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767


def make_sound_profile(miss, hit):
    """Pick the clink threshold: above the loudest sound of swinging at air, below the
    typical clink when mining. Saves sound_profile.npz."""
    lm, lh = clink_levels(miss), clink_levels(hit)
    loudest_miss = float(lm.max())
    peaks = [lh[i] for i in range(1, len(lh) - 1)
             if lh[i] >= lh[i - 1] and lh[i] >= lh[i + 1] and lh[i] > loudest_miss]
    if len(peaks) < 2:
        print("[sound] no clinks louder than swinging at air - were you close enough to hit the "
              "rock? Turn Roblox music off / volume up and run --learn-sound again.")
        return False
    typical_clink = float(np.median(peaks))
    threshold = (loudest_miss + typical_clink) / 2
    secs_m, secs_h = len(miss) / SR, len(hit) / SR
    th, tm = hit_times(lh, threshold), hit_times(lm, threshold)
    np.savez(SOUND_PROFILE, threshold=np.float64(threshold))
    gaps = np.diff(th) if len(th) > 1 else np.array([0.0])
    print(f"\n[sound] saved sound_profile.npz (clink threshold {threshold:.2f}; air swings peak at "
          f"{loudest_miss:.2f}, clinks at {typical_clink:.2f})")
    print(f"[sound] next to the rock: {len(th) / secs_h:.1f} clinks per second, longest gap "
          f"{gaps.max():.2f}s")
    print(f"[sound] swinging at air:  {len(tm) / secs_m:.1f} per second (should be 0)")
    if typical_clink - loudest_miss < 0.5:
        print("[sound] WARNING: clinks are barely louder than air swings - turn Roblox music off "
              "and run --learn-sound again")
    return True


def test_sound():
    lis = start_listener()
    if not lis:
        return
    print("[sound] play normally - every detected hit prints. F8 to stop.")
    seen = 0
    while not Ctl.quit:
        if lis.hits != seen:
            seen = lis.hits
            print(f"{time.strftime('%H:%M:%S')} HIT ({seen})")
        time.sleep(0.05)


# --------------------------------------------------------------------------- behaviours
def search(scr, detect, check_full=True):
    """Spin the camera until detect() sees something. Returns 'found', 'full' or 'none'."""
    C = CFG["camera"]
    for i in range(C["search_steps"]):
        gray = scr.grab()
        if check_full and stash_full(gray):
            return "full"
        t = detect(gray)
        if t:
            log(f"[search] found {t['name']} score={t['score']:.2f} at ({t['x']:.0f},{t['y']:.0f})")
            return "found"
        log(f"[search] nothing in view ({i + 1}/{C['search_steps']}) - turning {C['search_turn_px']}px")
        turn(C["search_turn_px"])
        wait(0.4)
    return "none"


def walk_to(scr, detect, close_h, close_y, timeout, check_full=True):
    """Steer toward the detected target until it looks close.
    Returns (status, target) with status in arrived / full / lost / timeout."""
    C = CFG["camera"]
    start = time.time()
    misses, best_h, best_y, last_progress = 0, 0.0, 0.0, time.time()
    try:
        while True:
            if time.time() - start > timeout:
                return "timeout", None
            gray = scr.grab()
            if check_full and stash_full(gray):
                return "full", None
            t = detect(gray)
            if t is None:
                key_up("w")
                misses += 1
                if misses >= C["lost_after_misses"]:
                    return "lost", None
                wait(0.1)
                continue
            misses = 0
            if t["h"] >= close_h * scr.h or t["y"] >= close_y * scr.h:
                log(f"[walk] arrived: target y={t['y'] / scr.h:.2f} of screen")
                return "arrived", t
            dx = t["x"] - scr.w / 2
            if abs(dx) > C["center_tolerance_frac"] * scr.w:
                key_up("w")
                px = dx * C["turn_gain"] * C.get("turn_damping", 0.7)
                log(f"[walk] target off-centre by {dx:+.0f}px - turning {px:+.0f} mouse px")
                turn(px)
                wait(0.25)  # let the camera settle before looking again
                continue
            if "w" not in HELD_KEYS:
                log(f"[walk] centred - walking (target y={t['y'] / scr.h:.2f}, "
                    f"stop at {close_y:.2f})")
            key_down("w")
            # progress = target growing, or sliding down the screen as we get nearer
            if t["h"] > best_h * 1.05 or t["y"] > best_y + 0.01 * scr.h:
                best_h, best_y, last_progress = max(best_h, t["h"]), max(best_y, t["y"]), time.time()
            elif time.time() - last_progress > C["stuck_s"]:
                press("space")  # probably blocked by something - hop
                last_progress = time.time()
            wait(0.1)
    finally:
        key_up("w")


def approach_rock(scr):
    """Walk to the nearest rock, already swinging, so mining starts as soon as we're in range.
    Arrived = its nameplate is where it sits while you mine (just above your character, from
    your recording), or we walked past that point, or we stopped getting any closer.
    Returns (status, rock) with status in arrived / full / lost / timeout."""
    R, C = CFG["rocks"], CFG["camera"]
    sx, sy = mine_spot((scr.h, scr.w))
    start = prev_now = time.time()
    misses, best_close, walked, stuck = 0, -1.0, 0.0, 0
    last_seen = last_turn = None
    turned_recently = False
    global TURN_RATIO
    ratio = TURN_RATIO or 1 / C["turn_gain"]  # screen px per mouse px; learned as we go
    mouse_down("left")
    heard = lambda: LISTENER is not None and LISTENER.last_hit > start
    try:
        while True:
            now = time.time()
            if heard():
                # a clink means the swing just hit the rock: we're in range - stop right here
                key_up("w")
                log("[walk] heard the pickaxe hit the rock - in range, stopping")
                return "arrived", last_seen
            if now - start > R["approach_timeout_s"]:
                return "timeout", None
            gray = scr.grab()
            if stash_full(gray):
                return "full", None
            if "w" in HELD_KEYS:
                walked += now - prev_now
            prev_now = now
            if last_seen and turned_recently:
                # after a turn the rock slides sideways by an amount that depends on its
                # distance, so don't trust the prediction: scan the whole screen and take the
                # same-size nameplate nearest to where we expected it
                cands = [r for r in find_rocks(gray)
                         if same_rock(r, last_seen, 0.45 * scr.w, 0.08 * scr.h)]
                t = min(cands, key=lambda r: abs(r["plate_x"] - last_seen["plate_x"])) if cands else None
            else:
                t = find_rock(gray, near=last_seen)
            turned_recently = False
            if t is None:
                key_up("w")
                misses += 1
                if misses >= C["lost_after_misses"]:
                    return "lost", None
                wait(0.1)
                continue
            misses = 0
            last_seen = t
            plate_y = t["plate_y"] / scr.h
            dx = t["x"] - sx  # steer the rock onto your character, not the screen centre
            # Without sound, guess "in range" from where the nameplate sits. With sound, only a
            # clink counts: nameplates sit at different heights per rock type (Eclipse Rocks'
            # are higher), so their position can say "arrived" while we're still far away.
            if (LISTENER is None and plate_y >= R["mine_plate_y"] - R["arrive_margin"]
                    and abs(dx) < R["arrive_dx"] * scr.w):
                log(f"[walk] arrived: nameplate at ({t['plate_x'] / scr.w:.2f}, {plate_y:.2f})")
                return "arrived", t
            if plate_y > R["mine_plate_y"] + 0.1:
                log(f"[walk] rock is below the mining spot (nameplate y {plate_y:.2f}) - close enough")
                return "arrived", t
            # Learn how far the rock really moves per mouse pixel at this distance: the camera
            # swings around the character, so a nearby rock moves ~3x more than a far one.
            if last_turn and abs(last_turn[1]) > 20:
                seen = (last_turn[0] - dx) / last_turn[1]
                if 0.3 < seen < 4:
                    ratio = min(3.0, max(0.4, 0.5 * ratio + 0.5 * seen))
                    TURN_RATIO = ratio  # remember for the next rock
            last_turn = None
            tol = C["center_tolerance_frac"] * scr.w
            if abs(dx) > tol:
                key_up("w")
                px = dx / ratio * C.get("turn_damping", 0.7)
                px = max(-C.get("max_turn_px", 900), min(C.get("max_turn_px", 900), px))
                log(f"[walk] rock off-centre by {dx:+.0f}px - turning {px:+.0f} mouse px "
                    f"({ratio:.2f} screen px per mouse px)")
                turn(px)
                last_turn = (dx, px)
                # the turn slides the rock across the screen: look for it where it should now be
                last_seen = dict(t, plate_x=t["plate_x"] - px * ratio)
                turned_recently = True
                wait(0.25)
                continue
            # progress = nameplate sliding down the screen or getting bigger as we near it (true
            # for every rock type). Only time spent actually walking counts, not listening.
            closeness = t["plate_y"] + 3 * t["w"]
            if closeness > best_close + 0.01 * scr.h:
                best_close, walked = closeness, 0.0
            elif walked > C["stuck_s"]:
                stuck += 1
                walked = 0.0
                if stuck > 2:
                    log("[walk] can't get any closer to this rock - giving up on it")
                    return "timeout", None
                log(f"[walk] not getting closer while walking - jumping ({stuck}/2)")
                press("space")
            stop_at = R["mine_plate_y"] - R["arrive_margin"]
            if plate_y >= stop_at - R["step_zone"]:
                # nearly there: short step, stop, look again - so we can't walk past it
                key_up("w")
                log(f"[walk] step (nameplate at {t['plate_x'] / scr.w:.2f}, {plate_y:.2f}; "
                    f"stop at y {stop_at:.2f})")
                # smaller nameplate = further away = longer step (up to 2x)
                step = R["step_s"] * min(2.0, max(1.0, R["near_plate_w"] * scr.w / t["w"]))
                key_down("w"); wait(step); key_up("w")
                walked += step
                if LISTENER is not None:
                    # stand still for one full swing and listen: a clink = in range
                    until = time.time() + CFG["mining"]["swing_s"]
                    while time.time() < until and not heard():
                        wait(0.05)
                else:
                    wait(0.15)
            else:
                if "w" not in HELD_KEYS:
                    log(f"[walk] walking in, swinging (nameplate at {t['plate_x'] / scr.w:.2f}, "
                        f"{plate_y:.2f}; stop at y {stop_at:.2f})")
                key_down("w")
                wait(0.05)
    finally:
        key_up("w")
        mouse_up("left")


def mine(scr, rock):
    """Point at the rock and mine until it disappears. Returns mined / full / timeout."""
    M = CFG["mining"]
    pitch = 0
    log(f"[mine] mining {rock['name']} at ({rock['x']:.0f},{rock['y']:.0f})")
    if Ctl.shiftlock and not M.get("aim_pitch", False):
        pass  # shift lock: the swing hits what the character faces, no aiming needed
    elif Ctl.shiftlock:
        # cursor is locked to the screen centre: tilt the camera so the centre is on the rock
        pitch = int((rock["y"] - scr.h / 2) * CFG["camera"]["turn_gain"])
        if pitch:
            pydirectinput.moveRel(0, pitch, relative=True)
    else:
        pydirectinput.moveTo(*scr.to_abs(rock["x"], rock["y"]))
    start = time.time()
    last, gone = rock, 0
    next_click = next_check = 0.0
    next_report = time.time() + 5
    low_fill, last_hit, nudges = 2.0, time.time(), 0  # lowest HP bar seen, last sign of damage
    heard = False  # heard a pickaxe hit on this rock yet
    if M["mode"] == "hold":
        mouse_down("left")
    try:
        while time.time() - start < M["max_mine_s"]:
            now = time.time()
            if M["mode"] == "click" and now >= next_click:
                pydirectinput.click()
                next_click = now + M["click_interval_s"]
            if now >= next_check:
                next_check = now + M["check_interval_s"]
                gray = scr.grab()
                if stash_full(gray):
                    return "full"
                # only the rock we're mining counts - other rocks in view are ignored
                r = find_rock(gray, near=last)
                if r:
                    last, gone = r, 0
                if LISTENER:
                    # --- sound: keep mining while the pickaxe keeps clinking on the rock ---
                    if LISTENER.last_hit > last_hit:
                        if not heard:
                            log("[mine] hearing hits - mining")
                        heard, last_hit = True, LISTENER.last_hit
                    quiet = now - last_hit
                    if heard and quiet > M["no_hit_s"]:
                        if r is None:
                            log(f"[mine] hits stopped and nameplate gone - rock broken "
                                f"after {now - start:.1f}s")
                            return "mined"
                        # still there but no more clinks: we drifted out of reach
                        heard = False
                        damaged_ok = False
                    else:
                        damaged_ok = heard or quiet <= M["no_damage_s"]
                else:
                    # --- no sound profile: watch the HP bar go down ---
                    fill = bar_fill(r) if r else None
                    if fill is not None and fill < low_fill - 0.01:
                        if low_fill <= 1.0:
                            log(f"[mine] hitting it - HP bar {fill:.0%}")
                        low_fill, last_hit = fill, now
                    damaged_ok = now - last_hit <= M["no_damage_s"]
                    if r is None:
                        gone += 1
                        log(f"[mine] nameplate not seen ({gone}/{M['gone_checks']}) - still holding")
                        if gone >= M["gone_checks"]:
                            log(f"[mine] rock gone after {now - start:.1f}s")
                            return "mined"
                if not damaged_ok and r and LISTENER:
                    # no clinks but the rock is still there: we're out of reach - go back to
                    # step-and-listen walking, which only stops on a clink
                    log("[mine] no clinks but the rock is still there - walking back in")
                    return "too_far"
                if not damaged_ok and r and r["plate_y"] / scr.h < CFG["rocks"]["mine_plate_y"] - 0.08:
                    log(f"[mine] not hitting it and the rock is still far (nameplate y "
                        f"{r['plate_y'] / scr.h:.2f}) - walking back in")
                    return "too_far"
                if not damaged_ok and r:
                    # not hitting it: we're not in reach - line up and step closer
                    if nudges >= M["max_nudges"]:
                        log("[mine] still not hitting it after stepping closer - giving up on it")
                        return "unreachable"
                    nudges += 1
                    dx = r["x"] - CFG["rocks"]["player_x"] * scr.w
                    log(f"[mine] not hitting the rock - stepping closer ({nudges}/{M['max_nudges']}), "
                        f"rock off by {dx / scr.w:+.2f}")
                    if abs(dx) > 0.03 * scr.w:
                        turn(dx * CFG["camera"]["turn_gain"] * 0.4)
                        wait(0.2)
                    key_down("w"); wait(CFG["rocks"]["step_s"]); key_up("w")
                    last_hit = time.time()
                elif not damaged_ok and LISTENER and r is None:
                    gone += 1  # never heard a hit and can't see it: give it a few checks, then move on
                    if gone >= M["gone_checks"]:
                        log("[mine] no hits and no nameplate - moving on")
                        return "gave_up"
                if now >= next_report:
                    next_report = now + 5
                    log(f"[mine] still mining ({now - start:.0f}s)")
            wait(0.02)
        log(f"[mine] gave up after {M['max_mine_s']}s")
        return "timeout"
    finally:
        if M["mode"] == "hold":
            mouse_up("left")
        if pitch:  # level the camera again so distant rocks stay in view
            pydirectinput.moveRel(0, -pitch, relative=True)


def equip():
    k = CFG["mining"]["equip_key"]
    if k and not Ctl.equipped:
        press(k)
        wait(0.4)
    Ctl.equipped = True


def run_sell(scr):
    print("[macro] stash full -> selling")
    release_all()
    try:
        run_sell_steps(scr)
    finally:
        set_shiftlock(CFG["camera"]["shift_lock"])  # back to mining mode, even if a step failed


def run_sell_steps(scr):
    for step in CFG["sell_sequence"]:
        a = step["action"]
        if a == "wait":
            wait(step["seconds"])
        elif a == "press":
            press(step["key"])
            wait(step.get("after", 0.3))
        elif a == "hold":
            key_down(step["key"])
            wait(step["seconds"])
            key_up(step["key"])
        elif a == "turn":
            turn(step["pixels"])
            wait(0.2)
        elif a == "shiftlock":
            set_shiftlock(step["on"])
        elif a == "click":
            pydirectinput.click(*scr.to_abs(step["x"] * scr.w, step["y"] * scr.h))
            wait(step.get("after", 0.3))
        elif a == "reset":
            press("esc"); wait(0.5)
            press("r"); wait(0.5)
            press("enter")
            wait(step.get("respawn_s", 7))
            Ctl.equipped = False
        elif a == "click_template":
            find = template_finder(step)
            end = time.time() + step.get("timeout_s", 5)
            hit = None
            while time.time() < end and hit is None:
                hit = find(scr.grab())
                if hit is None:
                    wait(0.2)
            if hit:
                pydirectinput.click(*scr.to_abs(hit["x"], hit["y"]))
                wait(step.get("after", 0.5))
            else:
                print(f"[warn] {step['templates']} not found on screen")
                if step.get("required", False):
                    print("[warn] required step failed - aborting sell sequence")
                    break
        elif a == "walk_to_template":
            if not load_templates(step["templates"]):
                print(f"[macro] no images for {step['templates']} - skipping this waypoint")
                continue
            find = template_finder(step)
            seen = False
            for _ in range(step.get("search_rounds", 3)):
                if search(scr, find, check_full=False) == "found":
                    seen = True
                    break
                # not visible from here - walk a bit and look around again
                key_down("w"); wait(step.get("wander_s", 2.0)); key_up("w")
            if not seen:
                print(f"[warn] could not see {step['templates']} - aborting sell sequence")
                break
            status, _ = walk_to(scr, find, step.get("close_height_frac", 0.25),
                                step.get("close_y_frac", 0.8), step.get("timeout_s", 60),
                                check_full=False)
            if status != "arrived":
                print(f"[warn] walking to {step['templates']} ended with '{status}' - aborting sell")
                break
        else:
            print(f"[warn] unknown sell action '{a}'")
    print("[macro] sell sequence done")


# --------------------------------------------------------------------------- loops
def farm_loop(scr):
    R, C = CFG["rocks"], CFG["camera"]
    while not Ctl.quit:
        if not Ctl.running or time.time() < Ctl.resume_at:
            time.sleep(0.1)
            continue
        try:
            equip()
            if stash_full(scr.grab()):
                run_sell(scr)
                continue
            found = search(scr, find_rock)
            if found == "full":
                run_sell(scr)
                continue
            if found == "none":
                print("[macro] no rocks in view - wandering")
                key_down("w"); wait(R["wander_s"]); key_up("w")
                continue
            status, rock = approach_rock(scr)
            if status == "lost":
                log("[walk] lost sight of the rock - looking around again")
            elif status == "full":
                run_sell(scr)
            elif status == "arrived":
                result = mine(scr, rock)
                print(f"[macro] rock: {result}")
                if result == "full":
                    run_sell(scr)
                elif result == "unreachable":
                    turn(C["search_turn_px"])  # face away so it picks a different rock next
            elif status == "timeout":
                print("[macro] could not reach rock - looking elsewhere")
                turn(C["search_turn_px"] * 3)
        except Paused:
            pass
        except pydirectinput.FailSafeException:
            print("[macro] failsafe (mouse in corner) - paused")
            Ctl.running = False
        finally:
            release_all()


def roblox_in_front():
    """True if the window in front is Roblox (so screenshots show the game, not this terminal)."""
    try:
        u = ctypes.windll.user32
        hwnd = u.GetForegroundWindow()
        buf = ctypes.create_unicode_buffer(256)
        u.GetWindowTextW(hwnd, buf, 256)
        return "roblox" in buf.value.lower()
    except Exception:
        return True


def wait_for_roblox(timeout=20):
    print("[macro] waiting for you to click into Roblox...")
    end = time.time() + timeout
    while time.time() < end:
        if roblox_in_front():
            time.sleep(1.0)
            return True
        time.sleep(0.2)
    print("[macro] Roblox never came to the front")
    return False


def save_frame(name):
    if LAST_FRAME is not None:
        cv2.imwrite(os.path.join(HERE, name), np.ascontiguousarray(LAST_FRAME[..., :3]))


def record_loop(scr):
    """While YOU play: every second, save a screenshot and log where the nameplate is and which
    keys / mouse buttons you're holding. Sends no inputs."""
    out = os.path.join(HERE, "record")
    os.makedirs(out, exist_ok=True)
    keys = {"lmb": 0x01, "w": 0x57, "a": 0x41, "s": 0x53, "d": 0x44}
    held = lambda vk: bool(ctypes.windll.user32.GetAsyncKeyState(vk) & 0x8000)
    log_path = os.path.join(out, "log.csv")
    new = not os.path.exists(log_path)
    n = len(glob.glob(os.path.join(out, "*.jpg")))
    print(f"[record] saving to {out} while Roblox is in front - walk to rocks and mine them "
          f"like you normally do. F8 to stop.")
    with open(log_path, "a", encoding="utf-8") as lf:
        if new:
            lf.write("frame,time,held,rock,score,plate_x,plate_y,plate_w\n")
        while not Ctl.quit:
            if not roblox_in_front():
                time.sleep(0.3)
                continue
            t0 = time.time()
            gray = scr.grab()
            r = find_rock(gray)
            down = "+".join(k for k, vk in keys.items() if held(vk)) or "-"
            name = f"{n:04d}.jpg"
            small = cv2.resize(np.ascontiguousarray(LAST_FRAME[..., :3]), None, fx=0.5, fy=0.5,
                               interpolation=cv2.INTER_AREA)
            cv2.imwrite(os.path.join(out, name), small, [cv2.IMWRITE_JPEG_QUALITY, 85])
            if r:
                lf.write(f"{name},{time.strftime('%H:%M:%S')},{down},{r['name']},{r['score']:.2f},"
                         f"{r['plate_x'] / scr.w:.3f},{r['plate_y'] / scr.h:.3f},{r['w'] / scr.w:.4f}\n")
            else:
                lf.write(f"{name},{time.strftime('%H:%M:%S')},{down},,,,,\n")
            lf.flush()
            print(f"[record] {name} held={down} " + (f"{r['name']} plate y={r['plate_y'] / scr.h:.2f}"
                                                     if r else "no nameplate"))
            n += 1
            time.sleep(max(0.0, 1.0 - (time.time() - t0)))


def test_loop(scr):
    print("[test] detecting only, no inputs. Writes debug.png every second while Roblox is in front. F8 to stop.")
    while not Ctl.quit:
        if not roblox_in_front():
            time.sleep(0.5)
            continue
        gray = scr.grab()
        frame = np.ascontiguousarray(LAST_FRAME[..., :3])
        scores = {}
        rock = find_rock(gray, scores)
        full = stash_full(gray)
        print("[test] per-template best: " + "  ".join(
            f"{n}={sc:.2f}@x{s}" for n, (sc, s) in sorted(scores.items())))
        cv2.imwrite(os.path.join(HERE, "last_frame.png"), frame)
        dbg = frame.copy()
        R = CFG["rocks"]["search_region"]
        cv2.rectangle(dbg, (int(R[0] * scr.w), int(R[1] * scr.h)),
                      (int(R[2] * scr.w), int(R[3] * scr.h)), (255, 0, 0), 2)
        S = CFG["stash_full"]["region"]
        cv2.rectangle(dbg, (int(S[0] * scr.w), int(S[1] * scr.h)),
                      (int(S[2] * scr.w), int(S[3] * scr.h)), (0, 255, 255), 2)
        if rock:
            x, y, w, h = rock["x"], rock["y"], rock["w"], rock["h"]
            cv2.rectangle(dbg, (int(x - w / 2), int(y - h / 2)), (int(x + w / 2), int(y + h / 2)),
                          (0, 255, 0), 3)
            print(f"[test] rock {rock['name']} score={rock['score']:.2f} "
                  f"at ({x:.0f},{y:.0f}) size {w:.0f}x{h:.0f}  stash_full={full}")
        else:
            print(f"[test] no rock  stash_full={full}")
        cv2.imwrite(os.path.join(HERE, "debug.png"), dbg)
        time.sleep(1.0)


def calibrate(scr):
    """Measure how many screen pixels the camera moves per mouse pixel and save turn_gain."""
    print("[calibrate] Put shift lock ON, stand where a rock nameplate is in view near the middle.")
    if not wait_for_roblox():
        return
    Ctl.running = True
    probe = 40  # mouse pixels per test turn
    ratios = []
    for i, direction in enumerate((1, -1, 1, -1)):
        scores = {}
        a = find_rock(scr.grab(), scores)
        save_frame(f"calib_{i}_before.png")
        if not a:
            print("[calibrate] no rock found. Best scores: " + "  ".join(
                f"{n}={sc:.2f}" for n, (sc, _) in sorted(scores.items())))
            print(f"[calibrate] saved calib_{i}_before.png - send it to Claude to check")
            return
        turn(direction * probe)
        time.sleep(0.6)
        b = find_rock(scr.grab())
        save_frame(f"calib_{i}_after.png")
        if not b:
            print(f"[calibrate] rock lost after the test turn - saved calib_{i}_after.png")
            return
        moved = a["x"] - b["x"]  # turning right moves things left on screen
        ratio = moved / (direction * probe)
        print(f"[calibrate] turn {direction * probe:+d} mouse px -> rock moved {moved:+.0f} screen px "
              f"({ratio:.2f} screen px per mouse px)")
        if ratio > 0.2:
            ratios.append(ratio)
    if len(ratios) < 2:
        print("[calibrate] the camera barely moved. Is shift lock on? If you play without it, "
              "set camera.shift_lock to false in config.json and retry.")
        return
    ratio = sorted(ratios)[len(ratios) // 2]
    gain = round(1 / ratio, 3)
    search_px = int(0.33 * scr.w * gain)  # each search step turns about a third of a screen
    text = open(os.path.join(HERE, "config.json"), encoding="utf-8").read()
    import re
    text = re.sub(r'("turn_gain":\s*)[-\d.]+', rf"\g<1>{gain}", text)
    text = re.sub(r'("search_turn_px":\s*)[-\d.]+', rf"\g<1>{search_px}", text)
    open(os.path.join(HERE, "config.json"), "w", encoding="utf-8").write(text)
    print(f"[calibrate] saved turn_gain={gain} and search_turn_px={search_px} to config.json")


def main():
    if not ROCKS:
        sys.exit("No rock templates found. Capture some first:  python capture_template.py templates/rocks/rock1.png")
    if not STASH:
        print("[warn] no stash-full template - the macro will never sell. "
              "Capture one with: python capture_template.py templates/stash_full.png")
    hk = CFG["hotkeys"]
    bind_key(hk["quit"], quit_macro)
    scr = Screen()
    print(f"[macro] {len(ROCKS)} rock template(s), {len(STASH)} stash-full template(s), "
          f"screen {scr.w}x{scr.h}")
    if "--learn-sound" in sys.argv:
        learn_sound()
        return
    if "--sound-from-wav" in sys.argv:  # rebuild the profile from the last --learn-sound recordings
        make_sound_profile(load_wav(os.path.join(HERE, "learn_miss.wav")),
                           load_wav(os.path.join(HERE, "learn_hit.wav")))
        return
    if "--test-sound" in sys.argv:
        test_sound()
        return
    if "--record" in sys.argv:
        record_loop(scr)
        return
    if "--test" in sys.argv:
        test_loop(scr)
        return
    if "--calibrate" in sys.argv:
        calibrate(scr)
        return
    bind_key(hk["toggle"], toggle)
    print(f"[macro] press {hk['toggle'].upper()} to start/pause, {hk['quit'].upper()} to quit")
    global LISTENER
    LISTENER = start_listener()
    try:
        farm_loop(scr)
    finally:
        release_all()


if __name__ == "__main__":
    main()
