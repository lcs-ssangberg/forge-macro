"""Cut the E-prompt patch for a screen size from a real frame that shows the prompt.

    python tools/cut_e_patch.py FRAME.png [--check OTHER.png ...] [--write]

FRAME.png: a full-game screenshot (the size the macro will run at) with an "E" interaction prompt on it (e.g. at the
boss door). The 1920x1080 patch is searched at many scales to find the prompt; the patch is then cut from the frame at
its own size. --check: other screenshots of the same size: reports where the new patch (every pixel within 40, as the
macro's ImageSearch needs) also matches (it should only be real prompts). --write saves templates/e_prompt_core_<width>.png,
which raidlib.ahk's FindE uses for exactly that game width."""
import sys, os, glob
import cv2
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
ref = cv2.imread(os.path.join(ROOT, "templates", "e_prompt_core_1080.png"))  # 20 x 28, cut at 1920 wide


def main():
    args = sys.argv[1:]
    if not args:
        sys.exit(__doc__)
    frame_path = args[0]
    checks = []
    if "--check" in args:
        i = args.index("--check")
        for a in args[i + 1:]:
            if a.startswith("--"):
                break
            checks += glob.glob(a)
    im = cv2.imread(frame_path)
    if im is None:
        sys.exit("can't read " + frame_path)
    H, W = im.shape[:2]
    best = None
    for s in np.arange(0.4, 2.2, 0.02):
        w, h = int(round(ref.shape[1] * s)), int(round(ref.shape[0] * s))
        if w < 6 or h < 6 or w >= W or h >= H:
            continue
        p = cv2.resize(ref, (w, h), interpolation=cv2.INTER_AREA if s < 1 else cv2.INTER_LINEAR)
        r = cv2.matchTemplate(im, p, cv2.TM_SQDIFF_NORMED)
        mn, _, loc, _ = cv2.minMaxLoc(r)
        if best is None or mn < best[0]:
            best = (mn, s, loc, (w, h))
    mn, s, (x, y), (w, h) = best
    print(f"{frame_path}: {W}x{H}: best match at {x},{y}, scale {s:.2f} of the 1080 patch, score {mn:.4f} (lower is better)")
    patch = im[y:y + h, x:x + w].copy()
    print(f"patch {w}x{h} cut at {x},{y} (the macro looks for it in the middle of the screen: x {0.40*W:.0f}-{0.60*W:.0f}, y {0.30*H:.0f}-{0.55*H:.0f})")
    hits = []
    for f in checks:
        o = cv2.imread(f)
        if o is None or o.shape[:2] != (H, W):
            continue
        r = cv2.matchTemplate(o, patch, cv2.TM_SQDIFF)
        _, _, loc, _ = cv2.minMaxLoc(r)
        d = int(np.abs(o[loc[1]:loc[1] + h, loc[0]:loc[0] + w].astype(int) - patch.astype(int)).max())
        if d <= 40:
            hits.append((os.path.basename(f), loc))
    if checks:
        print(f"checked {len(checks)} other frames: matches within 40 at {len(hits)}: {hits}")
    if "--write" in args:
        out = os.path.join(ROOT, "templates", f"e_prompt_core_{W}.png")
        cv2.imwrite(out, patch)
        print("saved", out)


main()
