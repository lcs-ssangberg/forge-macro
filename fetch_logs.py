"""For the macro's maker: download the log zips testers sent with "Send logs".

    python fetch_logs.py        new uploads since last time
    python fetch_logs.py 5      the newest 5, even if fetched before

Needs the reader bot's token in %LOCALAPPDATA%\\ForgeMacro\\discord_bot_token.txt (only on the
maker's PC, never in this repo). Each upload is unpacked into
%LOCALAPPDATA%\\ForgeMacro\\tester_logs\\<date>_<time>_<id>\\ with the message in note.txt."""
import collections
import glob
import json
import os
import re
import sys
import urllib.request
import zipfile

import collect_logs

DATA = collect_logs.DATA
OUT = os.path.join(DATA, "tester_logs")
TOKEN_FILE = os.path.join(DATA, "discord_bot_token.txt")
API = "https://discord.com/api/v10"
UA = {"User-Agent": "ForgeMacro (logs, 1.0)"}
MAX_UNPACKED = 200_000_000  # a real upload unpacks to ~10 MB; more = a zip bomb


def get(url, token=None):
    headers = dict(UA, **({"Authorization": "Bot " + token} if token else {}))
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120).read()


def summary(folder):
    """A few lines about the newest log in an upload: what happened how often, the problems and
    the refused big position fixes - enough to know where to look without reading it all."""
    info = os.path.join(folder, "info.txt")
    if os.path.isfile(info):
        with open(info, encoding="utf-8", errors="replace") as f:
            print("  " + " | ".join(l.strip() for l in f if l.startswith(("screen", "display", "Roblox", "AutoHotkey"))))
    rlog = os.path.join(folder, "raids", "raids.log")   # the raids macro's log (collect_logs sends its last 5000 lines)
    if os.path.isfile(rlog):
        with open(rlog, encoding="utf-8", errors="replace") as f:
            rl = [l.rstrip() for l in f if re.match(r"\d{4}-\d\d-\d\d \d\d:\d\d:\d\d ", l)]
        errs = [l for l in rl if "ERROR" in l or "STOPPED" in l]
        print(f"  raids.log: {len(rl)} lines; raids won {sum(' summary: won' in l for l in rl)}, lost "
              f"{sum(' summary: failed' in l for l in rl)}; door ok {sum('at the door after' in l for l in rl)}, "
              f"missed {sum('missed the door' in l for l in rl)}; sales failed {sum('the sale says: failed' in l for l in rl)}; "
              f"errors {len(errs)}")
        for l in errs[-5:]:
            print("    " + l[:120])
        for l in [l for l in rl if "turn calibration:" in l or "boss: turning the camera" in l][-1:]:
            print("    " + l[20:150])
    logs = sorted(glob.glob(os.path.join(folder, "logs", "*.txt")))
    if not logs:
        return
    with open(logs[-1], encoding="utf-8", errors="replace") as f:
        ev = [l.rstrip() for l in f if re.match(r"\d\d:\d\d:\d\d ", l)]
    if not ev:
        return
    print(f"  newest log {os.path.basename(logs[-1])}: {len(ev)} lines, {ev[0][:8]} to {ev[-1][:8]}")
    kinds = collections.Counter(re.sub(r"[\d.,:()/-]+", "", e[9:])[:55].strip() for e in ev)
    for k, n in kinds.most_common(8):
        print(f"    {n:4d}x {k}")
    for l in [l for l in ev if "[problem]" in l][-5:]:
        print("    " + l.split(" (screenshots")[0][:110])
    big = 0
    for csv in glob.glob(os.path.join(folder, "rock_map", "*.csv")):
        with open(csv, encoding="utf-8", errors="replace") as f:
            big += sum(1 for l in f if ",bigfix," in l)
    if big:
        print(f"    {big} position fixes over 450px refused (rock_map bigfix lines)")


def main():
    if not os.path.isfile(TOKEN_FILE):
        print("Not set up on this PC (no reader bot token) - this is only for the macro's maker.")
        return
    token = open(TOKEN_FILE).read().strip()
    hook = json.loads(get(collect_logs.webhook()))
    channel = hook["channel_id"]  # the channel "Send logs" posts in
    last_file = os.path.join(OUT, "last_id.txt")
    os.makedirs(OUT, exist_ok=True)
    newest_n = int(sys.argv[1]) if len(sys.argv) > 1 else 0
    after = "0" if newest_n or not os.path.isfile(last_file) else open(last_file).read().strip()
    msgs, before = [], ""
    while True:  # newest first, 100 at a time, back to the last one fetched
        page = json.loads(get(f"{API}/channels/{channel}/messages?limit=100{before}", token))
        page = [m for m in page if int(m["id"]) > int(after)]
        msgs += page
        if len(page) < 100 or (newest_n and len(msgs) >= newest_n):
            break
        before = "&before=" + page[-1]["id"]
    # only uploads made by Send logs (its webhook): anyone in the server could post other files
    msgs = [m for m in msgs if m["attachments"] and m.get("webhook_id") == hook["id"]]
    if newest_n:
        msgs = msgs[:newest_n]
    if not msgs:
        print("No new logs.")
    for m in reversed(msgs):  # oldest first
        folder = os.path.join(OUT, m["timestamp"][:16].replace(":", "-").replace("T", "_") + "_" + m["id"])
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, "note.txt"), "w", encoding="utf-8") as f:
            f.write(m["content"] + "\n")
        for a in m["attachments"]:
            path = os.path.join(folder, os.path.basename(a["filename"]))
            with open(path, "wb") as f:
                f.write(get(a["url"]))
            if path.endswith(".zip"):
                with zipfile.ZipFile(path) as z:
                    if sum(i.file_size for i in z.infolist()) > MAX_UNPACKED:
                        print(f"  {a['filename']} would unpack to over 200 MB - not unpacked")
                        continue
                    z.extractall(folder)  # (extractall drops ".." and drive parts of names)
                os.remove(path)  # unpacked: the zip itself isn't needed
        print(f"{folder}\n  {m['content'].splitlines()[0]}")
        summary(folder)
    if msgs and not newest_n:
        with open(last_file, "w") as f:
            f.write(msgs[0]["id"])


if __name__ == "__main__":
    main()
