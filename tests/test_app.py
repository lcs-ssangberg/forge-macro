"""The app's Python side, without the game: python tests/test_app.py   (the calculator has its own: node tests/test_engine.js)"""
import json
import os
import shutil
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ["FORGE_APP_PORT"] = "47817"
import cv2  # noqa: E402
import numpy as np  # noqa: E402

import forge_app  # noqa: E402
import loot  # noqa: E402

tmp = tempfile.mkdtemp()
loot.DATA, loot.PICS, loot.STORE = tmp, os.path.join(tmp, "loot"), os.path.join(tmp, "loot.json")
forge_app.DATA, forge_app.STORE = tmp, os.path.join(tmp, "app.json")
os.makedirs(loot.PICS)

# --- the text of a panel
line = ("2026-12-20 10:00:30  raid 3: page 1: RAID VICTORY! | TIER 15 CLEARED IN 03:39 | + $75,399 | Nanegos MYTHIC Thunder Shard 11 RARE | "
        "Rage Mark I RARE Blast Chip III EPIC | Armor Mold LEGENDARY Gold Health Potion II | 16/16 REVEALED")
r = loot.parse_win(line)
assert (r["won"], r["tier"], r["gold"], r["secs"], r["cards"]) == (True, 15, 75399, 219, 16), r
assert [i[0] for i in r["items"]] == ["Vanegos", "Thunder Shard II", "Rage Mark II", "Blast Chip III", "Armor Mold"], r["items"]
assert loot.parse_win("2026-12-20 10:00:30  raid 1: FAILED DEFEAT")["won"] is False
assert loot.parse_win("nonsense") is None

# --- amounts: every digit template reads as itself
strip = cv2.imread(os.path.join(HERE, "templates", "loot_digits.png"), 0)


def drawn(text):
    img = np.zeros((40, 30 + 22 * len(text)), np.uint8)
    for i, c in enumerate(text):
        k = "0123456789x".index(c)
        g = strip[:, k * 16:(k + 1) * 16]
        w = 7 if c == "1" else 14
        img[8:32, 12 + 22 * i:12 + 22 * i + w] = cv2.resize(g, (w, 24))
    return cv2.cvtColor(img, cv2.COLOR_GRAY2BGR)


for n in (2, 10, 13, 45, 67, 89):
    assert loot.amount(drawn(f"x{n}")) == n, n
assert loot.amount(np.zeros((40, 80, 3), np.uint8)) == 1
assert (loot.item_name("Nooite"), loot.item_name("Nanegos")) == ("Vooite", "Vanegos")
won = os.path.join(HERE, "research", "won_three_rewards.jpg")  # (a live one: the cards' coloured corners were read as 1s)
if os.path.exists(won):
    assert loot.read_raid(cv2.imread(won)) == [["Flame Spark II", 3], ["Rot Stitch II", 6], ["Frost Star", 2]]

# --- a saved picture meets its raid, and is deleted (needs the pictures in research/, which only the maker has, and AutoHotkey)
with open(os.path.join(tmp, "raid_wins.log"), "w", encoding="utf-8") as f:
    f.write(line + "\nhalf a li")
panel = os.path.join(HERE, "research", "raids", "27_won_screen_revealed.png")
if os.path.exists(panel):
    pic = os.path.join(loot.PICS, "raid_20261220_100020.jpg")
    cv2.imwrite(pic, cv2.imread(panel))
    os.utime(pic, (time.time() - 60,) * 2)
s = loot.update()
assert len(s["raids"]) == 1
if os.path.exists(panel):
    got = dict(map(tuple, s["raids"][0]["items"]))
    assert (got["Weapon Mold"], got["Armor Mold"], got["Rune Enhancer"], got["Galaxite"]) == (12, 9, 1, 2), got
    assert "Vanegos" in got and not os.path.exists(pic)  # (only in the text: kept)
assert len(loot.update()["raids"]) == 1  # reading again adds nothing

# --- no AutoHotkey on this PC: the raids still show, the picture waits, and it says why
broken, loot.ocr = loot.ocr, lambda *a: (_ for _ in ()).throw(RuntimeError("no AutoHotkey"))
wait = os.path.join(loot.PICS, "eclipse_20261220_110000.jpg")
cv2.imwrite(wait, np.zeros((774, 720, 3), np.uint8))
os.utime(wait, (time.time() - 60,) * 2)
s = loot.update()
assert len(s["raids"]) == 1 and "no AutoHotkey" in s["problem"] and os.path.exists(wait)
loot.ocr = broken
os.remove(wait)
assert "problem" not in loot.update()

# --- the mining macro's side: the picture is the bottom-left corner, taken without its screen grabber
import forge_topdown as ft  # noqa: E402

ft.DATA_DIR = tmp
seen = {}


class FakeGrab:
    def __enter__(self):
        return self

    def __exit__(self, *a):
        pass

    def grab(self, box):
        seen.update(box)
        img = np.full((box["height"], box["width"], 4), 120, np.uint8)
        img[100:180] = 10  # one item row: a near-black panel
        return img


ft.fm.mss = type("m", (), {"MSS": FakeGrab, "mss": FakeGrab})
ft.fm.roblox_in_front = lambda: True
ft.loot_shot({"left": 100, "top": 50, "width": 2880, "height": 1800})
assert seen == {"left": 100, "top": 950, "width": 720, "height": 774}, seen
assert [p for p in os.listdir(loot.PICS) if p.startswith("eclipse_")]

# --- the stats from raids.log: bosses and resurrection stones
forge_app.RAIDLOG = os.path.join(tmp, "raids_test.log")
with open(forge_app.RAIDLOG, "w", encoding="utf-8") as f:
    f.write("2026-12-22 12:12:15  boss: dead after 27 s (the ticket loot showed)\n2026-12-22 12:16:13  click resurrection stone at 1440,1491\n2026-12-22 12:16:14  raid 1: wave 3\n")
assert forge_app.boss_log() == {"bosses": [["2026-12-22 12:12:15", 27]], "revives": ["2026-12-22 12:16:13"]}

# --- the server: only our own page gets in, and a setting changes only its value
cfg = os.path.join(tmp, "config.json")
shutil.copy(os.path.join(HERE, "config.json"), cfg)
forge_app.launcher.CONFIG = cfg
forge_app.launcher.load_config.__defaults__ = (cfg,)
forge_app.launcher.save_config.__defaults__ = (cfg,)
forge_app.NOTIFY = os.path.join(tmp, "notify.json")
forge_app.launcher.PREFS = os.path.join(tmp, "launcher.json")
forge_app.MACRO = type("M", (), {"job": None, "updated": False, "state": "stopped", "label": "", "lines": []})()
srv = forge_app.Server(("127.0.0.1", forge_app.PORT), forge_app.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(path, body=None, token=forge_app.TOKEN, host=None):
    req = urllib.request.Request(f"http://127.0.0.1:{forge_app.PORT}{path}", data=None if body is None else json.dumps(body).encode(),
                                 headers={"X-Forge": token, **({"Host": host} if host else {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


assert ask("/api/state")[0] == 200
assert ask("/api/state", token="x")[0] == 403 and ask("/", host="evil.example")[0] == 403
assert all(ask(p)[0] == 200 for p in ("/style.css", "/topo.png", "/rajdhani-700.woff2", "/lora-600.woff2")) and ask("/fonts-license.txt")[0] == 404
assert ask("/../config.json")[0] == 404 and ask("/icon/..%5C..%5Cconfig.json")[0] == 404
gear = {"items": [], "setups": [{"name": "é"}]}
assert ask("/api/store", gear)[0] == 200 and json.loads(ask("/api/store")[1]) == gear
assert ask("/api/store", {"items": 1})[0] == 400 and json.loads(ask("/api/store")[1]) == gear
before = json.load(open(cfg, encoding="utf-8-sig"))
assert ask("/api/setting", {"id": "topdown.stats_every_min", "value": 17})[0] == 200
after = json.load(open(cfg, encoding="utf-8-sig"))
assert after["topdown"].pop("stats_every_min") == 17
before["topdown"].pop("stats_every_min", None)
assert after == before
assert ask("/api/setting", {"id": "topdown.nope", "value": 1})[0] == 400 and ask("/api/setting", {"id": "hotkeys.quit", "value": "a"})[0] == 400

# --- the raids' messages: a rare drop once, the gold first, and the goal only when it is set
import raid_report  # noqa: E402

R = lambda t, gold, *items: {"t": f"2026-12-24 {t}", "kind": "raid", "gold": gold, "items": [list(i) for i in items]}
raids = [R("10:00:00", 80000, ("Galaxite", 2)), R("11:00:00", 70000, ("Vooite", 3), ("Rot Stitch III", 3)), R("12:00:00", None, ("Frost Star", None), ("Rune Enhancer", 1))]
assert raid_report.rare_news(raids, "2026-12-24 09:00:00")[0] == "Rare drop: Galaxite x2, Frost Star"
assert raid_report.rare_news(raids, "2026-12-24 11:00:00") == ("Rare drop: Frost Star", "Raid of 12:00, +$0")
assert raid_report.rare_news(raids[:2], "2026-12-24 10:00:00") is None
text = raid_report.summary(raids, "3 raids won", "2026-12-24 10:00:00", loot.when("2026-12-24 12:00:00"))
assert text.split("\n") == ["3 raids won", "Gold from the raids: $150,000 ($75,000 an hour)", "Rare: Galaxite x2, Frost Star", "Also: Rune Enhancer, Rune III x3"], text
assert raid_report.summary(raids, "none", "2026-12-25 00:00:00", loot.when("2026-12-25 01:00:00")) == "none"
goal = {"need": {"Galaxite": 12, "Vooite": 3}, "have": {"Galaxite": 9}, "at": "2026-12-24 09:00:00"}
kept = {"raids": raids, "eclipse": []}
assert raid_report.goal_left(goal, kept) == {"Galaxite": 1}
assert raid_report.goal_left(dict(goal, need={"Galaxite": 11, "Vooite": 3}), kept) == {}
assert raid_report.goal_left(dict(goal, need={"Frost Star": 1}), kept) == {"Frost Star": 1}  # (an amount that wasn't read doesn't count)
with_stash = dict(kept, stash={"t": "2026-12-24 11:30:00", "items": [["Galaxite", 12], ["Vooite", None]]})
assert raid_report.goal_left(dict(goal, follow=True), with_stash) == {"Vooite": 3}  # (the stash has the last word: Vooite was sold)
assert raid_report.goal_left(goal, with_stash) == {"Galaxite": 1}  # (ores filled in by hand, e.g. those in the Vault)
assert json.loads(ask("/api/loot")[1])["goal"] is None  # off by default
assert ask("/api/goal", {"need": {"Galaxite": "x"}})[0] == 400 and ask("/api/goal", {"need": [1]})[0] == 400
assert ask("/api/goal", {"name": "Build", "need": {"Galaxite": 12}, "have": {}, "follow": True})[0] == 200
assert json.loads(ask("/api/loot")[1])["goal"]["need"] == {"Galaxite": 12}
assert ask("/api/goal", {})[0] == 200 and json.loads(ask("/api/loot")[1])["goal"] is None

# --- two programs that read the loot at the same time wait for each other
order = []


def second():
    with loot.only_one():
        order.append("second")


with loot.only_one():
    t = threading.Thread(target=second)
    t.start()
    time.sleep(0.8)
    order.append("first")
t.join()
assert order == ["first", "second"], order

# --- what the old launcher could do: raid hours, Discord messages (the link is never given back), and no update over a git folder
assert ask("/api/setting", {"id": "raid_hours", "value": 5})[0] == 200 and ask("/api/setting", {"id": "raid_hours", "value": 99})[0] == 400
assert forge_app.turn_aim() is True and ask("/api/setting", {"id": "raid_turn_aim", "value": False})[0] == 200 and forge_app.turn_aim() is False
assert forge_app.gather() is False
UTC = time.localtime().tm_gmtoff // 60
guild = lambda **k: ask("/api/setting", {"id": "guild_boss", "value": dict({"times": ["20:00", "08:00", "20:00"], "boss": 1, "after": 3}, **k)})[0]
times = os.path.join(tmp, "guild_times.txt")
assert forge_app.guild_boss() == {"times": [], "boss": 0, "after": 0}
assert guild() == 200 and open(times).read() == f"08:00,20:00,boss 1,after 3,utc {UTC}" and forge_app.guild_boss() == {"times": ["08:00", "20:00"], "boss": 1, "after": 3}
assert [guild(times=["25:00"]), guild(times=["8:00\nx"]), guild(times="8"), guild(boss=7), guild(after="2")] == [400] * 5 and open(times).read() == f"08:00,20:00,boss 1,after 3,utc {UTC}"
assert guild(times=[]) == 200 and forge_app.guild_boss()["times"] == []
open(times, "w").write("2:00,8:00,14:00,20:00")  # (made by hand, before the app had this)
assert forge_app.guild_boss() == {"times": ["02:00", "08:00", "14:00", "20:00"], "boss": 1, "after": 2}
open(times, "w").write(f"2:00,8:00,14:00,23:30,boss 1,after 2,utc {UTC - 60}")  # (saved one time zone further west)
assert forge_app.guild_boss() == {"times": ["00:30", "03:00", "09:00", "15:00"], "boss": 1, "after": 2}
assert forge_app.totem() == "" and ask("/api/setting", {"id": "abyss_totem", "value": "11"})[0] == 400 and ask("/api/setting", {"id": "abyss_totem", "value": "3"})[0] == 200 and forge_app.totem() == "3"
hook = "https://discord.com/api/webhooks/1/test-only"
assert ask("/api/discord", {"url": "https://evil.example/api/webhooks/1/x"})[0] == 400 and ask("/api/discord", {"url": hook})[0] == 200
code, body = ask("/api/setup")
setup = json.loads(body)
assert (setup["raid_hours"], setup["discord"]) == (5, True) and b"test-only" not in body and setup["shortcut"] in (True, False), setup
assert json.load(open(forge_app.NOTIFY))["discord_webhook"] == hook
assert ask("/api/discord", {"url": ""})[0] == 200 and "discord_webhook" not in json.load(open(forge_app.NOTIFY))
forge_app.is_git = lambda: True
macro = forge_app.Macro.__new__(forge_app.Macro)
macro.lock, macro.job, macro.run = threading.Lock(), None, type("R", (), {"running": lambda s: False})()
forge_app.raids_window = lambda: None
try:
    macro.start("tool", "Update")
    raise SystemExit("an update over a git folder must be refused")
except ValueError as ex:
    assert "git" in str(ex)
# --- what the Home page starts: the Abyss like the mining macros, and the guild boss only with times
ran, forge_app.front = [], lambda: None
macro.say, macro.run.start = lambda t: None, lambda args, control: ran.append((args, control))
macro.start("abyss", "Abyss")
assert ran == [(["abyss.py"], True)] and (macro.job, macro.label) == ("abyss", "Abyss"), ran
real_popen, forge_app.subprocess.Popen = forge_app.subprocess.Popen, lambda cmd, **k: ran.append(cmd)
macro.job = None
forge_app.guild_boss({"times": [], "boss": 0, "after": 0})
try:
    macro.start("raids", "Guild boss only")
    raise SystemExit("the guild boss without times must be refused")
except ValueError as ex:
    assert "Settings" in str(ex) and macro.job is None
forge_app.guild_boss({"times": ["20:00"], "boss": 0, "after": 0})
macro.start("raids", "Guild boss only")
assert "--guild-only" in ran[-1] and ran[-1][ran[-1].index("--max-hours") + 1] == "0" and macro.label == "Guild boss only", ran[-1]
macro.job = None
macro.start("raids", "Boss + raids")
assert "--guild-only" not in ran[-1] and ran[-1][ran[-1].index("--max-hours") + 1] == "5" and "--gather" not in ran[-1], ran[-1]
macro.job = None
assert ask("/api/setting", {"id": "raid_gather", "value": True})[0] == 200 and ask("/api/setup")[1]
macro.start("raids", "Boss + raids")
assert "--gather" in ran[-1], ran[-1]
forge_app.subprocess.Popen, macro.job = real_popen, None
# --- Forge.exe updates itself: only when GitHub has another version, on the branch it came from, and it opens as always without internet
import io  # noqa: E402
real_open, note = forge_app.urllib.request.urlopen, os.path.join(forge_app.HERE, "installed.txt")
assert not os.path.exists(note)
asked = []
def answer(text):
    def fake(req, timeout):
        asked.append(req.full_url.rsplit("/", 1)[1])
        if text is None:
            raise OSError("no internet")
        return io.BytesIO(text)
    forge_app.urllib.request.urlopen = fake
try:
    answer(b"a" * 40)
    assert forge_app.newer() == "main"  # (an app from before this file)
    with open(note, "w") as f:
        f.write("dev " + "a" * 40)
    assert forge_app.newer() is None
    answer(b"b" * 40)
    assert forge_app.newer() == "dev" and asked == ["main", "dev", "dev"]
    answer(b"<html>busy</html>")
    assert forge_app.newer() is None
    answer(None)
    assert forge_app.newer() is None
finally:
    forge_app.urllib.request.urlopen = real_open
    if os.path.exists(note):
        os.remove(note)
# --- another program's window called "Forge" (Alt+Tab keeps one after ours is closed) is not taken for the app
import ctypes  # noqa: E402
make = ctypes.windll.user32.CreateWindowExW
make.restype = ctypes.c_void_p
other = make(0, "Static", "Forge", 0, 0, 0, 1, 1, None, None, None, None)
assert other and forge_app.own_window() != other
ctypes.windll.user32.DestroyWindow(ctypes.c_void_p(other))
srv.shutdown()
shutil.rmtree(tmp, ignore_errors=True)
print("all good")
