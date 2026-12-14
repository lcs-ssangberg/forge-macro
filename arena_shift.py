"""
How far has the raid arena moved on screen since a reference picture? (= how far the character drifted:
the camera follows the character, the arena's big glowing red patches stay put.)

    python arena_shift.py REF.png            grab the Roblox window now and compare it with REF.png
    python arena_shift.py REF.png CUR.png    compare two pictures
    python arena_shift.py REF.png --save OUT.png   grab now, keep the grabbed picture as OUT.png too (to look at a bad reading)
    python arena_shift.py --grab OUT.png     only save the Roblox window as OUT.png

Prints:  dx dy response   (px of the full-size picture; response 0..1 = how sure: below ~0.4 don't trust it).
dx, dy say how far the arena's content moved from REF to CUR. Reads the screen only.
"""
import sys

import cv2
import numpy as np

import capture_shot  # (its roblox_area(); importing it does nothing else)


def grab():
    import mss
    with mss.mss() as sct:
        area = capture_shot.roblox_area()
        box = ({"left": area[0], "top": area[1], "width": area[2], "height": area[3]}
               if area else sct.monitors[1])
        return cv2.cvtColor(np.array(sct.grab(box)), cv2.COLOR_BGRA2BGR)


def prep(im):
    """The glowing red floor patches as a small picture, the HUD blanked out (it doesn't move with the arena)."""
    b, g, r = cv2.split(im)
    red = np.clip(r.astype(np.int16) - g.astype(np.int16) - b.astype(np.int16) // 2, 0, 255).astype(np.uint8)
    H, W = red.shape
    small = cv2.resize(red, (720, 450), interpolation=cv2.INTER_AREA).astype(np.float32)
    mean = float(small.mean())
    small[:70, :] = mean        # top bar (boss bars, banners)
    small[375:, :] = mean       # hotbar, skills
    small[:, 595:] = mean       # player list
    small[40:150, :150] = mean  # quests
    small[238 - 40:238 + 40, 360 - 40:360 + 40] = mean   # the character and its own glow/enemies right on it do not move with the arena
    return small, W / 720.0


def shift(ref, cur):
    a, scale = prep(ref)
    b, _ = prep(cur)
    win = cv2.createHanningWindow((a.shape[1], a.shape[0]), cv2.CV_32F)
    (dx, dy), resp = cv2.phaseCorrelate(a, b, win)
    return dx * scale, dy * scale, float(resp)


def main():
    if len(sys.argv) == 3 and sys.argv[1] == "--grab":
        cv2.imwrite(sys.argv[2], grab())
        print("saved")
        return
    save = None
    if "--save" in sys.argv:
        i = sys.argv.index("--save")
        save = sys.argv[i + 1]
        del sys.argv[i:i + 2]
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    ref = cv2.imread(sys.argv[1])
    cur = cv2.imread(sys.argv[2]) if len(sys.argv) == 3 else grab()
    if save is not None and cur is not None:
        cv2.imwrite(save, cur)
    if ref is None or cur is None or ref.mean() < 12 or cur.mean() < 12:   # (a black picture: the screen blacks out for a moment when a wave changes)
        print("0 0 0")
        return
    dx, dy, resp = shift(ref, cur)
    print(f"{dx:.1f} {dy:.1f} {resp:.2f}")


if __name__ == "__main__":
    main()
