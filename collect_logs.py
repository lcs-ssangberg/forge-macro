"""Put everything needed to look into a problem in one zip, to send to whoever is helping you.

    python collect_logs.py      (or double-click "Collect logs.bat")

The zip goes on your Desktop (or in this folder if there's no Desktop) and holds:
- the newest logs, the newest problem screenshots and the newest debug frames;
- config.json, sell_spots.json and runs.csv from this folder;
- info.txt: your screen size, Windows display scaling, the Roblox window's size and
  which version of the macro files you have.
Not included: notify.json (your private phone-message topic) or anything else of yours."""
import ctypes
import glob
import hashlib
import os
import sys
import time
import zipfile

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(os.environ.get("LOCALAPPDATA", ""), "ForgeMacro")
NEWEST = {"logs": 5, "problems": 8, "td_frames": 10}  # how many of the newest to take
SHRINK_W = 1400  # pictures are made this wide (small enough to send in a chat)
PICS_PER_PROBLEM = 4


def add(z, path, arc):
    """Add a file; pictures are shrunk first so the zip stays small."""
    if path.lower().endswith((".jpg", ".png")):
        try:
            import cv2
            im = cv2.imread(path)
            if im is not None:
                if im.shape[1] > SHRINK_W:
                    im = cv2.resize(im, (SHRINK_W, im.shape[0] * SHRINK_W // im.shape[1]),
                                    interpolation=cv2.INTER_AREA)
                ok, buf = cv2.imencode(".jpg", im, [cv2.IMWRITE_JPEG_QUALITY, 80])
                if ok:
                    z.writestr(os.path.splitext(arc)[0] + ".jpg", buf.tobytes())
                    return
        except ImportError:
            pass
    z.write(path, arc)


def newest(path, n):
    items = glob.glob(os.path.join(path, "*"))
    return sorted(items, key=os.path.getmtime)[-n:]


def git_blob(path):
    """The file's id as git stores it, so the exact version can be looked up on GitHub."""
    try:
        with open(path, "rb") as f:
            data = f.read().replace(b"\r\n", b"\n")
    except OSError:
        return "missing"
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def screen_info():
    lines = []
    try:
        u = ctypes.windll.user32
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)  # real pixels, not scaled ones
        except (AttributeError, OSError):
            u.SetProcessDPIAware()
        lines.append(f"screen: {u.GetSystemMetrics(0)}x{u.GetSystemMetrics(1)}")
        try:
            dpi = u.GetDpiForSystem()
            lines.append(f"display scaling: {round(dpi / 96 * 100)}%")
        except AttributeError:
            pass
        found = []

        @ctypes.WINFUNCTYPE(ctypes.c_bool, ctypes.c_void_p, ctypes.c_void_p)
        def each(hwnd, _):
            buf = ctypes.create_unicode_buffer(256)
            u.GetWindowTextW(hwnd, buf, 256)
            if buf.value == "Roblox" and u.IsWindowVisible(hwnd):
                r = (ctypes.c_long * 4)()
                u.GetClientRect(hwnd, r)
                found.append(f"Roblox window: {r[2]}x{r[3]}" + (" (minimised)" if u.IsIconic(hwnd) else ""))
            return True

        u.EnumWindows(each, 0)
        lines += found or ["Roblox window: not open"]
    except (AttributeError, OSError) as ex:
        lines.append(f"(couldn't read the screen: {ex})")
    return lines


def desktop():
    try:
        buf = ctypes.create_unicode_buffer(260)
        ctypes.windll.shell32.SHGetFolderPathW(None, 0x10, None, 0, buf)  # the real Desktop (OneDrive too)
        if buf.value and os.path.isdir(buf.value):
            return buf.value
    except (AttributeError, OSError):
        pass
    return HERE


def main():
    out = os.path.join(desktop(), f"forge_logs_{time.strftime('%Y-%m-%d_%H-%M')}.zip")
    info = [f"made: {time.strftime('%Y-%m-%d %H:%M:%S')}", f"python: {sys.version.split()[0]}"]
    info += screen_info()
    for name in ("forge_topdown.py", "forge_macro.py", "update.py"):
        info.append(f"{name}: {git_blob(os.path.join(HERE, name))}")
    n = 0
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr("info.txt", "\n".join(info) + "\n")
        for name in ("config.json", "sell_spots.json", "runs.csv"):
            p = os.path.join(HERE, name)
            if os.path.isfile(p):
                z.write(p, name)
                n += 1
        for folder, count in NEWEST.items():
            for item in newest(os.path.join(DATA, folder), count):
                files = [item] if os.path.isfile(item) else sorted(glob.glob(os.path.join(item, "**", "*"),
                                                                               recursive=True))
                pics = [f for f in files if f.lower().endswith((".jpg", ".png"))]
                if len(pics) > PICS_PER_PROBLEM:  # a few spread over the problem are enough
                    step = (len(pics) - 1) / (PICS_PER_PROBLEM - 1)
                    keep = {pics[round(i * step)] for i in range(PICS_PER_PROBLEM)}
                    files = [f for f in files if f not in pics or f in keep]
                for f in files:
                    if os.path.isfile(f):
                        add(z, f, os.path.join(folder, os.path.relpath(f, os.path.join(DATA, folder))))
                        n += 1
    print("\n".join(info))
    print(f"\nSaved {n} files in:\n  {out}\nSend that zip file to whoever is helping you.")


if __name__ == "__main__":
    main()
