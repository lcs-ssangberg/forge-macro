"""Forge macro launcher: one window to start the macro in any mode, run the tests, send logs,
update, and change the main settings - no .bat files or command lines needed.

    double-click launcher.pyw            (or "Forge Macro launcher.bat")

The macro runs exactly as from the .bat files; this window only starts it and shows what it
prints. F6 / F8 keep working as always, the Run/Pause and Stop buttons do the same."""
import ctypes
import json
import os
import queue
import re
import subprocess
import sys
import threading
import time
import tkinter as tk
from tkinter import messagebox, simpledialog, ttk

HERE = os.path.dirname(os.path.abspath(__file__))
CONFIG = os.path.join(HERE, "config.json")
DATA = os.path.join(os.environ.get("LOCALAPPDATA") or HERE, "ForgeMacro")
PREFS = os.path.join(DATA, "launcher.json")
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW: no black console window for the macro
MAX_LINES = 4000

MODES = [
    ("Ore hunt", ["--ore-hunt"], "Yellow rocks are mined to half health and finished only when a wanted "
                                 "ore shows on them. Grey rocks are mined as usual."),
    ("Mine everything", ["--all"], "Mines every rock, yellow Eclipse rocks first, and sells when full."),
    ("Moon rocks only", ["--moon-only"], "Mines only the grey Moon rocks and leaves the yellow ones for you."),
    ("Mine + record ores", ["--all", "--record-ores"], "Mines everything and saves close-ups of every yellow "
                                                       "rock (for checking the ore colours)."),
]

TOOLS = [
    ("Read my inventory", ["forge_topdown.py", "--read-stash"],
     "Opens the inventory, scrolls through it and closes it again (about 15 seconds). It clicks no items. The app then shows what you have."),
    ("Test selling", ["forge_topdown.py", "--test-sell"],
     "One selling trip from where you stand, the way the settings say (gamepass or walking)."),
    ("Test selling at Greedy Cey", ["forge_topdown.py", "--test-sell", "--walk"],
     "One selling trip walking to Greedy Cey, even if you have the gamepass."),
    ("Test what it sees", ["forge_topdown.py", "--test"],
     "Only watches (no keys or clicks) and saves topdown_debug.png every second. Stop when done."),
    ("Teach the break sound", ["forge_topdown.py", "--learn-break"],
     "Records while you mine a rock until it breaks, to learn the sound of a rock breaking."),
    ("Set up phone messages", ["forge_topdown.py", "--setup-phone"],
     "Makes a private ntfy topic and sends a test message. Follow what it prints."),
]

KEYS = [f"f{i}" for i in range(1, 13)]


# ----------------------------------------------------------------------------- config.json
# Settings are saved by changing just the values in the text, so the file keeps its layout,
# and the result is checked to read back exactly as intended before it is written.

_SCALAR = r'"(?:[^"\\]|\\.)*"|-?\d+(?:\.\d+)?(?:[eE][-+]?\d+)?|true|false|null'


def _depths(text, start, end):
    """For each position in text[start:end]: how deep in {}/[] it is (0 = the block's own level),
    or -1 inside a string."""
    out, depth, in_str, esc = [], 0, False, False
    for ch in text[start:end]:
        if in_str:
            out.append(-1)
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
            continue
        if ch == '"':
            in_str = True
            out.append(depth)
            continue
        if ch in "}]":
            depth -= 1
        out.append(depth)
        if ch in "{[":
            depth += 1
    return out


def _block(text, section):
    """(start, end) of the inside of the {...} of a top-level section (None = the whole file)."""
    top = text.index("{") + 1
    end_all = text.rindex("}")
    if section is None:
        return top, end_all
    d = _depths(text, top, end_all)
    for m in re.finditer(r'"%s"\s*:\s*\{' % re.escape(section), text[top:end_all]):
        if d[m.start()] == 0:
            start = top + m.end()
            inner = _depths(text, start, end_all)
            for i, v in enumerate(inner):
                if v == -1 and text[start + i] == "}":  # the } that closes this block
                    return start, start + i
            break
    raise KeyError(section)


def set_value(text, section, key, value):
    """text with section.key set to value; a missing key is added at the start of the section."""
    s, e = _block(text, section)
    d = _depths(text, s, e)
    val = json.dumps(value)
    for m in re.finditer(r'"%s"\s*:\s*(%s)' % (re.escape(key), _SCALAR), text[s:e]):
        if d[m.start()] == 0:
            return text[:s + m.start(1)] + val + text[s + m.end(1):]
    nl = "\r\n" if "\r\n" in text else "\n"
    ind = re.search(r'\n([ \t]*)"', text[s:e])
    sep = (nl + ind.group(1)) if ind else " "
    return text[:s] + f'{sep}"{key}": {val},' + text[s:]


def load_config(path=None):
    with open(path or CONFIG, "rb") as f:
        return json.loads(f.read().decode("utf-8-sig"))


def save_config(changes, path=None):
    """changes: {(section, key): value}. Raises if the file wouldn't read back as intended."""
    path = path or CONFIG
    with open(path, "rb") as f:
        raw = f.read().decode("utf-8-sig")  # (written back without a BOM)
    text, want = raw, json.loads(raw)
    for (section, key), value in changes.items():
        text = set_value(text, section, key, value)
        (want if section is None else want[section])[key] = value
    if json.loads(text) != want:
        raise ValueError("the settings didn't read back as intended - nothing was saved")
    if text == raw:
        return False
    tmp = path + ".new"
    with open(tmp, "wb") as f:
        f.write(text.encode("utf-8"))
    os.replace(tmp, path)
    return True


def load_prefs():
    try:
        with open(PREFS, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def save_prefs(prefs):
    try:
        os.makedirs(DATA, exist_ok=True)
        with open(PREFS + ".new", "w", encoding="utf-8") as f:
            json.dump(prefs, f)
        os.replace(PREFS + ".new", PREFS)   # (a crash halfway can't leave a broken file)
    except OSError:
        pass


# ----------------------------------------------------------------------------- running things

def python_exe(windowless=False):
    """python.exe for the macro (its output comes to this window); pythonw.exe for shortcuts."""
    d, name = os.path.split(sys.executable)
    want = "pythonw.exe" if windowless else "python.exe"
    p = os.path.join(d, want)
    return p if os.path.isfile(p) else sys.executable


class Runner:
    """Runs one program at a time and passes what it prints to on_line (from a thread)."""

    def __init__(self, lines):
        self.lines = lines  # queue of (kind, text)
        self.proc = None
        self.controllable = False  # forge_topdown.py --launcher listens for toggle/quit

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, args, controllable):
        env = dict(os.environ, PYTHONIOENCODING="utf-8", PYTHONUNBUFFERED="1")
        cmd = [python_exe(), "-u"] + args + (["--launcher"] if controllable else [])
        self.controllable = controllable
        self.proc = subprocess.Popen(cmd, cwd=HERE, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                     stderr=subprocess.STDOUT, creationflags=NO_WINDOW, env=env,
                                     text=True, encoding="utf-8", errors="replace", bufsize=1)
        proc = self.proc

        def read():
            for line in proc.stdout:
                self.lines.put(("line", line.rstrip("\r\n")))
                if "ModuleNotFoundError" in line:
                    # the packages went into another Python (two installed; a double-clicked .pyw
                    # can pick a different one than 'python' in a terminal): name this one
                    self.lines.put(("line", "[launcher] This Python is missing a package. Open a terminal "
                                    f'in this folder and run:  & "{python_exe()}" -m pip install -r requirements.txt'))
            proc.wait()
            self.lines.put(("exit", proc.returncode))
        threading.Thread(target=read, daemon=True).start()

    def send(self, cmd):
        if self.running() and self.controllable:
            try:
                self.proc.stdin.write(cmd + "\n")
                self.proc.stdin.flush()
                return True
            except OSError:
                pass
        return False

    def stop(self, grace_s=20):
        """Ask nicely (lets go of every key, saves the stats); end it only if it doesn't stop."""
        if not self.running():
            return
        proc = self.proc
        if not self.send("quit"):
            proc.terminate()
            return

        def later():
            try:
                proc.wait(grace_s)
            except subprocess.TimeoutExpired:
                self.lines.put(("line", f"[launcher] it didn't stop in {grace_s}s - ending it"))
                proc.terminate()
        threading.Thread(target=later, daemon=True).start()


def roblox_to_front():
    """Bring the Roblox window forward (allowed: this window was just clicked)."""
    try:
        u = ctypes.windll.user32
        hwnd = u.FindWindowW(None, "Roblox")
        if hwnd:
            if u.IsIconic(hwnd):
                u.ShowWindow(hwnd, 9)  # SW_RESTORE
            u.SetForegroundWindow(hwnd)
            return True
    except Exception:
        pass
    return False


def open_path(folder):
    os.makedirs(folder, exist_ok=True)
    os.startfile(folder)


# ----------------------------------------------------------------------------- the window

class App:
    def __init__(self, root):
        self.root = root
        self.q = queue.Queue()
        self.run = Runner(self.q)
        self.job = None  # what is running: "macro", "tool", "logs", "update"
        self.state = "stopped"
        self.prefs = load_prefs()
        self.zip_path = None
        try:
            self.cfg = load_config()
        except Exception as ex:
            messagebox.showerror("Forge macro", f"config.json can't be read:\n{ex}")
            self.cfg = {}
        root.title("Forge macro")
        root.geometry(self.prefs.get("geometry", "900x680"))
        root.minsize(720, 520)
        root.protocol("WM_DELETE_WINDOW", self.on_close)
        style = ttk.Style()
        if "vista" in style.theme_names():
            style.theme_use("vista")
        style.configure("Status.TLabel", font=("Segoe UI", 11, "bold"))
        style.configure("Big.TButton", font=("Segoe UI", 10, "bold"), padding=(14, 6))
        style.configure("Note.TLabel", foreground="#5f5e57")

        nb = ttk.Notebook(root)
        nb.pack(fill="both", expand=True, padx=8, pady=(8, 0))
        self.tab_run = ttk.Frame(nb, padding=10)
        self.tab_tools = ttk.Frame(nb, padding=10)
        self.tab_settings = ttk.Frame(nb, padding=10)
        nb.add(self.tab_run, text="  Run  ")
        nb.add(self.tab_tools, text="  Tools  ")
        nb.add(self.tab_settings, text="  Settings  ")
        self.build_run()
        self.build_tools()
        self.build_settings()
        self.build_output()
        self.set_state("stopped")
        root.after(100, self.poll)

    # --- run tab
    def build_run(self):
        f = self.tab_run
        ttk.Label(f, text="Mode", style="Status.TLabel").grid(row=0, column=0, sticky="w")
        self.mode = tk.StringVar(value=self.prefs.get("mode", MODES[0][0]))
        if self.mode.get() not in [m[0] for m in MODES]:
            self.mode.set(MODES[0][0])
        self.mode_buttons = []
        for i, (name, _, desc) in enumerate(MODES):
            rb = ttk.Radiobutton(f, text=name, value=name, variable=self.mode)
            rb.grid(row=1 + i, column=0, sticky="w", pady=1)
            ttk.Label(f, text=desc, style="Note.TLabel", wraplength=560).grid(row=1 + i, column=1, sticky="w",
                                                                             padx=(12, 0))
            self.mode_buttons.append(rb)
        bar = ttk.Frame(f)
        bar.grid(row=10, column=0, columnspan=2, sticky="w", pady=(12, 4))
        keys = self.cfg.get("hotkeys", {})
        self.k_toggle = keys.get("toggle", "f6").upper()
        self.k_quit = keys.get("quit", "f8").upper()
        self.b_start = ttk.Button(bar, text="Start", style="Big.TButton", command=self.start_macro)
        self.b_pause = ttk.Button(bar, text=f"Run / Pause  ({self.k_toggle})", style="Big.TButton",
                                  command=self.toggle)
        self.b_stop = ttk.Button(bar, text=f"Stop  ({self.k_quit})", style="Big.TButton", command=self.stop)
        for b in (self.b_start, self.b_pause, self.b_stop):
            b.pack(side="left", padx=(0, 8))
        self.status = ttk.Label(f, text="", style="Status.TLabel")
        self.status.grid(row=11, column=0, columnspan=2, sticky="w", pady=(6, 0))
        self.hint = ttk.Label(f, text="", style="Note.TLabel", wraplength=820)
        self.hint.grid(row=12, column=0, columnspan=2, sticky="w")
        f.columnconfigure(1, weight=1)

    # --- tools tab
    def build_tools(self):
        f = self.tab_tools
        self.tool_buttons = []
        r = 0
        for name, args, desc in TOOLS:
            b = ttk.Button(f, text=name, width=28, command=lambda n=name, a=args: self.start_tool(n, a))
            b.grid(row=r, column=0, sticky="w", pady=2)
            ttk.Label(f, text=desc, style="Note.TLabel", wraplength=560).grid(row=r, column=1, sticky="w",
                                                                             padx=(12, 0))
            self.tool_buttons.append(b)
            r += 1
        ttk.Separator(f).grid(row=r, column=0, columnspan=2, sticky="ew", pady=8)
        r += 1
        rows = [
            ("Set up Discord messages", self.setup_discord,
             "Paste a Discord channel's webhook link: the same messages as the phone ones go "
             "there (works with or without the phone app). Sends a test message.", True),
            ("Export logs", self.export_logs,
             "Puts the newest logs and problem screenshots in one zip on your Desktop, to send to "
             "whoever is helping you.", True),
            ("Send logs", self.send_logs,
             "The same zip, sent straight to the macro maker's Discord channel (asks for your name "
             "and what went wrong first).", True),
            ("Open logs folder", lambda: open_path(os.path.join(DATA, "logs")),
             "Every run's text log.", False),
            ("Open problem screenshots", lambda: open_path(os.path.join(DATA, "problems")),
             "Screenshots from around each problem the macro had.", False),
            ("Update", lambda: self.update("main"),
             "Downloads the newest version. Your settings and files are kept.", True),
            ("Update to the test version", lambda: self.update("dev"),
             "The newest changes that are still being tested (dev).", True),
            ("Make a desktop shortcut", self.make_shortcut,
             "A \"Forge Macro\" icon on your Desktop that opens this window.", False),
        ]
        for name, fn, desc, busy in rows:
            b = ttk.Button(f, text=name, width=28, command=fn)
            b.grid(row=r, column=0, sticky="w", pady=2)
            ttk.Label(f, text=desc, style="Note.TLabel", wraplength=560).grid(row=r, column=1, sticky="w",
                                                                             padx=(12, 0))
            if busy:
                self.tool_buttons.append(b)
            r += 1
        f.columnconfigure(1, weight=1)

    # --- settings tab
    SETTINGS = [  # (section, key, default, kind, label)
        ("topdown_sell", "method", "walk", "method", "How to sell"),
        ("topdown_sell", "stash_fallback_walk", True, "bool",
         "If selling through the stash fails, walk to Greedy Cey instead"),
        ("topdown_sell", "read_stash", True, "bool",
         "After selling through the stash, read what is left in it for the app (at most every 15 minutes)"),
        ("topdown", "hunt_aidaite", True, "bool", "Ore hunt: finish rocks with Aidaite"),
        ("topdown", "hunt_fireatackkite", True, "bool", "Ore hunt: finish rocks with Fireatackkite"),
        ("topdown", "hunt_ghost", True, "bool",
         "Ore hunt: finish rocks with Ewalkerite (zooms in on white ores to check)"),
        ("topdown", "hunt_other", True, "bool",
         "Ore hunt: finish rocks with any other violet/pink ore (Invertite...)"),
        ("topdown", "notify_kept", True, "bool",
         "Phone message when the ore hunt keeps a rock (needs phone messages set up)"),
        ("topdown", "use_map", True, "bool",
         "Use the rock-spot map (ignore things that aren't where rocks grow)"),
        ("topdown", "sprint", False, "bool", "Sprint (hold Shift) on long walks"),
        ("topdown", "stats_every_min", 10, "int", "Print the stats every ... minutes"),
        ("hotkeys", "toggle", "f6", "key", "Run / pause key"),
        ("hotkeys", "quit", "f8", "key", "Quit key"),
    ]

    def build_settings(self):
        f = self.tab_settings
        self.svars = {}
        r = 0
        for section, key, default, kind, label in self.SETTINGS:
            cur = self.cfg.get(section, {}).get(key, default)
            if kind == "bool":
                v = tk.BooleanVar(value=bool(cur))
                ttk.Checkbutton(f, text=label, variable=v).grid(row=r, column=0, columnspan=3, sticky="w", pady=2)
            elif kind == "method":
                v = tk.StringVar(value=cur if cur in ("walk", "stash") else "walk")
                ttk.Label(f, text=label).grid(row=r, column=0, sticky="w", pady=2)
                ttk.Radiobutton(f, text="Walk to Greedy Cey", value="walk", variable=v).grid(row=r, column=1,
                                                                                         sticky="w")
                ttk.Radiobutton(f, text="Stash gamepass (T menu)", value="stash", variable=v).grid(
                    row=r, column=2, sticky="w")
            elif kind == "int":
                v = tk.StringVar(value=str(cur))
                ttk.Label(f, text=label).grid(row=r, column=0, sticky="w", pady=2)
                ttk.Spinbox(f, from_=1, to=240, width=6, textvariable=v).grid(row=r, column=1, sticky="w")
            else:  # key
                v = tk.StringVar(value=str(cur).lower())
                ttk.Label(f, text=label).grid(row=r, column=0, sticky="w", pady=2)
                ttk.Combobox(f, values=KEYS, width=6, textvariable=v, state="readonly").grid(row=r, column=1,
                                                                                            sticky="w")
            self.svars[(section, key)] = (v, kind, default)
            r += 1
        bar = ttk.Frame(f)
        bar.grid(row=r, column=0, columnspan=3, sticky="w", pady=(14, 4))
        ttk.Button(bar, text="Save", style="Big.TButton", command=self.save_settings).pack(side="left", padx=(0, 8))
        ttk.Button(bar, text="Undo changes", command=self.reload_settings).pack(side="left")
        self.settings_note = ttk.Label(f, text="Changes are used the next time you press Start. Everything "
                                               "else is in config.json.", style="Note.TLabel")
        self.settings_note.grid(row=r + 1, column=0, columnspan=3, sticky="w")
        f.columnconfigure(2, weight=1)

    def reload_settings(self):
        try:
            self.cfg = load_config()
        except Exception as ex:
            messagebox.showerror("Forge macro", f"config.json can't be read:\n{ex}")
            return
        for (section, key), (v, kind, default) in self.svars.items():
            cur = self.cfg.get(section, {}).get(key, default)
            v.set(bool(cur) if kind == "bool" else str(cur).lower() if kind == "key" else str(cur))
        self.settings_note.config(text="Settings read from config.json.")

    def save_settings(self):
        changes = {}
        for (section, key), (v, kind, default) in self.svars.items():
            val = v.get()
            if kind == "int":
                try:
                    val = int(val)
                    if not 1 <= val <= 240:
                        raise ValueError
                except ValueError:
                    messagebox.showerror("Forge macro", "The stats minutes must be a whole number from 1 to 240.")
                    return
            changes[(section, key)] = val
        if changes[("hotkeys", "toggle")] == changes[("hotkeys", "quit")]:
            messagebox.showerror("Forge macro", "The run/pause key and the quit key must be different.")
            return
        # only write what differs from the file (a key that isn't in the file and is at its default
        # is left out, so the file isn't changed for nothing)
        cfg = load_config()
        diff = {k: val for k, val in changes.items()
                if cfg.get(k[0], {}).get(k[1], self.svars[k][2]) != val}
        try:
            changed = save_config(diff) if diff else False
        except Exception as ex:
            messagebox.showerror("Forge macro", f"Couldn't save the settings:\n{ex}")
            return
        self.cfg = load_config()
        keys = self.cfg.get("hotkeys", {})
        self.k_toggle, self.k_quit = keys.get("toggle", "f6").upper(), keys.get("quit", "f8").upper()
        self.b_pause.config(text=f"Run / Pause  ({self.k_toggle})")
        self.b_stop.config(text=f"Stop  ({self.k_quit})")
        if not changed:
            note = "Nothing to change."
        elif self.job == "macro" and self.run.running():
            note = "Saved. The macro that's running now keeps the old settings until you Start it again."
        else:
            note = "Saved."
        self.settings_note.config(text=note)

    # --- output
    def build_output(self):
        f = ttk.Frame(self.root, padding=(8, 6, 8, 8))
        f.pack(fill="both", expand=True)
        top = ttk.Frame(f)
        top.pack(fill="x")
        ttk.Label(top, text="What the macro says").pack(side="left")
        ttk.Button(top, text="Clear", command=lambda: self.clear_output()).pack(side="right")
        self.autoscroll = tk.BooleanVar(value=True)
        ttk.Checkbutton(top, text="Follow", variable=self.autoscroll).pack(side="right", padx=8)
        box = ttk.Frame(f)
        box.pack(fill="both", expand=True, pady=(4, 0))
        self.out = tk.Text(box, height=14, wrap="none", font=("Consolas", 9), state="disabled",
                           background="#1b1a18", foreground="#ecebe6", insertbackground="#ecebe6")
        sy = ttk.Scrollbar(box, orient="vertical", command=self.out.yview)
        sx = ttk.Scrollbar(box, orient="horizontal", command=self.out.xview)
        self.out.configure(yscrollcommand=sy.set, xscrollcommand=sx.set)
        self.out.grid(row=0, column=0, sticky="nsew")
        sy.grid(row=0, column=1, sticky="ns")
        sx.grid(row=1, column=0, sticky="ew")
        box.rowconfigure(0, weight=1)
        box.columnconfigure(0, weight=1)
        self.out.tag_configure("me", foreground="#e5a35c")
        self.out.tag_configure("bad", foreground="#ff8a7a")

    def clear_output(self):
        self.out.configure(state="normal")
        self.out.delete("1.0", "end")
        self.out.configure(state="disabled")

    def say(self, text, tag=None):
        self.out.configure(state="normal")
        self.out.insert("end", text + "\n", tag or ())
        n = int(self.out.index("end-1c").split(".")[0])
        if n > MAX_LINES:
            self.out.delete("1.0", f"{n - MAX_LINES}.0")
        self.out.configure(state="disabled")
        if self.autoscroll.get():
            self.out.see("end")

    # --- states
    def set_state(self, state, text=None):
        self.state = state
        busy = self.run.running()
        texts = {
            "stopped": ("Not running", "Pick a mode and press Start. It starts paused: then press Run / Pause "
                                       f"(or {self.k_toggle} in Roblox). Roblox must stay in front while it runs."),
            "paused": ("Paused", f"Press Run / Pause (or {self.k_toggle} in Roblox) to go. Roblox is brought to the "
                                 "front for you."),
            "running": ("Running", f"Keep Roblox in front. {self.k_toggle} pauses, {self.k_quit} quits."),
            "stopping": ("Stopping...", "Letting go of the keys and saving the stats."),
            "tool": (text or "Working...", "Stop ends it."),
        }
        title, hint = texts[state]
        self.status.config(text=title)
        self.hint.config(text=hint)
        macro = self.job == "macro" and busy
        self.b_start.config(state="disabled" if busy else "normal")
        self.b_pause.config(state="normal" if macro and state in ("paused", "running") else "disabled")
        self.b_stop.config(state="normal" if busy and state != "stopping" else "disabled")
        for b in self.mode_buttons:
            b.config(state="disabled" if busy else "normal")
        for b in self.tool_buttons:
            b.config(state="disabled" if busy else "normal")

    def start(self, job, args, controllable, state, label):
        if self.run.running():
            return
        self.job = job
        self.say(f"[launcher] {label}  ({time.strftime('%H:%M:%S')})", "me")
        try:
            self.run.start(args, controllable)
        except Exception as ex:
            self.say(f"[launcher] couldn't start it: {ex}", "bad")
            self.job = None
            self.set_state("stopped")
            return
        self.set_state(state, label)

    def start_macro(self):
        name = self.mode.get()
        flags = next(m[1] for m in MODES if m[0] == name)
        self.prefs["mode"] = name
        save_prefs(self.prefs)
        self.start("macro", ["forge_topdown.py"] + flags, True, "paused", f"starting: {name}")

    def start_tool(self, name, args):
        self.start("tool", args, True, "tool", name)
        if "--test-sell" in args or "--test" in args or "--learn-break" in args:
            self.root.after(600, roblox_to_front)  # these wait for Roblox to be in front

    def toggle(self):
        if self.run.send("toggle") and self.state == "paused":
            self.root.after(150, roblox_to_front)

    def stop(self):
        if not self.run.running():
            return
        if self.job == "macro" or self.run.controllable:
            self.set_state("stopping")
        self.run.stop()

    def setup_discord(self):
        """Save a Discord webhook link in notify.json (private, kept by updates) and send a test."""
        path = os.path.join(HERE, "notify.json")
        try:
            with open(path, encoding="utf-8") as f:
                cfg = json.load(f)
        except (OSError, ValueError):
            cfg = {}
        url = simpledialog.askstring(
            "Discord messages", "In Discord: channel settings > Integrations > Webhooks > New Webhook > "
            "Copy Webhook URL.\nPaste it here (leave empty to turn Discord messages off):",
            initialvalue=cfg.get("discord_webhook", ""), parent=self.root)
        if url is None:
            return
        url = url.strip()
        if url and not re.match(r"https://(?:\w+\.)?discord(?:app)?\.com/api/webhooks/\d+/[\w-]+$", url):
            messagebox.showerror("Forge macro", "That doesn't look like a Discord webhook link. It starts with "
                                                "https://discord.com/api/webhooks/")
            return
        if url:
            cfg["discord_webhook"] = url
            cfg.setdefault("stats_every_min", 60)
        else:
            cfg.pop("discord_webhook", None)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(cfg, f, indent=2)
        if url:
            self.start_tool("Discord test message", ["forge_topdown.py", "--test-message"])
        else:
            messagebox.showinfo("Forge macro", "Discord messages are off.")

    def export_logs(self):
        self.zip_path = None
        self.start("logs", ["collect_logs.py"], False, "tool", "Export logs")

    def send_logs(self):
        note = simpledialog.askstring(
            "Send logs", "Sends the newest logs and problem screenshots to the macro maker's Discord.\n"
            "Your name (Discord) and what went wrong:", parent=self.root)
        if note is None:
            return
        self.zip_path = None
        self.start("logs", ["collect_logs.py", "--send", note.strip()], False, "tool", "Send logs")

    def update(self, branch):
        which = "test (dev) version" if branch == "dev" else "version"
        if not messagebox.askyesno("Forge macro", f"Download the newest {which} now? Your settings are kept."):
            return
        self.start("update", ["update.py"] + ([branch] if branch != "main" else []), False, "tool",
                   "Update" + (" to the test version" if branch == "dev" else ""))

    def make_shortcut(self):
        env = dict(os.environ, FM_TARGET=python_exe(windowless=True),
                   FM_SCRIPT=os.path.join(HERE, "launcher.pyw"), FM_HERE=HERE)
        ps = ("$d=[Environment]::GetFolderPath('Desktop');"
              "$s=(New-Object -ComObject WScript.Shell).CreateShortcut((Join-Path $d 'Forge Macro.lnk'));"
              "$s.TargetPath=$env:FM_TARGET; $s.Arguments='\"'+$env:FM_SCRIPT+'\"';"
              "$s.WorkingDirectory=$env:FM_HERE; $s.Description='Forge macro launcher'; $s.Save();"
              "Write-Output (Join-Path $d 'Forge Macro.lnk')")
        try:
            r = subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-Command", ps], env=env,
                               capture_output=True, text=True, creationflags=NO_WINDOW, timeout=30)
            if r.returncode != 0:
                raise RuntimeError((r.stderr or r.stdout).strip()[:400])
            self.say(f"[launcher] desktop shortcut made: {r.stdout.strip()}", "me")
        except Exception as ex:
            self.say(f"[launcher] couldn't make the shortcut: {ex}", "bad")

    # --- reading the output
    def poll(self):
        try:
            for _ in range(500):
                kind, val = self.q.get_nowait()
                if kind == "line":
                    self.on_line(val)
                else:
                    self.on_exit(val)
        except queue.Empty:
            pass
        self.root.after(100, self.poll)

    def on_line(self, line):
        bad = "Traceback" in line or "Error" in line[:40] or line.startswith(("[problem]", "!!"))
        self.say(line, "bad" if bad else None)
        if self.job == "macro":
            if "[macro] RUNNING" in line:
                self.set_state("running")
            elif "[macro] PAUSED" in line:
                self.set_state("paused")
            elif "[macro] quitting" in line:
                self.set_state("stopping")
        if self.job == "logs" and line.strip().lower().endswith(".zip"):
            self.zip_path = line.strip()

    def on_exit(self, code):
        job = self.job
        self.say(f"[launcher] finished{'' if code == 0 else f' (exit code {code})'}",
                 "me" if code == 0 else "bad")
        self.job = None
        self.set_state("stopped")
        if job == "logs" and self.zip_path and os.path.isfile(self.zip_path):
            subprocess.Popen(["explorer", "/select,", self.zip_path])
        elif job == "update" and code == 0:
            messagebox.showinfo("Forge macro", "Updated. Close this window and open it again to use the "
                                               "new version of the launcher too.")
        if self.closing:
            self.root.destroy()

    closing = False

    def on_close(self):
        self.prefs["geometry"] = self.root.geometry()
        save_prefs(self.prefs)
        if not self.run.running():
            self.root.destroy()
            return
        if not messagebox.askyesno("Forge macro", "Something is still running. Stop it and close?"):
            return
        self.closing = True
        self.stop()


def cli(argv):
    """For the AHK launcher (it must not edit JSON itself). Prints one line:
         launcher.pyw --get-config PATH                     -> {"section.key": value, ...} (defaults filled in)
         launcher.pyw --set-config PATH section.key=value ... -> saved | unchanged | error: ...
    Values by kind: bool true/false, int 1-240, key f1-f12, method walk/stash. Same checks as the Settings tab."""
    try:
        cmd, path, pairs = argv[0], argv[1], argv[2:]
        cfg = load_config(path)
        cur = {f"{sec}.{key}": cfg.get(sec, {}).get(key, default) for sec, key, default, _, _ in App.SETTINGS}
        if cmd == "--get-config":
            print(json.dumps(cur))
            return 0
        kinds = {f"{sec}.{key}": (sec, key, kind) for sec, key, _, kind, _ in App.SETTINGS}
        new = dict(cur)
        for pair in pairs:
            name, _, raw = pair.partition("=")
            if name not in kinds:
                raise ValueError(f"unknown setting {name}")
            kind = kinds[name][2]
            if kind == "bool":
                if raw.lower() not in ("true", "false"):
                    raise ValueError(f"{name} must be true or false")
                new[name] = raw.lower() == "true"
            elif kind == "int":
                if not raw.isdigit() or not 1 <= int(raw) <= 240:
                    raise ValueError("the stats minutes must be a whole number from 1 to 240")
                new[name] = int(raw)
            elif kind == "key":
                if raw.lower() not in KEYS:
                    raise ValueError(f"{name} must be one of f1-f12")
                new[name] = raw.lower()
            else:  # method
                if raw not in ("walk", "stash"):
                    raise ValueError("the selling method must be walk or stash")
                new[name] = raw
        if new["hotkeys.toggle"] == new["hotkeys.quit"]:
            raise ValueError("the run/pause key and the quit key must be different")
        diff = {(kinds[n][0], kinds[n][1]): v for n, v in new.items() if v != cur[n]}
        print("saved" if diff and save_config(diff, path) else "unchanged")
        return 0
    except Exception as ex:
        print(f"error: {ex}")
        return 1


def main():
    if len(sys.argv) > 2 and sys.argv[1] in ("--get-config", "--set-config"):
        sys.exit(cli(sys.argv[1:]))
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)  # sharp text with Windows display scaling
    except Exception:
        pass
    root = tk.Tk()
    App(root)
    root.mainloop()


if __name__ == "__main__":
    main()
