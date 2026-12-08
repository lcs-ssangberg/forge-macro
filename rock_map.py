"""The rock-spot map: where rocks can spawn on the rock field, measured from the seller's stall.

Rocks only ever spawn on a fixed set of spots, and nearly every spot has a rock at any moment.
While mining, every time the stall is on screen the macro logs each rock's offset from the
stall's door in that same picture ('srocks' rows in rock_map/*.csv) - no walking drift involved.
build() turns those into rock_spots.json; the macro then uses the map to:
  - work out where it is from the rocks in view (when the stall is out of view),
  - ignore 'rocks' that aren't on any spot (pillar bases, shadows),
  - remember half-mined yellow rocks by spot (doesn't drift like a screen position),
  - walk toward spots that aren't in view when nothing is.

Map units: px on a 2000-wide screen, at the zoom where the stall's roof is unit_roof_px wide
(readings within 15% count as that zoom: the roof's width varies that much with where you stand),
with the camera turned so the roof points at ref_angle degrees. Origin = the stall's door
(on the ground), x right, y down."""
import glob, json, math, os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
MAP_FILE = os.path.join(HERE, "rock_spots.json")
# shipped: a map built on one PC (14 spots, 11682 looks). The field is the same for everyone and
# map units are measured from the stall, so it fits any PC until that PC's own map is as good
STARTER_FILE = os.path.join(HERE, "rock_spots_starter.json")


def rot(v, deg):
    """Turn vectors v (n x 2, screen coords: y down) by deg degrees."""
    a = math.radians(deg)
    c, s = math.cos(a), math.sin(a)
    v = np.asarray(v, float).reshape(-1, 2)
    return np.column_stack([v[:, 0] * c - v[:, 1] * s, v[:, 0] * s + v[:, 1] * c])


def wrap180(a):
    return (a + 180.0) % 360.0 - 180.0


def read_looks(folder):
    """Every look: (us (2), ruler, angle, rocks (n x 4: x, y, area, yellow)).
    'srocks2': measured from the stall in the same picture - 2000-wide px, ruler = the roof's
    width, angle = which way the roof points. 'mrocks': placed by rocks on known spots in the
    same picture - already in map units of an earlier map, ruler/angle = that map's."""
    looks = []
    for f in sorted(glob.glob(os.path.join(folder, "2*.csv"))):
        try:
            lines = open(f, encoding="utf-8").read().splitlines()
        except OSError:
            continue
        for line in lines:
            p = line.split(",", 2)
            if len(p) < 3 or p[1] not in ("srocks2", "mrocks"):
                continue
            try:
                head, rs = p[2].split("|", 1)
                mx, my, rest = head.split(",", 2)
                size, ang = map(float, rest.split(";"))
                rocks = np.array([[float(v) for v in r.split(":")] for r in rs.split(";") if r]).reshape(-1, 4)
            except ValueError:
                continue
            if size <= 0 or ang > 360:
                continue
            looks.append((np.array([float(mx), float(my)]), size, ang, rocks, (f, p[1])))
    # The roof's width and direction measured in one picture depend a little on where we stand
    # (perspective: 100-121px and +-3 degrees in one run at one zoom), so one look's own reading
    # would bend that look. The zoom and the camera's turn stay put through a run: use the run's
    # median reading for all its looks.
    runs = {}
    for l in looks:
        runs.setdefault(l[4], []).append(l)
    out = []
    for key, ls in runs.items():
        w = float(np.median([l[1] for l in ls]))
        a0 = ls[0][2]
        a = float(np.median([a0 + wrap180(l[2] - a0) for l in ls]))
        out += [(l[0], w, a, l[3]) for l in ls]
    return out


ZOOM_TOL = 0.15  # roof readings closer than this to the map's are the same zoom (perspective)


def zoom_ratio(ruler, unit):
    """How much bigger things look than at the map's zoom - 1.0 unless clearly a different zoom."""
    r = ruler / unit
    return 1.0 if abs(r - 1.0) <= ZOOM_TOL else r


def build(folder, out=MAP_FILE, min_area=1200, radius=45, min_seen=6, min_occ=0.05, merge=110,
          view=(800, 400), log=print):
    """Make rock_spots.json from the logged looks. Returns the map (dict) or None."""
    looks = read_looks(folder)
    if len(looks) < 20:
        log(f"[map] only {len(looks)} looks with the stall in view - mine a while longer first")
        return None
    unit = float(np.median([l[1] for l in looks]))
    ref = looks[0][2]
    ref = float(np.median([ref + wrap180(l[2] - ref) for l in looks]))
    norm = []  # each look: us and its full-size rocks, in map units
    for me, ruler, ang, rocks in looks:
        k = 1.0 / zoom_ratio(ruler, unit)
        turn = wrap180(ref - ang)
        big = rocks[rocks[:, 2] * k * k >= min_area]
        norm.append((rot(me, turn)[0] * k, rot(big[:, :2], turn) * k, big[:, 3]))
    pts = np.vstack([n[1] for n in norm if len(n[1])])
    yel = np.concatenate([n[2] for n in norm if len(n[2])])
    # count sightings on a 10px grid, smooth, and take each local peak (at least `radius` apart)
    # as a spot; its sightings within radius give its exact place (fast for any amount of data)
    import cv2
    cell = 10.0
    x0, y0 = pts.min(axis=0) - 3 * radius
    gx = ((pts[:, 0] - x0) / cell).astype(int)
    gy = ((pts[:, 1] - y0) / cell).astype(int)
    grid = np.zeros((gy.max() + 4 * int(radius / cell), gx.max() + 4 * int(radius / cell)), np.float32)
    np.add.at(grid, (gy, gx), 1)
    grid = cv2.GaussianBlur(grid, (0, 0), radius / cell / 2)
    r = int(radius / cell)
    peak = (grid == cv2.dilate(grid, np.ones((2 * r + 1, 2 * r + 1), np.uint8))) & (grid > 0.05)
    spots = []
    for py, px in zip(*np.nonzero(peak)):
        c = np.array([x0 + (px + 0.5) * cell, y0 + (py + 0.5) * cell])
        for _ in range(2):
            grp = np.hypot(pts[:, 0] - c[0], pts[:, 1] - c[1]) < radius
            if not grp.any():
                break
            c = pts[grp].mean(axis=0)
        if grp.sum() >= 2:
            spots.append([c[0], c[1], int(grp.sum()), float(yel[grp].mean()),
                          float(np.hypot(*(pts[grp] - c).T).mean())])
    if not spots:
        log("[map] no spots found")
        return None
    spots = np.array(spots)
    # two peaks on one rock (a big rock's middle wanders ~100px; spots are ~200px apart): keep
    # the busier one
    order = np.argsort(-spots[:, 2])
    keep_i = []
    for i in order:
        if all(np.hypot(*(spots[i, :2] - spots[j, :2])) >= merge for j in keep_i):
            keep_i.append(i)
    spots = spots[keep_i]
    # how often is a rock there when the spot is in view (and not right under us)?
    inview = np.zeros(len(spots))
    hits = np.zeros(len(spots))
    for me, big, _ in norm:
        dx, dy = spots[:, 0] - me[0], spots[:, 1] - me[1]
        iv = (np.abs(dx) < view[0]) & (np.abs(dy) < view[1]) & (np.hypot(dx, dy) > 120)
        inview += iv
        if len(big):
            dd = np.hypot(spots[:, None, 0] - big[None, :, 0], spots[:, None, 1] - big[None, :, 1]).min(axis=1)
            hits += iv & (dd < radius)
    occ = hits / np.maximum(inview, 1)
    # (a spot the macro mines a lot is often empty: min_occ 0.4 dropped half the real spots, one
    # seen 3699 times. Phantoms - the stall, a pillar's base - are filled under 5% of the time)
    min_seen = max(min_seen, 0.003 * len(looks))
    keep = (spots[:, 2] >= min_seen) & (inview >= 5) & (occ >= min_occ)
    S = spots[keep]
    # where the map has looked, and how often (a coarse grid): only rocks in well-seen parts can
    # be judged by it - a part it has never seen may well have spots it doesn't know about
    cell = 50.0
    allme = np.array([n[0] for n in norm])
    cx0, cy0 = allme.min(axis=0) - np.array(view) - cell
    cw = int((allme[:, 0].max() + view[0] + cell - cx0) / cell) + 1
    ch = int((allme[:, 1].max() + view[1] + cell - cy0) / cell) + 1
    cov = np.zeros((ch, cw), np.int32)
    for me, _, _ in norm:
        a0, b0 = int((me[0] - view[0] - cx0) / cell), int((me[1] - view[1] - cy0) / cell)
        a1, b1 = int((me[0] + view[0] - cx0) / cell), int((me[1] + view[1] - cy0) / cell)
        cov[max(0, b0):b1 + 1, max(0, a0):a1 + 1] += 1
    # every place a full-size rock was seen a few times (spots, plus rarer ones that didn't make
    # the cut): a 'rock' is only ignored when it's far from ALL of these
    cands = spots[spots[:, 2] >= 3]
    m = {"unit_roof_px": round(unit, 2), "ref_angle": round(ref, 1), "looks": len(looks),
         "seen_rocks": [[round(float(c[0])), round(float(c[1]))] for c in cands],
         "seen": {"x0": round(float(cx0)), "y0": round(float(cy0)), "cell": cell,
                  "counts": [[int(v) for v in row] for row in np.minimum(cov, 999)]},
         "built": __import__("time").strftime("%Y-%m-%d %H:%M"),
         "spots": [{"x": round(float(s[0])), "y": round(float(s[1])), "seen": int(s[2]),
                    "filled": round(float(o), 2), "yellow": round(float(s[3]), 2), "spread": round(float(s[4]))}
                   for s, o in zip(S, occ[keep])]}
    with open(out, "w", encoding="utf-8") as f:
        json.dump(m, f, indent=1)
    log(f"[map] {len(S)} spots from {len(looks)} looks (of {len(spots)} groups); "
        f"filled {np.median(occ[keep]) if keep.any() else 0:.0%} of the time, "
        f"spread {np.median(S[:, 4]) if len(S) else 0:.0f}px - saved {out}")
    return m


def load(path=MAP_FILE, starter=STARTER_FILE):
    """This PC's map, or the starter map while this PC's has fewer spots."""
    own, start = read_map(path), read_map(starter)
    if start is not None and (own is None or len(own["xy"]) < len(start["xy"])):
        start["starter"] = True
        return start
    return own


def read_map(path):
    try:
        with open(path, encoding="utf-8") as f:
            m = json.load(f)
        m["xy"] = np.array([[s["x"], s["y"]] for s in m["spots"]], float).reshape(-1, 2)
        m["any_xy"] = np.array(m.get("seen_rocks") or m["xy"].tolist(), float).reshape(-1, 2)
        float(m["unit_roof_px"]), float(m["ref_angle"])  # (an old-format map: not used)
        return m if len(m["xy"]) >= 3 else None
    except (OSError, ValueError, KeyError):
        return None


def seen_count(m, xy):
    """How many looks had map point xy in view (0 outside the surveyed area)."""
    s = m.get("seen")
    if not s:
        return 0
    i = int((xy[1] - s["y0"]) / s["cell"])
    j = int((xy[0] - s["x0"]) / s["cell"])
    c = s["counts"]
    return c[i][j] if 0 <= i < len(c) and 0 <= j < len(c[0]) else 0


def to_screen(m, me_map, P, scale, turn):
    """Where each spot is on screen: me_map = us in map units, P = us on screen,
    scale = screen px per map unit, turn = current roof angle minus the map's (degrees)."""
    return np.asarray(P, float) + rot(m["xy"] - me_map, turn) * scale


def any_to_screen(m, me_map, P, scale, turn):
    """Like to_screen, for every place a rock has been seen a few times."""
    return np.asarray(P, float) + rot(m["any_xy"] - me_map, turn) * scale


def to_map(m, rel_screen, scale, turn):
    """Screen offsets (from us) -> map-unit offsets."""
    return rot(np.asarray(rel_screen, float) / scale, -turn)


def match(spots_scr, rocks_scr, max_shift=250.0, tol=40.0):
    """The shift (screen px) that best puts the rocks in view on spots: every (rock, spot) pair
    within max_shift proposes one; the one that lands the most rocks within tol wins (smaller
    shift on a tie), refined by the mean of its pairs. Returns (shift (2), rocks matched, of n)."""
    R = np.asarray(rocks_scr, float).reshape(-1, 2)
    S = np.asarray(spots_scr, float).reshape(-1, 2)
    if not len(R) or not len(S):
        return np.zeros(2), 0, len(R)
    cand = (S[None, :, :] - R[:, None, :]).reshape(-1, 2)
    cand = cand[np.hypot(*cand.T) <= max_shift]
    cand = np.vstack([cand, [[0.0, 0.0]]])
    q = R[None, :, :] + cand[:, None, :]
    d = np.hypot(q[..., None, 0] - S[None, None, :, 0], q[..., None, 1] - S[None, None, :, 1])
    dm, di = d.min(axis=2), d.argmin(axis=2)
    ok = dm < tol
    n = ok.sum(axis=1)
    j = int(np.lexsort((np.hypot(*cand.T), -n))[0])
    if n[j] == 0:
        return np.zeros(2), 0, len(R)
    shift = (S[di[j][ok[j]]] - R[ok[j]]).mean(axis=0)
    return shift, int(n[j]), len(R)


def nearest(spots_scr, xy):
    """(index, distance) of the spot nearest screen point xy."""
    S = np.asarray(spots_scr, float).reshape(-1, 2)
    d = np.hypot(S[:, 0] - xy[0], S[:, 1] - xy[1])
    i = int(np.argmin(d))
    return i, float(d[i])


if __name__ == "__main__":
    import sys
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.environ.get("LOCALAPPDATA", HERE), "ForgeMacro", "rock_map")
    build(folder)
