"""
Shared helpers for the Forge macro (forge_topdown.py): the hotkeys and pause/quit, keys and mouse,
screenshots of the Roblox window, finding the game's buttons by their pictures, and listening to
the game's sound.
"""
import ctypes
import glob
import json
import os
import sys
import threading
import time
import wave

import packages  # noqa: F401 - installs a missing package into this Python first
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
pydirectinput.FAILSAFE = False  # no corner emergency stop (it went off by accident); F8 quits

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


def listen_to_launcher():
    """Started from the launcher window: its Pause and Stop buttons send 'toggle' / 'quit' lines
    here (the same as pressing F6 / F8, which keep working too)."""
    def read():
        for line in sys.stdin:
            cmd = line.strip().lower()
            if cmd == "toggle":
                toggle()
            elif cmd == "quit":
                quit_macro()
        quit_macro()  # the launcher closed: stop too, never run on unwatched

    threading.Thread(target=read, daemon=True).start()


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
SENT_AT = {}  # key -> when the macro itself last pressed it (so its own presses aren't taken for yours)


def key_down(k):
    if k not in HELD_KEYS:
        SENT_AT[k] = time.time()
        pydirectinput.keyDown(k)
        HELD_KEYS.add(k)


def key_up(k):
    if k in HELD_KEYS:
        pydirectinput.keyUp(k)
        HELD_KEYS.discard(k)


def press(k):
    SENT_AT[k] = time.time()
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
        LAST_FRAME = img  # the colour picture (forge_topdown uses it)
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
# Screens narrower than 1500 px (1280x720: the inventory tab is 0.44x, the sell button smaller) need sizes below 0.45 too. NOT used on bigger screens:
# the same range widened for every screen broke the 1920x1080 sale on 2026-12-15 (the sale failed twice with the wide range, sold with the old one).
WIDE_MENU_SCALES_SMALL = [round(0.30 * 1.03 ** i, 3) for i in range(56)]  # 0.30 - 1.50
WIDE_MENU_MIN_SCORE = 0.82
# The stash-full check looks on EVERY look, and usually finds nothing: then the wide search ran
# every time - 1 s of a tester's 2.2 s look (1920x1080, 2026-12-09). So it does that at most every
# watch_wide_every_s and remembers the size it found the notice at. (On a tester's 1920x1009
# screen the notice was found at the menus' size anyway.) Not for checks that guard an action
# (disconnected, a window open): a skipped search there would read as "not there".
WATCH = {}  # watcher -> {"scale": size it was last found at, "t": when it last searched wide}


def match(gray, templates, region, threshold, scales, report=None, ds=None, bright=None,
          accept=None, peaks=1, return_all=False, menu=False, watch=None):
    """Best match of any template inside region (fractions x0,y0,x1,y1 of the screen).
    Returns {score, name, x, y, w, h} in screen pixels, or None.
    If report is a dict, it is filled with each template's best (score, scale), even below threshold.
    bright: if set, match only pixels brighter than this (0-255).
    accept: optional check each candidate must pass; peaks: candidates kept per template size.
    menu: the templates are pictures of the game's menus (see MENU above).
    watch: a name for a check made on every look (see WATCH above)."""
    if not templates:
        return None
    sizes = MENU["sizes"] if menu else [1.0]
    tries = [s * m for m in sizes for s in scales]
    w = WATCH.setdefault(watch, {"scale": None, "t": 0.0}) if watch else None
    if w and w["scale"] and all(abs(w["scale"] - s) > 0.01 for s in tries):
        tries.insert(0, w["scale"])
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
            if len(sizes) > 1 and min(abs(z - c["w"] / c["tpl_w"]) for z in sizes) <= 0.03 * c["w"] / c["tpl_w"]:
                # found the menus' size on this screen: only use that from now on (not when found
                # at a watcher's remembered size, which needn't be the menus')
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
        if w:
            if time.time() - w["t"] < CFG.get("watch_wide_every_s", 15.0):
                return None
            w["t"] = time.time()
        c = match(gray, templates, region, max(threshold, WIDE_MENU_MIN_SCORE),
                  WIDE_MENU_SCALES_SMALL if _screen_size()[0] < 1500 else WIDE_MENU_SCALES, report, ds, bright,
                  accept, peaks, return_all, menu=False)
        if c and w:
            w["scale"] = c["w"] / c["tpl_w"]  # tried first from now on
        return c
    return None


STASH = load_templates(CFG["stash_full"]["templates"])


def stash_full(gray):
    S = CFG["stash_full"]
    return match(gray, STASH, S["region"], S["threshold"], S["scales"], menu=True, watch="stash_full") is not None


def template_finder(step, watch=None):
    """Detector for a sell-sequence step that names its own templates (watch: see match)."""
    tpls = load_templates(step["templates"])
    if not tpls:
        print(f"[warn] no templates match {step['templates']}")
    region = step.get("region", [0, 0, 1, 1])
    thr = step.get("threshold", 0.75)
    scales = step.get("scales", [0.5, 0.7, 1.0, 1.4])
    return lambda gray: match(gray, tpls, region, thr, scales, menu=True, watch=watch)


# --------------------------------------------------------------------------- audio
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


def save_wav(path, blocks):
    data = np.concatenate(blocks) if blocks else np.zeros(1, np.float32)
    pcm = (np.clip(data, -1, 1) * 32767).astype(np.int16)
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def load_wav(path):
    with wave.open(path) as w:
        return np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32767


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
