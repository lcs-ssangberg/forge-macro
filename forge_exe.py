"""What Forge Calculator.exe runs (made by tools/build_app.py; not for use from source): get the newest version, then open it.

The app itself (forge_calculator.py and app/) is not inside the exe: it is in program\\ beside it, and a newer version from the branch below goes in
%LOCALAPPDATA%\\ForgeCalculator\\program\\<version>. This file stays as it was downloaded, so a version that turns out broken is replaced by the next one.
A new download is only needed when this file or the packages it holds change."""
import http.client
import io
import json
import os
import re
import runpy
import shutil
import sys
import time
import urllib.request
import zipfile

REPO, BRANCH = "lcs-ssangberg/forge-macro", "calculator"
MINE = os.path.join(os.path.dirname(sys.executable), "program")
DATA = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "ForgeCalculator", "program")
WAIT_S = 15  # a download that takes longer is tried again the next time


def newest():
    """The version (commit) the branch is at, or None without internet."""
    ask = urllib.request.Request(f"https://api.github.com/repos/{REPO}/commits/{BRANCH}", headers={"Accept": "application/vnd.github.sha", "User-Agent": "forge-calculator"})
    try:
        with urllib.request.urlopen(ask, timeout=3) as r:
            sha = r.read(100).decode("ascii", "replace").strip()
    except (OSError, http.client.HTTPException):
        return None
    return sha if re.fullmatch(r"[0-9a-f]{40}", sha) else None


def download(sha):
    """That version in its own folder; it only gets its name once it is complete."""
    end, data = time.time() + WAIT_S, b""
    with urllib.request.urlopen(f"https://codeload.github.com/{REPO}/zip/{sha}", timeout=5) as r:
        while part := r.read(65536):
            data += part
            if time.time() > end:
                raise OSError("too slow")
    new = os.path.join(DATA, sha + ".new")
    shutil.rmtree(new, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        for info in z.infolist():
            rel = info.filename.partition("/")[2]  # (without the zip's own top folder)
            if re.fullmatch(r"forge_calculator\.py|app/[\w-]+\.\w+", rel):
                dest = os.path.join(new, *rel.split("/"))
                os.makedirs(os.path.dirname(dest), exist_ok=True)
                with open(dest, "wb") as f:
                    f.write(z.read(info))
    with open(os.path.join(new, "forge_calculator.py"), encoding="utf-8") as f:
        compile(f.read(), "forge_calculator.py", "exec")
    with open(os.path.join(new, "app", "data.json"), encoding="utf-8") as f:
        json.load(f)
    os.replace(new, os.path.join(DATA, sha))


def read(path):
    try:
        with open(path, encoding="ascii") as f:
            return f.read().strip()
    except (OSError, ValueError):
        return ""


def folder():
    """Where the version to open is: the newest one, or without internet the one used last."""
    note, came = os.path.join(DATA, "version.txt"), read(os.path.join(MINE, "version.txt"))
    last, sha = read(note), newest()
    if sha and sha != last:
        try:
            if sha != came and not os.path.isdir(os.path.join(DATA, sha)):
                os.makedirs(DATA, exist_ok=True)
                download(sha)
            os.makedirs(DATA, exist_ok=True)
            with open(note, "w", encoding="ascii") as f:
                f.write(sha)
            for old in os.listdir(DATA):  # (the one before it stays: its window may still be open)
                if old not in (sha, last, "version.txt"):
                    shutil.rmtree(os.path.join(DATA, old), ignore_errors=True)
            last = sha
        except (OSError, ValueError, SyntaxError, http.client.HTTPException, zipfile.BadZipFile):
            pass  # the next time; until then the version that is here
    got = os.path.join(DATA, last)
    return got if last and last != came and os.path.exists(os.path.join(got, "forge_calculator.py")) else MINE


if __name__ == "__main__":
    home = folder()
    sys.path.insert(0, home)
    runpy.run_path(os.path.join(home, "forge_calculator.py"), run_name="__main__")
