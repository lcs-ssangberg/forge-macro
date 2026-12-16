"""What Setup.bat runs: checks what the macros need and installs what is missing.

    Setup.bat            (double-click) checks everything and installs what it can
    python setup_macro.py check     only looks, installs nothing

Needed by BOTH macros: Python 3.12/3.13 (that is what is running this), the Python packages from requirements.txt.
Needed by the RAIDS macro only: AutoHotkey v2 and Windows' text recognition (OCR) for English."""
import ctypes
import os
import shutil
import subprocess
import sys
import winreg

HERE = os.path.dirname(os.path.abspath(__file__))
CHECK = "check" in sys.argv[1:]
problems = []


def good(msg):
    print(f"[OK] {msg}")


def bad(msg, fix=""):
    print(f"[X]  {msg}")
    if fix:
        for line in fix.splitlines():
            print(f"       {line}")
    problems.append(msg)


def note(msg):
    print(f"[i]  {msg}")


def run(cmd, **kw):
    return subprocess.run(cmd, capture_output=True, text=True, **kw)


def python_part():
    v = sys.version_info
    if v < (3, 10):
        bad(f"Python {v.major}.{v.minor} is too old", "Install Python 3.12 or 3.13 from https://www.python.org/downloads/windows/\n"
            "and tick \"Add python.exe to PATH\" on the first screen.")
    elif v >= (3, 14):
        note(f"Python {v.major}.{v.minor}.{v.micro}: newer than the macro was tested on (3.12 / 3.13). If the package install below fails, install Python 3.13.")
        good(f"Python {v.major}.{v.minor}.{v.micro}")
    else:
        good(f"Python {v.major}.{v.minor}.{v.micro}")
    wanted = ["cv2", "numpy", "mss", "pydirectinput", "keyboard", "soundcard"]

    def missing():
        return [m for m in wanted if run([sys.executable, "-c", f"import {m}"]).returncode != 0]

    miss = missing()
    if miss and not CHECK:
        print("Installing the Python packages (a minute or two the first time)...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", os.path.join(HERE, "requirements.txt")])
        miss = missing()
    if miss:
        bad("Python packages missing: " + ", ".join(miss), "Run Setup.bat again (it installs them), or:\n"
            "python -m pip install -r requirements.txt")
    else:
        good("Python packages (opencv, numpy, mss, pydirectinput, keyboard, soundcard)")


def find_ahk():
    """AutoHotkey v2's exe, or None. It is under Program Files, or (installed without admin rights) under the user's
    AppData; a folder the user chose is in the registry. The same places as in Start raids.bat."""
    folders = [os.path.join(os.environ[v], *sub) for v, sub in (("ProgramW6432", ["AutoHotkey"]), ("ProgramFiles", ["AutoHotkey"]),
               ("LOCALAPPDATA", ["Programs", "AutoHotkey"])) if os.environ.get(v)]
    for hive in (winreg.HKEY_CURRENT_USER, winreg.HKEY_LOCAL_MACHINE):
        try:
            with winreg.OpenKey(hive, r"SOFTWARE\AutoHotkey", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as key:
                folders.append(winreg.QueryValueEx(key, "InstallDir")[0])
        except OSError:
            pass
    exes = (os.path.join(f, "v2", "AutoHotkey64.exe") for f in folders)
    return next((e for e in exes if os.path.isfile(e)), None)


def autohotkey_part():
    if find_ahk():
        good("AutoHotkey v2 (the raids macro)")
        return
    if not CHECK and shutil.which("winget"):
        print("Installing AutoHotkey v2 with winget (Windows may ask you to allow it)...")
        subprocess.run(["winget", "install", "-e", "--id", "AutoHotkey.AutoHotkey", "--accept-package-agreements", "--accept-source-agreements"])
        if find_ahk():
            good("AutoHotkey v2 installed")
            return
    bad("AutoHotkey v2 is not installed (only the RAIDS macro needs it; mining works without)",
        "Download AutoHotkey v2 (version 1 does not work) from https://www.autohotkey.com and install it with the\n"
        "default settings, then run Setup.bat again.")


def ocr_part():
    ps = ("try { $t = [Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]; "
          "$l = [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages | ForEach-Object { $_.LanguageTag }; "
          "if ($l) { $l -join ',' } else { 'NONE' } } catch { 'ERROR' }")
    out = run(["powershell", "-NoProfile", "-Command", ps]).stdout.strip()
    if out and out not in ("NONE", "ERROR") and any(t.lower().startswith("en") for t in out.split(",")):
        good(f"Windows text recognition (OCR) for English: {out}")
    elif out == "ERROR":
        note("Could not check Windows text recognition (OCR). The raids macro reads the game's menus with it.")
    else:
        bad("Windows text recognition (OCR) for English is missing (the raids macro reads the game's menus with it)",
            "Settings > Time & language > Language & region > add English (United States), and let it install,\n"
            "or in a PowerShell opened as Administrator:  Add-WindowsCapability -Online -Name Language.OCR~~~en-US~0.0.1.0")


def screen_part():
    try:
        try:
            ctypes.windll.shcore.SetProcessDpiAwareness(2)
        except (AttributeError, OSError):
            ctypes.windll.user32.SetProcessDPIAware()
        u = ctypes.windll.user32
        w, h = u.GetSystemMetrics(0), u.GetSystemMetrics(1)
        dpi = round(u.GetDpiForSystem() / 96 * 100)
        note(f"Your screen: {w}x{h} at {dpi}% Windows scaling. The raids macro is tested at 2880x1800, 1920x1080, 1600x1000 and 1280x720 "
             "(fullscreen: press F11 in Roblox).")
    except Exception:
        pass
    if os.path.isdir(os.path.join(os.environ.get("LOCALAPPDATA", ""), "Roblox")):
        good("Roblox is installed")
    else:
        note("Roblox does not look installed for this Windows user (install it from roblox.com and open The Forge once).")


def main():
    print("=" * 62)
    print(" Forge Macro setup" + (" (check only)" if CHECK else ": checks what you need, installs what it can"))
    print("=" * 62)
    python_part()
    autohotkey_part()
    ocr_part()
    screen_part()
    print()
    if problems:
        print(f"{len(problems)} thing(s) to fix: see the lines marked [X] above, then run Setup.bat again.")
    else:
        print("Everything is ready. Mining: open the launcher (Forge Macro launcher.bat). Raids: double-click Start raids.bat.")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
