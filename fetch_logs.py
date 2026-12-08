"""For the macro's maker: download the log zips testers sent with "Send logs".

    python fetch_logs.py        new uploads since last time
    python fetch_logs.py 5      the newest 5, even if fetched before

Needs the reader bot's token in %LOCALAPPDATA%\\ForgeMacro\\discord_bot_token.txt (only on the
maker's PC, never in this repo). Each upload is unpacked into
%LOCALAPPDATA%\\ForgeMacro\\tester_logs\\<date>_<time>_<id>\\ with the message in note.txt."""
import json
import os
import sys
import urllib.request
import zipfile

import collect_logs

DATA = collect_logs.DATA
OUT = os.path.join(DATA, "tester_logs")
TOKEN_FILE = os.path.join(DATA, "discord_bot_token.txt")
API = "https://discord.com/api/v10"
UA = {"User-Agent": "ForgeMacro (logs, 1.0)"}


def get(url, token=None):
    headers = dict(UA, **({"Authorization": "Bot " + token} if token else {}))
    return urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=120).read()


def main():
    if not os.path.isfile(TOKEN_FILE):
        print("Not set up on this PC (no reader bot token) - this is only for the macro's maker.")
        return
    token = open(TOKEN_FILE).read().strip()
    channel = json.loads(get(collect_logs.webhook()))["channel_id"]  # the channel "Send logs" posts in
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
    msgs = [m for m in msgs if m["attachments"]]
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
                    z.extractall(folder)  # (extractall drops ".." and drive parts of names)
        print(f"{folder}\n  {m['content'].splitlines()[0]}")
    if msgs and not newest_n:
        with open(last_file, "w") as f:
            f.write(msgs[0]["id"])


if __name__ == "__main__":
    main()
