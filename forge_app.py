"""The Forge app: run the macro, calculator, optimizer, gear, loot and stats in one window.

    Forge.exe (made by tools/build_app.py), or: python forge_app.py   (or double-click "Forge app.bat")

A small web server that only this PC can reach (127.0.0.1) with the pages in app/, shown in its own window (WebView2 through
pywebview; without that package: a window of Edge without its bars).
It starts the same programs as launcher.pyw and ahk/main.ahk, in the same way. Closing the window doesn't stop a running macro:
this keeps running until the macro ends, and opening the app again shows it. Your gear is in %LOCALAPPDATA%\\ForgeMacro\\app.json."""
import collections
import csv
import ctypes
import glob
import http.client
import http.server
import importlib.util
import json
import mimetypes
import os
import queue
import re
import secrets
import subprocess
import sys
import threading
import time
import urllib.parse
import urllib.request
import webbrowser
from ctypes import wintypes
from importlib.machinery import SourceFileLoader

HERE = os.path.dirname(os.path.abspath(__file__))
_l = SourceFileLoader("launcher", os.path.join(HERE, "launcher.pyw"))
launcher = importlib.util.module_from_spec(importlib.util.spec_from_loader("launcher", _l))
_l.exec_module(launcher)

import loot  # noqa: E402
import raid_report  # noqa: E402
import update  # noqa: E402

PORT = int(os.environ.get("FORGE_APP_PORT", "47815"))
DATA = launcher.DATA
STORE = os.path.join(DATA, "app.json")
APP = os.path.join(HERE, "app")
ICON = os.path.join(APP, "forge.ico")  # (made by icon() in tools/build_app.py)
APP_ID = "ForgeMacro.Forge"  # what the taskbar knows the window by
QUIET_S = 150  # this long without a word from the page = its window is closed (a hidden one still asks once a minute)
TOKEN = secrets.token_urlsafe(24)  # only our own page knows it: another website can't start the macro
RAIDLOG = os.path.join(DATA, "raids.log")
RAID_LINES = re.compile(r"raid \d|boss:|guild:|cycle|ERROR|STOPPED|sale says|rejoin|ALERT|totals|finished|calibration", re.I)
NOTIFY = os.path.join(HERE, "notify.json")
OTHER = {  # what launcher.pyw has buttons for, besides its TOOLS
    "Discord test message": ["forge_topdown.py", "--test-message"], "Export logs": ["collect_logs.py"], "Send logs": ["collect_logs.py", "--send"],
    "Update": ["update.py"], "Update to the test version": ["update.py", "dev"]}
STAMP = re.compile(r"^\d{4}-\d\d-\d\d ")

user32 = ctypes.WinDLL("user32", use_last_error=True)


def raids_window():
    """raids.ahk's own (hidden) window, also when it was started from somewhere else."""
    found = []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def look(h, _):
        name, title = ctypes.create_unicode_buffer(64), ctypes.create_unicode_buffer(400)
        user32.GetClassNameW(h, name, 64)
        if name.value == "AutoHotkey":
            user32.GetWindowTextW(h, title, 400)
            if "\\raids.ahk" in title.value:
                found.append(h)
        return True
    user32.EnumWindows(look, 0)
    return found[0] if found else None


class Macro:
    """Everything that can run: one at a time, because they all use the same mouse and keyboard."""

    def __init__(self):
        self.q = queue.Queue()
        self.run = launcher.Runner(self.q)
        self.job, self.state, self.label = None, "stopped", ""
        self.lines = collections.deque(maxlen=1500)
        self.n = 0
        self.lock = threading.Lock()
        self.asked = True  # the page asked for news since the last look: its window is open
        self.dog = None  # the raids watchdog, when we started it
        self.zip, self.updated = None, False
        self.at = os.path.getsize(RAIDLOG) if os.path.exists(RAIDLOG) else 0
        threading.Thread(target=self.read, daemon=True).start()
        threading.Thread(target=self.raids, daemon=True).start()

    def say(self, text):
        self.n += 1
        self.lines.append((self.n, text))

    def read(self):
        while True:
            kind, val = self.q.get()
            if kind == "line":
                self.say(val)
                if self.label == "Export logs" and val.strip().lower().endswith(".zip"):
                    self.zip = val.strip()
                for word, state in (("[macro] RUNNING", "running"), ("[macro] PAUSED", "paused"), ("[macro] quitting", "stopping")):
                    if self.job in ("mining", "abyss") and word in val:
                        self.state = state
            else:
                self.say("[app] finished" + (f" (exit code {val})" if val else ""))
                if self.zip and os.path.isfile(self.zip):
                    subprocess.Popen(["explorer", "/select,", self.zip])
                self.zip = None
                self.updated = self.updated or self.label.startswith("Update") and val == 0
                self.job, self.state = None, "stopped"

    def raids(self):
        """Follow raids.log (opened and closed each time: a reader that holds it open makes the macro lose lines)."""
        while True:
            time.sleep(1.5)
            try:
                on = bool(raids_window()) or (self.dog is not None and self.dog.poll() is None)
                if on and self.job is None:
                    self.job, self.state, self.label = "raids", "running", "Boss + raids"
                elif not on and self.job == "raids":
                    self.job, self.state, self.dog = None, "stopped", None
                    self.say("[app] the raids macro has ended")
                size = os.path.getsize(RAIDLOG) if os.path.exists(RAIDLOG) else 0
                if size < self.at:
                    self.at = 0
                if size > self.at:
                    with open(RAIDLOG, "rb") as f:
                        f.seek(self.at)
                        new = f.read()
                    new = new[:new.rfind(b"\n") + 1]
                    self.at += len(new)
                    for line in new.decode("utf-8", "replace").splitlines():
                        if STAMP.match(line) and RAID_LINES.search(line):
                            self.say(line[11:])
                        if self.job == "raids" and self.state != "stopping" and STAMP.match(line):
                            self.state = "paused" if "  paused" in line else "running"
            except OSError:
                pass  # (being written: next time)

    def start(self, what, name, note=""):
        with self.lock:
            if self.job or self.run.running() or raids_window():
                raise ValueError("Something is already running. Stop it first.")
            if what == "raids":
                only = name == "Guild boss only"
                if only and not guild_boss()["times"]:
                    raise ValueError("Fill in when the guild boss comes first: Settings, Guild boss.")
                self.dog = subprocess.Popen([loot.ahk_exe(), os.path.join(HERE, "ahk", "watchdog.ahk"), "--live", "--cycles", "0", "--max-hours", "0" if only else str(raid_hours())] + ["--guild-only"] * only + ["--old-aim"] * (not turn_aim()) + ["--gather"] * gather(),
                                            cwd=HERE)
                self.job, self.state, self.label = "raids", "running", "Guild boss only" if only else "Boss + raids"
                self.say("[app] starting: " + self.label)
                threading.Timer(1.5, front).start()
                return
            table = {"mining": launcher.MODES, "abyss": [("Abyss", ["abyss.py"])], "tool": launcher.TOOLS}.get(what, [])
            row = next((r for r in table if r[0] == name), None)
            if what == "tool" and name in OTHER:
                if name.startswith("Update") and is_git():
                    raise ValueError("This is the development folder: update it with git.")
                row = (name, OTHER[name] + ([str(note)[:500]] if name == "Send logs" else []))
            if row is None:
                raise ValueError("unknown thing to start")
            self.job, self.label = what, name
            self.state = "paused" if what == "mining" else "running"
            self.say(f"[app] starting: {name}")
            try:
                self.run.start((["forge_topdown.py"] if what == "mining" else []) + row[1], name not in OTHER or name == "Discord test message")
            except Exception:
                self.job, self.state = None, "stopped"
                raise
            if what == "abyss" or what == "tool" and name not in OTHER and "phone" not in name.lower():
                threading.Timer(0.6, front).start()  # these wait for Roblox to be in front

    def toggle(self):
        if self.job not in ("mining", "abyss"):
            raise ValueError("Only the mining and Abyss macros have Run / Pause here. For raids press F6 in the game.")
        was = self.state
        if self.run.send("toggle") and was == "paused":
            front()

    def stop(self):
        with self.lock:
            if self.job is None or self.state == "stopping":
                return
            self.state = "stopping"
            if self.job != "raids":
                self.run.stop()
                return
            h = raids_window()
            if h:
                user32.PostMessageW(wintypes.HWND(h), 0x5555, 0, 0)  # the same as its F8: it lets go of every key
            threading.Thread(target=self.stop_raids_hard, args=(self.dog, 40 if h else 0), daemon=True).start()

    def stop_raids_hard(self, dog, grace):
        end = time.time() + grace
        while time.time() < end:
            if not raids_window():
                break
            time.sleep(1)
        if dog is not None and dog.poll() is None:
            dog.terminate()  # first: it would start the macro again
        h = raids_window()
        if h and dog is not None:  # (one we didn't start is left alone)
            self.say("[app] the raids macro didn't stop by itself: ending it")
            pid = wintypes.DWORD()
            user32.GetWindowThreadProcessId(wintypes.HWND(h), ctypes.byref(pid))
            subprocess.run(["taskkill", "/F", "/PID", str(pid.value)], capture_output=True, creationflags=launcher.NO_WINDOW)
            for vk in (0x57, 0x41, 0x53, 0x44, 0x58, 0x5A, 0x31, 0x32):  # w a s d x z 1 2
                user32.keybd_event(vk, user32.MapVirtualKeyW(vk, 0), 2, 0)
            user32.mouse_event(0x0004 | 0x0010, 0, 0, 0, 0)  # both buttons up
        elif h:
            self.state = "running"
            self.say("[app] it is still running and wasn't started here: press F8 in the game")


def front():
    """Roblox to the front. (Windows only lets a program do that right after a key press, so press Alt.)"""
    user32.keybd_event(0x12, 0, 0, 0)
    launcher.roblox_to_front()
    user32.keybd_event(0x12, 0, 2, 0)


def guild_boss(new=None):
    """The guild boss's times on this PC's clock, and the loadouts for it and for after it (0 = don't change): guild_times.txt, read by ahk/guild.ahk and abyss.py.
    "utc 540" in it = how many minutes the clock was ahead of UTC when they were saved: in another time zone they are shown and used in the new local time."""
    path = os.path.join(DATA, "guild_times.txt")
    here = time.localtime().tm_gmtoff // 60
    if new is not None:
        times, boss, after = new.get("times"), new.get("boss"), new.get("after")
        if not isinstance(times, list) or len(times) > 24 or not all(isinstance(t, str) and re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", t) for t in times):
            raise ValueError("times like 20:00")
        if type(boss) is not int or type(after) is not int or not (0 <= boss <= 6 and 0 <= after <= 6):
            raise ValueError("a loadout from 1 to 6")
        os.makedirs(DATA, exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(",".join(sorted(set(times)) + [f"boss {boss}", f"after {after}", f"utc {here}"]))
    try:
        with open(path, encoding="utf-8") as f:
            text = f.read()
    except OSError:
        return {"times": [], "boss": 0, "after": 0}
    loadout = [int(m[1]) if (m := re.search(rf"(?i)\b{w} (\d)", text)) else old for w, old in (("boss", 1), ("after", 2))]  # (a file from before this setting: 1 and 2, as guild.ahk)
    shift = here - int(m[1]) if (m := re.search(r"(?i)\butc (-?\d+)", text)) else 0
    times = sorted((int(h) * 60 + int(m) + shift) % 1440 for h, m in re.findall(r"\b(\d{1,2}):(\d\d)", text))
    return {"times": [f"{t // 60:02}:{t % 60:02}" for t in times], "boss": loadout[0], "after": loadout[1]}


def is_git():
    return os.path.exists(os.path.join(HERE, ".git"))


def raid_hours():
    return launcher.load_prefs().get("raid_hours", 8)


def totem():
    return launcher.load_prefs().get("abyss_totem", "")   # the hotbar slot of the Vitality Totem, "" = none (read by abyss.py)


def gather():
    return launcher.load_prefs().get("raid_gather") is True   # (the new mode: only when you chose it)


def turn_aim():
    return launcher.load_prefs().get("raid_turn_aim") is not False   # (on unless you turned it off)


def newer():
    """The branch to update from when GitHub has another version of it than this one, else None."""
    try:
        with open(os.path.join(HERE, "installed.txt"), encoding="utf-8") as f:  # (written by update.py)
            branch, mine = f.read().split()
    except (OSError, ValueError):
        branch, mine = "main", ""
    branch = "dev" if branch == "dev" else "main"
    ask = urllib.request.Request(f"https://api.github.com/repos/{update.REPO}/commits/{branch}", headers={"Accept": "application/vnd.github.sha", "User-Agent": "forge-app"})
    try:
        with urllib.request.urlopen(ask, timeout=2) as r:
            new = r.read(100).decode("ascii", "replace").strip()
    except (OSError, http.client.HTTPException):
        return None  # (no internet: open what is here)
    return branch if re.fullmatch(r"[0-9a-f]{40}", new) and new != mine else None


def self_update(server):
    """Forge.exe gets the newest version before it opens, then starts again as that one."""
    if not getattr(sys, "frozen", False) or os.environ.get("FORGE_UPDATED") or is_git() or raids_window():
        return
    branch = newer()
    if not branch:
        return
    import tkinter
    job = subprocess.Popen([launcher.python_exe(), "update.py", branch], cwd=HERE, creationflags=launcher.NO_WINDOW, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    note, end = tkinter.Tk(), time.time() + 60
    note.title("Forge")
    note.configure(bg="#0b0908")
    tkinter.Label(note, text="Getting the newest version of Forge...", font=("Segoe UI", 13), bg="#0b0908", fg="#f0c574", padx=40, pady=28).pack()
    note.eval("tk::PlaceWindow . center")

    def wait():
        if job.poll() is None and time.time() < end:
            note.after(100, wait)
        else:
            note.destroy()
    wait()
    note.mainloop()
    if job.poll() is None:
        job.kill()  # (a very slow connection: it is still downloading, nothing was replaced yet)
        job.wait()
    if job.returncode == 0:
        server.server_close()  # (the new one needs the port)
        subprocess.Popen(program() + sys.argv[1:], cwd=HERE, env=dict(os.environ, FORGE_UPDATED="1"))  # (once: never a circle of updates)
        os._exit(0)


def version():
    try:
        with open(os.path.join(HERE, "CHANGELOG.md"), encoding="utf-8") as f:
            return next(ln.strip("# \n") for ln in f if ln.startswith("## "))
    except (OSError, StopIteration):
        return "unknown"


def discord(url):
    """Save (or with "" remove) the webhook link in notify.json, as launcher.pyw does. The page never gets it back."""
    if url and not re.fullmatch(r"https://(?:\w+\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+", url):
        raise ValueError("That isn't a Discord webhook link. It starts with https://discord.com/api/webhooks/")
    cfg = notify()
    cfg.pop("discord_webhook", None)
    if url:
        cfg["discord_webhook"] = url
        cfg.setdefault("stats_every_min", 60)
    with open(NOTIFY + ".new", "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2)
    os.replace(NOTIFY + ".new", NOTIFY)


def notify():
    try:
        with open(NOTIFY, encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {}


def program():
    """What starts this app: Forge.exe, or Python with this file."""
    return [sys.executable] if getattr(sys, "frozen", False) else [launcher.python_exe(windowless=True), os.path.abspath(__file__)]


def has_shortcut():
    return os.path.exists(os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Forge.lnk"))


def shortcut():
    """An icon on the desktop and one in the Start menu, so that nobody has to find this folder again."""
    exe, *args = program()
    env = dict(os.environ, FM_TARGET=exe, FM_ARGS=" ".join(f'"{a}"' for a in args), FM_HERE=os.path.dirname(exe) if not args else HERE, FM_ICON=ICON)
    ps = ("foreach($d in [Environment]::GetFolderPath('Desktop'),[Environment]::GetFolderPath('Programs')){$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'Forge.lnk'));"
          "$s.TargetPath=$env:FM_TARGET;$s.Arguments=$env:FM_ARGS;$s.WorkingDirectory=$env:FM_HERE;$s.IconLocation=$env:FM_ICON;$s.Save()}")
    r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env, capture_output=True, text=True,
                       creationflags=launcher.NO_WINDOW, timeout=30)
    if r.returncode or r.stderr.strip():
        raise RuntimeError("The shortcut couldn't be made: " + r.stderr.strip()[:300])


def has_ocr():
    """Windows' own text reading for English, which the raids macro and the loot pictures need."""
    return bool(glob.glob(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "OCR", "en-*")))


def add_ocr():
    """Ask Windows to download it (Windows shows its own question for administrator rights first)."""
    cmd = "Add-WindowsCapability -Online -Name 'Language.OCR~~~en-US~0.0.1.0'"
    subprocess.Popen(["powershell", "-NoProfile", "-Command", f'Start-Process powershell -Verb RunAs -ArgumentList \'-NoProfile -Command "{cmd.replace(chr(39), chr(39) * 2)}"\''],
                     creationflags=launcher.NO_WINDOW)


def restart():
    SERVER.shutdown()
    SERVER.server_close()  # (the new one needs the port)
    subprocess.Popen(program(), cwd=HERE)
    os._exit(0)


def settings():
    cfg = launcher.load_config()
    return [dict(id=f"{s}.{k}", value=cfg.get(s, {}).get(k, d), kind=kind, label=label) for s, k, d, kind, label in launcher.App.SETTINGS]


def save_setting(name, value):
    if name == "raid_hours":
        if not isinstance(value, int) or not 1 <= value <= 24:
            raise ValueError("a number of hours from 1 to 24")
        return launcher.save_prefs(dict(launcher.load_prefs(), raid_hours=value))
    if name == "raid_gather":
        return launcher.save_prefs(dict(launcher.load_prefs(), raid_gather=value is True))
    if name == "raid_turn_aim":
        return launcher.save_prefs(dict(launcher.load_prefs(), raid_turn_aim=value is True))
    if name == "abyss_totem":
        if value not in ("", *"1234567890"):
            raise ValueError("a hotbar slot from 1 to 0")
        return launcher.save_prefs(dict(launcher.load_prefs(), abyss_totem=value))
    if name == "guild_boss":
        return guild_boss(value if isinstance(value, dict) else {})
    row = next((r for r in launcher.App.SETTINGS if f"{r[0]}.{r[1]}" == name), None)
    if row is None:
        raise ValueError("unknown setting")
    kind = row[3]
    if kind == "bool":
        value = value is True
    elif kind == "int":
        value = int(value)
        if not 1 <= value <= 1440:
            raise ValueError("a number of minutes from 1 to 1440")
    elif kind == "key" and value not in launcher.KEYS or kind == "method" and value not in ("walk", "stash"):
        raise ValueError("not one of the choices")
    launcher.save_config({(row[0], row[1]): value})


BOSS_LINE = re.compile(r"^(\d{4}-\d\d-\d\d \d\d:\d\d:\d\d)  (?:boss: dead after (\d+) s|click (resurrection) stone at)", re.M)


def boss_log():
    """From raids.log: [[time, seconds]] of the bosses killed, and the times it used a resurrection stone."""
    try:
        with open(RAIDLOG, encoding="utf-8", errors="replace") as f:
            found = BOSS_LINE.findall(f.read())
    except OSError:
        found = []
    return {"bosses": [[t, int(s)] for t, s, r in found if not r], "revives": [t for t, _, r in found if r]}


def read_csv(path, names=None):
    try:
        with open(path, encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f, names))
    except OSError:
        return []


LOOT_LOCK = threading.Lock()


def read_loot():
    with LOOT_LOCK:  # one reader: two would read the same picture twice
        return loot.update()


def save_goal(arg):
    """The raids stop by themselves once these ores are there (raid_report.py goal). Without ores: no goal, they go on."""
    need, have = arg.get("need") or {}, arg.get("have") or {}
    if not all(isinstance(d, dict) and all(isinstance(n, (int, float)) and 0 <= n < 1e9 for n in d.values()) for d in (need, have)):
        raise ValueError("that isn't a list of ores")
    if need:
        return raid_report.write("goal.json", {"name": str(arg.get("name", ""))[:80], "need": need, "have": have, "follow": arg.get("follow") is True,
                                               "at": time.strftime("%Y-%m-%d %H:%M:%S")})
    if os.path.exists(raid_report.path("goal.json")):
        os.remove(raid_report.path("goal.json"))


def icon(name):
    """A picture from the wiki, fetched once and then kept on this PC."""
    if not re.fullmatch(r"[\w '().,&!+-]+\.(png|jpg|gif|webp)", name, re.I):
        return None
    path = os.path.join(APP, name)  # our own, for what the wiki has no picture of
    if not os.path.exists(path):
        path = os.path.join(DATA, "icons256", name)
    if not os.path.exists(path):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        url = "https://forgewiki.org/wiki/Special:FilePath/" + urllib.parse.quote(name) + "?width=256"
        try:
            with ICON_LOCK, urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "forge-app-data/1.0"}), timeout=15) as r:
                body = r.read(2_000_000) if r.headers.get("Content-Type", "").startswith("image/") else b""
        except OSError:
            return None  # offline, or no such picture: the page shows the name's first letter
        with open(path + ".new", "wb") as f:
            f.write(body)
        os.replace(path + ".new", path)
    with open(path, "rb") as f:
        return f.read() or None


ICON_LOCK = threading.Semaphore(2)
MACRO = SERVER = None


class Handler(http.server.BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def reply(self, body, kind="application/json", code=200, cache="no-store"):
        if not isinstance(body, bytes):
            body = json.dumps(body, ensure_ascii=False).encode()
        self.send_response(code)
        self.send_header("Content-Type", kind + ("; charset=utf-8" if kind.startswith(("text", "application")) else ""))
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", cache)
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def ours(self):
        """Asked for by this PC under its own name (not through another website's name for 127.0.0.1)."""
        if self.headers.get("Host") in (f"127.0.0.1:{PORT}", f"localhost:{PORT}"):
            return True
        self.reply({"error": "no"}, code=403)
        return False

    def do_GET(self):
        if not self.ours():
            return
        url = urllib.parse.urlparse(self.path)
        path = urllib.parse.unquote(url.path)
        if path.startswith("/api/"):
            return self.api(path[5:], dict(urllib.parse.parse_qsl(url.query)))
        if path.startswith("/icon/"):
            body = icon(path[6:])
            if body is None:
                return self.reply(b"", "image/png", 404, "max-age=600")
            return self.reply(body, mimetypes.guess_type(path)[0] or "image/png", cache="max-age=604800")
        name = path.lstrip("/") or "index.html"
        full = os.path.join(APP, name)
        if not re.fullmatch(r"[\w-]+\.(html|js|css|json|png|woff2)", name) or not os.path.isfile(full):
            return self.reply(b"not found", "text/plain", 404)
        with open(full, "rb") as f:
            body = f.read()
        if name == "index.html":
            body = body.replace(b"__TOKEN__", TOKEN.encode())
        kind = {"html": "text/html", "js": "text/javascript", "css": "text/css", "json": "application/json", "png": "image/png", "woff2": "font/woff2"}[name.rsplit(".", 1)[1]]
        self.reply(body, kind)

    def do_POST(self):
        if not self.ours():
            return
        size = int(self.headers.get("Content-Length") or 0)
        if size > 5_000_000:
            self.close_connection = True
            return self.reply({"error": "too big"}, code=413)
        body = self.rfile.read(size)
        try:
            self.api(urllib.parse.urlparse(self.path).path[5:], json.loads(body or b"{}"), post=True)
        except ValueError as ex:
            self.reply({"error": str(ex)}, code=400)

    def api(self, name, arg, post=False):
        if not secrets.compare_digest(self.headers.get("X-Forge") or "", TOKEN):
            return self.reply({"error": "This window is from before the app was restarted. Reload it (F5)."}, code=403)
        try:
            self.reply(self.answer(name, arg, post))
        except (ValueError, RuntimeError, OSError, StopIteration) as ex:
            self.reply({"error": str(ex) or type(ex).__name__}, code=400)

    def answer(self, name, arg, post):
        if post:
            if name == "start":
                MACRO.start(arg.get("what"), arg.get("name"), arg.get("note", ""))
            elif name == "toggle":
                MACRO.toggle()
            elif name == "stop":
                MACRO.stop()
            elif name == "setting":
                save_setting(arg.get("id"), arg.get("value"))
            elif name == "store":
                if not isinstance(arg.get("items"), list) or not isinstance(arg.get("setups"), list):
                    raise ValueError("that isn't the app's gear")
                os.makedirs(DATA, exist_ok=True)
                with open(STORE + ".new", "w", encoding="utf-8") as f:
                    json.dump(arg, f, ensure_ascii=False)
                if os.path.exists(STORE):
                    os.replace(STORE, STORE + ".bak")
                os.replace(STORE + ".new", STORE)
            elif name == "goal":
                save_goal(arg)
            elif name == "discord":
                discord(str(arg.get("url", "")).strip())
            elif name == "shortcut":
                shortcut()
            elif name == "ocr":
                add_ocr()
            elif name == "restart":
                if MACRO.job:
                    raise ValueError("Something is still running. Stop it first.")
                threading.Timer(0.3, restart).start()  # (after this answer)
            elif name == "logs":
                launcher.open_path(DATA)
            else:
                raise ValueError("no such thing")
            return {"ok": True}
        if name == "state":
            since = int(arg.get("since", 0))
            MACRO.asked = True
            return {"job": MACRO.job, "state": MACRO.state, "label": MACRO.label, "updated": MACRO.updated, "lines": [x for x in list(MACRO.lines) if x[0] > since]}
        if name == "store":
            for p in (STORE, STORE + ".bak"):
                try:
                    with open(p, encoding="utf-8") as f:
                        return json.load(f)
                except FileNotFoundError:
                    continue
                except ValueError:
                    continue  # damaged: the one before it
            return {}
        if name == "setup":
            return {"modes": [[m[0], m[2]] for m in launcher.MODES], "tools": [[t[0], t[2]] for t in launcher.TOOLS], "settings": settings(),
                    "keys": launcher.KEYS, "raid_hours": raid_hours(), "raid_turn_aim": turn_aim(), "raid_gather": gather(), "guild_boss": guild_boss(), "abyss_totem": totem(), "discord": bool(notify().get("discord_webhook")), "git": is_git(), "version": version(), "ocr": has_ocr(), "shortcut": has_shortcut(), "exe": getattr(sys, "frozen", False)}
        if name == "loot":
            s = read_loot()
            return {"raids": s["raids"], "eclipse": s["eclipse"], "stash": s.get("stash"), "problem": s.get("problem"), "goal": raid_report.read("goal.json") or None}
        if name == "stats":
            return {"raids": read_csv(os.path.join(DATA, "raid_stats.csv"),
                                      ["time", "cycle", "raid", "variant", "result", "secs", "wave8", "wave9", "wave10"]),
                    "mining": read_csv(os.path.join(HERE, "runs.csv")), **boss_log()}
        raise ValueError("no such thing")


class Guid(ctypes.Structure):
    _fields_ = [("a", wintypes.DWORD), ("b", wintypes.WORD), ("c", wintypes.WORD), ("d", ctypes.c_ubyte * 8)]


class PropKey(ctypes.Structure):
    _fields_ = [("fmtid", Guid), ("pid", wintypes.DWORD)]


class PropText(ctypes.Structure):  # a PROPVARIANT that holds text
    _fields_ = [("vt", wintypes.WORD), ("reserved", wintypes.WORD * 3), ("text", wintypes.LPCWSTR), ("rest", ctypes.c_void_p)]


def pin_as_forge(hwnd):
    """Pinned to the taskbar, the window is Forge (name, icon, what it starts). Without this Windows pins the program that runs it: Python."""
    ctypes.windll.ole32.CoInitialize(None)
    store, iid = ctypes.c_void_p(), Guid(0x886D8EEB, 0x8CF2, 0x4446, (ctypes.c_ubyte * 8)(0x8D, 0x02, 0xCD, 0xBA, 0x1D, 0xBD, 0xCF, 0x99))
    if ctypes.windll.shell32.SHGetPropertyStoreForWindow(wintypes.HWND(hwnd), ctypes.byref(iid), ctypes.byref(store)):
        return
    calls = ctypes.cast(ctypes.cast(store, ctypes.POINTER(ctypes.c_void_p))[0], ctypes.POINTER(ctypes.c_void_p))  # IPropertyStore: 2 Release, 6 SetValue, 7 Commit
    put = ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p, ctypes.POINTER(PropKey), ctypes.POINTER(PropText))(calls[6])
    app = Guid(0x9F4C2855, 0x9F79, 0x4B39, (ctypes.c_ubyte * 8)(0xA8, 0xD0, 0xE1, 0xD4, 0x2D, 0xE1, 0xD5, 0xF3))  # System.AppUserModel
    for pid, text in ((2, subprocess.list2cmdline(program())), (4, "Forge"), (3, ICON + ",0"), (5, APP_ID)):  # what it starts, name, icon; the id last: from then on they count
        put(store, PropKey(app, pid), PropText(31, text=text))  # 31 = VT_LPWSTR
    for n in (7, 2):
        ctypes.WINFUNCTYPE(ctypes.c_long, ctypes.c_void_p)(calls[n])(store)


def window(url):
    """The app's own window; True once it has been closed (without pywebview an Edge window, without Edge a browser tab: those don't wait)."""
    frozen = getattr(sys, "frozen", False)
    try:
        import webview
        if not frozen:  # (Forge.exe is pinned as itself)
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(APP_ID)
        w = webview.create_window("Forge", url, width=1400, height=900, min_size=(900, 600), background_color="#0b0908")
        if not frozen:
            w.events.shown += lambda: pin_as_forge(w.native.Handle.ToInt64())
        webview.start(gui="edgechromium", private_mode=False, storage_path=os.path.join(DATA, "app_window"), icon=ICON)
        return True
    except ImportError:
        if not frozen:  # for the next time; not in requirements.txt: a Python it doesn't fit would then get none of the macro's packages
            subprocess.Popen([launcher.python_exe(windowless=True), "-m", "pip", "install", "pywebview"], creationflags=launcher.NO_WINDOW)
    for base in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles")):
        exe = os.path.join(base or "", r"Microsoft\Edge\Application\msedge.exe")
        if os.path.exists(exe):
            subprocess.Popen([exe, "--app=" + url, "--user-data-dir=" + os.path.join(DATA, "app_window"), "--no-first-run",
                              "--no-default-browser-check", "--window-size=1400,900"])
            return
    webbrowser.open(url)


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False  # (on Windows True would let a second copy take the same port)
    daemon_threads = True
    request_queue_size = 64  # (a page asks for its files all at once; with the normal 5 Windows refuses some of them)


def own_window():
    """The app's window that is open now, or None. Not just any with this title: Alt+Tab keeps an unseen one of Explorer's after ours is closed."""
    find, name, h = user32.FindWindowExW, ctypes.create_unicode_buffer(64), None
    find.restype, find.argtypes = wintypes.HWND, [wintypes.HWND, wintypes.HWND, wintypes.LPCWSTR, wintypes.LPCWSTR]
    while h := find(None, h, None, "Forge"):
        user32.GetClassNameW(wintypes.HWND(h), name, 64)
        if name.value.startswith(("Chrome_WidgetWin", "WindowsForms")) and user32.IsWindowVisible(wintypes.HWND(h)):
            return h


def main():
    global MACRO, SERVER
    url = f"http://127.0.0.1:{PORT}/"
    try:
        server = Server(("127.0.0.1", PORT), Handler)
    except OSError:
        h = own_window()
        if h:  # it's running already: just show it
            user32.ShowWindow(wintypes.HWND(h), 9)  # SW_RESTORE
            user32.SetForegroundWindow(wintypes.HWND(h))
        else:
            window(url)  # (its window was closed while a macro runs)
        return
    self_update(server)
    MACRO, SERVER = Macro(), server
    if "--no-window" in sys.argv:
        server.serve_forever()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    quiet = QUIET_S - 10 if window(url) else 0  # (10 s: a page that is still open somewhere asks within that time)
    MACRO.asked = False
    while quiet < QUIET_S or MACRO.job:  # (a closed window doesn't stop a running macro: its stop button and its log need us)
        time.sleep(5)
        quiet = 0 if MACRO.asked else quiet + 5  # counted in turns, so a PC that slept doesn't look like a closed window
        MACRO.asked = False


if __name__ == "__main__":
    main()
