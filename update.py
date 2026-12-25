"""Update the macro to the newest version on GitHub (no Git needed).

    python update.py          the shared version (main)
    python update.py dev      the version that's being worked on (dev)

Quit the macro (F8) first. What it does:
- downloads the newest files and copies them over the ones here;
- every file it replaces that you had changed is first copied to backups/<date time>/, so
  nothing is lost (e.g. a picture you retook);
- your own files are never replaced: config.json, sell_spots.json, notify.json, runs.csv and
  your learned sounds. New settings from the new config.json are added to yours; your values
  stay as they are."""
import io
import json
import os
import shutil
import sys
import time
import urllib.request
import zipfile

REPO = "lcs-ssangberg/forge-macro"
HERE = os.path.dirname(os.path.abspath(__file__))
KEEP = {"config.json", "sell_spots.json", "notify.json", "runs.csv", "break_profile.npz",
        "sound_profile.npz"}


def merge_new_settings(mine, new, path=""):
    """Add settings that exist in new but not in mine (recursively). Returns the names added."""
    added = []
    for k, v in new.items():
        if k not in mine:
            mine[k] = v
            added.append(path + k)
        elif isinstance(v, dict) and isinstance(mine[k], dict):
            added += merge_new_settings(mine[k], v, path + k + ".")
    return added


def main():
    branch = sys.argv[1] if len(sys.argv) > 1 else "main"
    url = f"https://codeload.github.com/{REPO}/zip/refs/heads/{branch}"
    print(f"Downloading the newest '{branch}' version from github.com/{REPO} ...")
    try:
        data = urllib.request.urlopen(url, timeout=60).read()
    except Exception as ex:
        sys.exit(f"Couldn't download it ({ex}). Check your internet connection and try again.")
    backup = os.path.join(HERE, "backups", time.strftime("%Y-%m-%d_%H-%M-%S"))
    changed, new_files, kept = [], [], []
    whats_new = []
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        commit = z.comment.decode("ascii", "replace")  # GitHub puts the version's id there
        for info in z.infolist():
            if info.is_dir():
                continue
            rel = info.filename.split("/", 1)[1]  # drop the 'forge-macro-<branch>/' folder
            if not rel:
                continue
            dest = os.path.join(HERE, *rel.split("/"))
            content = z.read(info)
            if rel in KEEP and os.path.exists(dest):
                kept.append(rel)
                if rel == "config.json":
                    with open(dest, encoding="utf-8-sig") as f:
                        mine = json.load(f)
                    added = merge_new_settings(mine, json.loads(content.decode("utf-8-sig")))
                    if added:
                        os.makedirs(backup, exist_ok=True)
                        shutil.copy2(dest, os.path.join(backup, "config.json"))
                        with open(dest, "w", encoding="utf-8", newline="\n") as f:
                            json.dump(mine, f, indent=2)
                            f.write("\n")
                        print(f"  config.json: kept your settings, added {len(added)} new: " + ", ".join(added))
                continue
            if rel == "CHANGELOG.md":
                old_log = open(dest, encoding="utf-8").read() if os.path.exists(dest) else ""
                whats_new = [ln for ln in content.decode("utf-8").splitlines()
                             if ln.startswith("- ") and ln not in old_log]
            if os.path.exists(dest):
                with open(dest, "rb") as f:
                    if f.read() == content:
                        continue  # already up to date
                b = os.path.join(backup, *rel.split("/"))
                os.makedirs(os.path.dirname(b), exist_ok=True)
                shutil.copy2(dest, b)
                changed.append(rel)
            else:
                new_files.append(rel)
            os.makedirs(os.path.dirname(dest), exist_ok=True)
            with open(dest, "wb") as f:
                f.write(content)
    with open(os.path.join(HERE, "installed.txt"), "w", encoding="utf-8") as f:  # last: only when every file is in (the app reads it)
        f.write(f"{branch} {commit}")
    print(f"Done: {len(changed)} file(s) updated, {len(new_files)} new.")
    for rel in changed:
        print("  updated:", rel)
    for rel in new_files:
        print("  new:    ", rel)
    if changed:
        print(f"The old versions of the updated files are in {backup}")
    if not changed and not new_files:
        print("You already had the newest version.")
    if whats_new:
        print("\nWhat's new (full list in CHANGELOG.md):")
        for ln in whats_new[:25]:
            print("  " + ln)


if __name__ == "__main__":
    main()
