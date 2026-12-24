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

# the top line of the two bars on a 2880x1800 screen, and where a bar starts and ends
BANDS = (166, 264)
X0, X1 = 891, 1992
ROWS = (3, 5, 27, 29, 31)   # under the top line: above and below the health numbers, which stand on the bar


def bar_fill(im, top):
    """Followed from the bar's left end, not the last red pixel: the empty part is see-through, and the arena's red
    trees behind it were read as health (the bar jumped 43 -> 100 -> 43 %, which looked like hits, 2026-12-25)."""
    s = im.shape[1] / 2880.0
    ends = []
    for row in ROWS:
        y = int(round((top + row) * s))
        b, g, r = im[y, int(round(X0 * s)):int(round(X1 * s))].astype(np.int16).T
        xs = np.where((r > 95) & (g > 28) & (g < 150) & (b < 125) & (r - g > 45))[0]
        if len(xs) == 0 or xs[0] > 10 * s:
            continue
        holes = np.where(np.diff(xs) > 10 * s)[0]   # (the lines at each quarter are 4 px)
        end = xs[holes[0]] if len(holes) else xs[-1]
        if end >= 6 * s:
            ends.append(end)
    if len(ends) < 3:                               # no bar here
        return -1.0
    return float(min(1.0, np.median(ends) / ((X1 - X0) * s)))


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
