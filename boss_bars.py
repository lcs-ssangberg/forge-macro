"""
How full are the boss health bars at the top of the screen? (raid waves 8-10: one bar, wave 10 two)

    python boss_bars.py            grab the Roblox window now
    python boss_bars.py FILE.png   or read a saved picture

Prints:  p1 p2   the fill of the first and the second bar, 0..1, or -1 where there is no bar.
Measured from pixels (the bar's salmon-red fill against its dark empty part): the OCR drops digits of the
health numbers. A bar is about 1100 px wide on a 2880 px screen; one percent of health is 11 px.
Reads the screen only.
"""
import sys

import cv2
import numpy as np

# (first row, last row) of the two bars on a 2880x1800 screen, and where a bar starts and ends
BANDS = ((166, 198), (264, 298))
X0, X1 = 891, 1992


def bar_fill(im, band):
    H, W = im.shape[:2]
    s = W / 2880.0
    y0, y1 = int(band[0] * s), int(band[1] * s)
    xa, xb = int((X0 - 40) * s), int((X1 + 40) * s)
    sub = im[y0:y1, xa:xb].astype(np.int16)
    b, g, r = sub[..., 0], sub[..., 1], sub[..., 2]
    fill = (r > 140) & (g > 45) & (g < 135) & (b < 115) & (r - g > 70)
    rows = fill.sum(axis=1)
    if (rows > 12 * s).sum() < max(6, int(0.5 * (y1 - y0))):   # no bar here: too few rows with a fill
        return -1.0
    ends = []
    for y in range(fill.shape[0]):
        xs = np.where(fill[y])[0]
        if len(xs) > 12 * s:
            ends.append(xs.max() + xa)
    end = float(np.median(ends))
    return float(np.clip((end - X0 * s) / ((X1 - X0) * s), 0.0, 1.0))


def main():
    if len(sys.argv) == 2:
        im = cv2.imread(sys.argv[1])
    else:
        import mss
        import capture_shot
        with mss.mss() as sct:
            area = capture_shot.roblox_area()
            box = ({"left": area[0], "top": area[1], "width": area[2], "height": area[3]}
                   if area else sct.monitors[1])
            im = cv2.cvtColor(np.array(sct.grab(box)), cv2.COLOR_BGRA2BGR)
    if im is None:
        print("-1 -1")
        return
    print(" ".join(f"{bar_fill(im, band):.3f}" for band in BANDS))


if __name__ == "__main__":
    main()
