"""
Save one screenshot of the Roblox game area (or the whole primary monitor if Roblox isn't in front).
Used by ahk/capture.ahk:   python capture_shot.py out.png
Only reads the screen: it never touches the Roblox client, sends no keys and no clicks.
"""
import ctypes
import os
import sys
import time
from ctypes import wintypes

import cv2
import mss
import numpy as np

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass


def roblox_area():
    """(left, top, width, height) of the game area if Roblox is the window in front, else None
    (the same test as forge_macro.roblox_window, copied so this script has no side effects)."""
    u = ctypes.windll.user32
    hwnd = u.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    u.GetWindowTextW(hwnd, buf, 256)
    if "roblox" not in buf.value.lower() or u.IsIconic(hwnd):
        return None
    rect = wintypes.RECT()
    pt = wintypes.POINT(0, 0)
    if not u.GetClientRect(hwnd, ctypes.byref(rect)) or not u.ClientToScreen(hwnd, ctypes.byref(pt)):
        return None
    w, h = rect.right - rect.left, rect.bottom - rect.top
    return (int(pt.x), int(pt.y), int(w), int(h)) if w >= 400 and h >= 300 else None


def main():
    """capture_shot.py out.png                   one shot
       capture_shot.py outfolder COUNT GAP_MS    a burst: outfolder/NN_<ms since start>.png (to see an animation)"""
    if len(sys.argv) not in (2, 4):
        sys.exit(__doc__)
    burst = len(sys.argv) == 4
    out = sys.argv[1]
    os.makedirs(out if burst else os.path.dirname(os.path.abspath(out)), exist_ok=True)
    count, gap = (int(sys.argv[2]), int(sys.argv[3]) / 1000.0) if burst else (1, 0.0)
    with mss.mss() as sct:
        area = roblox_area()
        box = ({"left": area[0], "top": area[1], "width": area[2], "height": area[3]}
               if area else sct.monitors[1])
        t0 = time.time()
        for i in range(count):
            t = time.time()
            img = cv2.cvtColor(np.array(sct.grab(box)), cv2.COLOR_BGRA2BGR)
            path = (os.path.join(out, f"{i + 1:02}_{int((t - t0) * 1000):05}ms.jpg") if burst else out)
            cv2.imwrite(path, img, [cv2.IMWRITE_JPEG_QUALITY, 92] if burst else [])   # (bursts are JPEGs: 16 PNGs of 2880x1800 are ~80 MB)
            time.sleep(max(0.0, gap - (time.time() - t)))
    print(f"{out} {img.shape[1]}x{img.shape[0]} x{count} {'roblox window' if area else 'whole monitor'}")


if __name__ == "__main__":
    main()
