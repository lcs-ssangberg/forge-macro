"""Forge Calculator: the damage calculator, optimizer, gear and guide for the Roblox game "The Forge", in one window.

    Forge Calculator.exe (made by tools/build_app.py), or: python forge_calculator.py

A small web server that only this PC can reach (127.0.0.1) with the pages in app/, shown in its own window (WebView2 through pywebview).
It never touches the game. Your gear is in %LOCALAPPDATA%\\ForgeCalculator\\app.json."""
import ctypes
import http.server
import json
import mimetypes
import os
import re
import secrets
import sys
import threading
import urllib.parse
import urllib.request
from ctypes import wintypes

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = int(os.environ.get("FORGE_CALCULATOR_PORT", "47816"))
DATA = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "ForgeCalculator")
STORE = os.path.join(DATA, "app.json")
APP = os.path.join(HERE, "app")
TITLE = "Forge Calculator"
TOKEN = secrets.token_urlsafe(24)  # only our own page knows it: another website can't change your gear
KINDS = {"html": "text/html", "js": "text/javascript", "css": "text/css", "json": "application/json", "png": "image/png", "woff2": "font/woff2"}
ICON_LOCK = threading.Semaphore(2)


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


def load_store():
    for p in (STORE, STORE + ".bak"):
        try:
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        except (FileNotFoundError, ValueError):
            continue  # not there, or damaged: the one before it
    return {}


def save_store(gear):
    if not isinstance(gear, dict) or not isinstance(gear.get("items"), list) or not isinstance(gear.get("setups"), list):
        raise ValueError("that isn't the app's gear")
    os.makedirs(DATA, exist_ok=True)
    with open(STORE + ".new", "w", encoding="utf-8") as f:
        json.dump(gear, f, ensure_ascii=False)
    if os.path.exists(STORE):
        os.replace(STORE, STORE + ".bak")
    os.replace(STORE + ".new", STORE)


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
        path = urllib.parse.unquote(urllib.parse.urlparse(self.path).path)
        if path.startswith("/api/"):
            return self.api(path[5:])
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
        self.reply(body, KINDS[name.rsplit(".", 1)[1]])

    def do_POST(self):
        if not self.ours():
            return
        size = int(self.headers.get("Content-Length") or 0)
        if size > 5_000_000:
            self.close_connection = True
            return self.reply({"error": "too big"}, code=413)
        self.api(urllib.parse.urlparse(self.path).path[5:], self.rfile.read(size))

    def api(self, name, body=None):
        if not secrets.compare_digest(self.headers.get("X-Forge") or "", TOKEN):
            return self.reply({"error": "This window is from before the app was restarted. Reload it (F5)."}, code=403)
        if name != "store":
            return self.reply({"error": "no such thing"}, code=400)
        try:
            if body is None:
                return self.reply(load_store())
            save_store(json.loads(body))
            self.reply({"ok": True})
        except (ValueError, OSError) as ex:
            self.reply({"error": str(ex) or type(ex).__name__}, code=400)


class Server(http.server.ThreadingHTTPServer):
    allow_reuse_address = False  # (on Windows True would let a second copy take the same port)
    daemon_threads = True
    request_queue_size = 64  # (a page asks for its files all at once; with the normal 5 Windows refuses some of them)


def main():
    user32 = ctypes.windll.user32
    try:
        server = Server(("127.0.0.1", PORT), Handler)
    except OSError:  # it's open already: just show it
        user32.FindWindowW.restype = wintypes.HWND
        h = user32.FindWindowW(None, TITLE)
        if h:
            user32.ShowWindow(wintypes.HWND(h), 9)  # SW_RESTORE
            user32.SetForegroundWindow(wintypes.HWND(h))
        else:
            user32.MessageBoxW(None, f"Another program uses port {PORT}, which {TITLE} needs. Close it, or restart the PC, and try again.", TITLE, 0x30)
        return
    if "--no-window" in sys.argv:
        return server.serve_forever()
    threading.Thread(target=server.serve_forever, daemon=True).start()
    import webview
    webview.create_window(TITLE, f"http://127.0.0.1:{PORT}/", width=1400, height=900, min_size=(900, 600), background_color="#0b0908")
    webview.start(gui="edgechromium", private_mode=False, storage_path=os.path.join(DATA, "app_window"), icon=os.path.join(APP, "forge.ico"))


if __name__ == "__main__":
    main()
