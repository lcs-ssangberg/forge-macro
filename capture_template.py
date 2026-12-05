"""
Capture a template image from your screen.

    python capture_template.py templates/rocks/rock1.png

You get 3 seconds to switch to Roblox, then a screenshot opens in a window.
Drag a box tightly around the thing (a rock, the stash-full popup, the sell button...),
press ENTER or SPACE to save, or C to cancel.
"""
import ctypes
import os
import sys
import time

import cv2
import mss
import numpy as np

try:
    ctypes.windll.shcore.SetProcessDpiAwareness(2)
except Exception:
    pass

if len(sys.argv) != 2:
    sys.exit(__doc__)

out = sys.argv[1]
for i in (3, 2, 1):
    print(f"screenshot in {i}...")
    time.sleep(1)

with mss.mss() as sct:
    img = cv2.cvtColor(np.array(sct.grab(sct.monitors[1])), cv2.COLOR_BGRA2BGR)

win = "Drag a box, ENTER to save, C to cancel"
cv2.namedWindow(win, cv2.WINDOW_NORMAL)
cv2.resizeWindow(win, img.shape[1] * 2 // 3, img.shape[0] * 2 // 3)
x, y, w, h = cv2.selectROI(win, img, showCrosshair=True)
cv2.destroyAllWindows()

if w == 0 or h == 0:
    sys.exit("cancelled")

os.makedirs(os.path.dirname(os.path.abspath(out)), exist_ok=True)
cv2.imwrite(out, img[y:y + h, x:x + w])
print(f"saved {out} ({w}x{h})")
