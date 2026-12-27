"""Make the download: dist/Forge Calculator (the exe, its runtime, and program\\: the app as committed) and dist/Forge-Calculator.zip. Nobody who gets it has to install anything.

    python tools/build_app.py      (needs: pip install pyinstaller pywebview)"""
import io
import os
import shutil
import subprocess
import sys
import tarfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DIST, NAME = os.path.join(HERE, "dist"), "Forge Calculator"
OUT = os.path.join(DIST, NAME)
WITHOUT = ["matplotlib", "scipy", "pandas", "numpy", "cv2", "PIL", "IPython", "pytest", "PyQt5", "PyQt6", "PySide2", "PySide6", "torch", "tkinter"]
USES = ["ctypes.wintypes", "http.server", "mimetypes", "secrets", "webview"]  # what forge_calculator.py imports: it is not in the exe, so PyInstaller cannot see it


def git(*args):
    return subprocess.run(["git", *args], cwd=HERE, capture_output=True, check=True).stdout


def main():
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--log-level", "WARN", "--windowed", "--name", NAME, "--icon", os.path.join(HERE, "app", "forge.ico"), "--contents-directory", "runtime",
                    "--distpath", DIST, "--workpath", os.path.join(HERE, "build"), "--specpath", os.path.join(HERE, "build"),
                    *[x for m in WITHOUT for x in ("--exclude-module", m)], *[x for m in USES for x in ("--hidden-import", m)], os.path.join(HERE, "forge_exe.py")], check=True)
    program = os.path.join(OUT, "program")
    tarfile.open(fileobj=io.BytesIO(git("archive", "HEAD", "app", "forge_calculator.py"))).extractall(program, filter="data")
    with open(os.path.join(program, "version.txt"), "w", encoding="ascii") as f:
        f.write(git("rev-parse", "HEAD").decode().strip())
    with open(os.path.join(OUT, "READ ME.txt"), "w", encoding="utf-8", newline="\r\n") as f:
        f.write(f"Double-click {NAME}.exe. Nothing has to be installed. Keep all of these files together in one folder.\n"
                "Windows may say it doesn't know this program the first time: More info, Run anyway.\n\n"
                "It never touches the game. It gets the newest version by itself when you open it. Your gear is in %LOCALAPPDATA%\\ForgeCalculator.\n\n"
                "Game data and damage formulas: The Forge Official Roblox Wiki, https://forgewiki.org, CC BY-SA 4.0.\n")
    zipped = shutil.make_archive(os.path.join(DIST, "Forge-Calculator"), "zip", DIST, NAME)
    print(f"{zipped}: {os.path.getsize(zipped) / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
