"""Make the download: dist/Forge (Forge.exe, python.exe, runtime, macro) and dist/Forge.zip. Nobody who gets it has to install anything.

    build_env\\Scripts\\python.exe tools\\build_app.py      (a venv made with --system-site-packages, plus: pip install pyinstaller pywebview)

macro\\ gets the files git knows and the new ones of the app, with the settings as committed: never this PC's own config.json, notify.json etc."""
import os
import shutil
import struct
import subprocess
import sys

import cv2
import numpy as np

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST, WORK = os.path.join(HERE, "dist"), os.path.join(HERE, "build")
OUT = os.path.join(DIST, "Forge")
AHK = r"C:\Program Files\AutoHotkey"
SCRIPTS = ["forge_app", "forge_topdown", "forge_macro", "loot", "raid_report", "rock_map", "packages", "arena_shift", "boss_bars", "capture_shot", "collect_logs",
           "setup_macro", "update"]
NOT_SHIPPED = (".claude/", "docs/", "research/", "tests/", "tools/", ".gitignore", "CLAUDE.md", "fetch_logs.py", "forge_exe.py")
OWN = ("config.json", "sell_spots.json")  # personal once used: the committed version is shipped


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, check=True).stdout


def icon(path):
    """A purple gem with a gold edge, in the sizes Windows asks for."""
    big = np.zeros((1024, 1024, 4), np.uint8)
    p = lambda *xy: np.array(xy, np.int32).reshape(-1, 1, 2)
    cv2.fillPoly(big, [p(512, 30, 950, 360, 512, 994, 74, 360)], (99, 189, 233, 255))
    for pts, c in [((512, 90, 300, 360, 724, 360), (255, 205, 215)), ((512, 90, 130, 360, 300, 360), (255, 162, 185)), ((512, 90, 894, 360, 724, 360), (235, 140, 165)),
                   ((130, 372, 300, 372, 512, 930), (215, 115, 140)), ((300, 372, 724, 372, 512, 930), (240, 145, 170)), ((724, 372, 894, 372, 512, 930), (170, 80, 105))]:
        cv2.fillPoly(big, [p(*pts)], c + (255,))
    pics = [cv2.imencode(".png", cv2.resize(big, (n, n), interpolation=cv2.INTER_AREA))[1].tobytes() for n in (16, 32, 48, 256)]
    head, at = struct.pack("<HHH", 0, 1, len(pics)), 6 + 16 * len(pics)
    for n, b in zip((16, 32, 48, 0), pics):
        head += struct.pack("<BBBBHHII", n, n, 0, 0, 1, 32, len(b), at)
        at += len(b)
    with open(path, "wb") as f:
        f.write(head + b"".join(pics))


def main():
    os.makedirs(WORK, exist_ok=True)
    ico, spec = os.path.join(WORK, "forge.ico"), os.path.join(WORK, "forge.spec")
    icon(ico)
    shutil.copy2(os.path.join(HERE, "launcher.pyw"), os.path.join(WORK, "launcher.py"))  # (so its imports are found too)
    with open(spec, "w", encoding="utf-8") as f:
        f.write(f"""
a = Analysis([{os.path.join(HERE, 'forge_exe.py')!r}], pathex=[{HERE!r}, {WORK!r}], hiddenimports={SCRIPTS + ['launcher', 'webview', 'tkinter.simpledialog']!r},
             excludes=['matplotlib', 'scipy', 'pandas', 'PIL', 'IPython', 'pytest', 'PyQt5', 'PyQt6', 'PySide2', 'PySide6', 'torch'])
a.pure = [x for x in a.pure if x[0] not in {SCRIPTS + ['launcher']!r}]  # (those are read from macro\\\\, so that they can be updated)
pyz = PYZ(a.pure)
exes = [EXE(pyz, a.scripts, [], exclude_binaries=True, name=n, console=c, icon={ico!r}, contents_directory='runtime', upx=False) for n, c in (('Forge', False), ('python', True))]
COLLECT(*exes, a.binaries, a.datas, name='Forge', upx=False)
""")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN", "--distpath", DIST, "--workpath", WORK, spec], check=True)
    shutil.copy2(os.path.join(AHK, "v2", "AutoHotkey64.exe"), os.path.join(OUT, "runtime"))
    shutil.copy2(os.path.join(AHK, "license.txt"), os.path.join(OUT, "runtime", "AutoHotkey-license.txt"))
    files = git("ls-files", "-z").decode().split("\0")
    files += git("ls-files", "-z", "-o", "--exclude-standard", "app", "ahk", "templates", "forge_app.py", "loot.py", "inventory.py", "Forge app.bat").decode().split("\0")
    for rel in filter(None, files):
        src, dest = os.path.join(HERE, rel), os.path.join(OUT, "macro", rel)
        if rel.startswith(NOT_SHIPPED) or not os.path.exists(src):
            continue
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if rel in OWN:
            with open(dest, "wb") as f:
                f.write(git("show", "HEAD:" + rel))
        else:
            shutil.copy2(src, dest)
    with open(os.path.join(OUT, "READ ME.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write("Double-click Forge.exe. Nothing has to be installed.\n\n"
                "Keep all of these files together in one folder. The app offers to put an icon on your desktop and in the Start menu, so you don't need this folder again.\n"
                "Windows may say it doesn't know this program the first time: More info, Run anyway.\n"
                "Updates: Settings, Get the newest version.\n\n"
                "The raids macro runs in AutoHotkey v2 (runtime\\AutoHotkey64.exe, GPL v2: runtime\\AutoHotkey-license.txt, https://github.com/AutoHotkey/AutoHotkey).\n"
                "Game data and damage formulas: The Forge Official Roblox Wiki, https://forgewiki.org, CC BY-SA 4.0.\n")
    shutil.make_archive(OUT, "zip", DIST, "Forge")
    print(f"{OUT}.zip: {os.path.getsize(OUT + '.zip') / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
