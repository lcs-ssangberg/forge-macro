"""Imported before cv2 & co.: installs requirements.txt into the Python that is running the macro
if a package is missing. With two Pythons installed, 'pip install' can fill the other one (a tester:
3.14 ran the macro, the packages were in 3.13), which ended in "No module named 'cv2'"."""
import importlib.util
import os
import subprocess
import sys

NEEDED = ["cv2", "numpy", "mss", "pydirectinput", "keyboard", "soundcard"]  # = requirements.txt

missing = [m for m in NEEDED if importlib.util.find_spec(m) is None]
if missing:
    print(f"[setup] this Python ({sys.executable}) is missing {', '.join(missing)} - installing "
          "requirements.txt into it (once, takes a minute)", flush=True)
    req = os.path.join(os.path.dirname(os.path.abspath(__file__)), "requirements.txt")
    if subprocess.call([sys.executable, "-m", "pip", "install", "-r", req]) != 0:
        print("[setup] the install failed (see above). If it shows long red errors, this Python is too new: "
              "install Python 3.13 (see the README)", flush=True)
    importlib.invalidate_caches()
