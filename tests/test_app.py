"""The app's Python side: python tests/test_app.py   (the calculator has its own: node tests/test_engine.js)"""
import json
import os
import shutil
import sys
import tempfile
import threading
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
os.environ["FORGE_CALCULATOR_PORT"] = "47818"
import forge_calculator as app  # noqa: E402

tmp = tempfile.mkdtemp()
app.DATA, app.STORE = tmp, os.path.join(tmp, "app.json")
srv = app.Server(("127.0.0.1", app.PORT), app.Handler)
threading.Thread(target=srv.serve_forever, daemon=True).start()


def ask(path, body=None, token=app.TOKEN, host=None):
    req = urllib.request.Request(f"http://127.0.0.1:{app.PORT}{path}", data=None if body is None else json.dumps(body).encode(),
                                 headers={"X-Forge": token, **({"Host": host} if host else {})})
    try:
        with urllib.request.urlopen(req) as r:
            return r.status, r.read()
    except urllib.error.HTTPError as e:
        return e.code, e.read()


# --- every file the page asks for is there; only our own page gets at the gear; nothing outside app/ is served
assert all(ask(p)[0] == 200 for p in ("/", "/app.js", "/calc.js", "/engine.js", "/sim.js", "/worker.js", "/data.json", "/caps.json", "/style.css", "/topo.png", "/rajdhani-700.woff2"))
assert app.TOKEN.encode() in ask("/")[1]
assert ask("/api/store", token="x")[0] == 403 and ask("/", host="evil.example")[0] == 403
assert ask("/../README.md")[0] == 404 and ask("/icon/..%5C..%5CREADME.md")[0] == 404 and ask("/api/start", {})[0] == 400

# --- the gear is kept, a wrong one is refused, and a damaged file falls back to the one before it
assert json.loads(ask("/api/store")[1]) == {}
one, two = ({"items": [], "setups": [{"name": n}]} for n in ("é", "second"))
assert ask("/api/store", one)[0] == 200 and json.loads(ask("/api/store")[1]) == one
assert ask("/api/store", {"items": 1})[0] == 400 and ask("/api/store", [1])[0] == 400 and json.loads(ask("/api/store")[1]) == one
assert ask("/api/store", two)[0] == 200
with open(app.STORE, "w") as f:
    f.write("{half")
assert json.loads(ask("/api/store")[1]) == one

# --- the exe's updater: the newest version once, the old one when there is no internet or the new one is damaged
import io  # noqa: E402
import zipfile  # noqa: E402

import forge_exe as exe  # noqa: E402

exe.MINE, exe.DATA = os.path.join(tmp, "mine"), os.path.join(tmp, "program")
os.makedirs(exe.MINE)
A, B, C, D = (c * 40 for c in "abcd")
with open(os.path.join(exe.MINE, "version.txt"), "w") as f:
    f.write(A)
online, asked = {"sha": None, "files": {}}, []


def web(req, timeout):
    url = req if isinstance(req, str) else req.full_url
    asked.append(url)
    if online["sha"] is None:
        raise OSError("no internet")
    if "api.github" in url:
        return io.BytesIO(online["sha"].encode())
    out = io.BytesIO()
    with zipfile.ZipFile(out, "w") as z:
        for name, text in online["files"].items():
            z.writestr("top/" + name, text)
    return io.BytesIO(out.getvalue())


real, exe.urllib.request.urlopen = exe.urllib.request.urlopen, web
good = {"forge_calculator.py": "print(1)", "app/data.json": "{}", "app/app.js": "1", "README.md": "no", "app/../../evil.txt": "no"}
try:
    assert exe.folder() == exe.MINE  # no internet: what came with the exe
    online.update(sha=A)
    assert exe.folder() == exe.MINE and not any("codeload" in u for u in asked)  # already the newest
    online.update(sha=B, files=good)
    b = os.path.join(exe.DATA, B)
    assert exe.folder() == b and sorted(os.listdir(b)) == ["app", "forge_calculator.py"] and sorted(os.listdir(os.path.join(b, "app"))) == ["app.js", "data.json"]
    asked.clear()
    assert exe.folder() == b and len(asked) == 1  # once
    online.update(sha=C, files=dict(good, **{"forge_calculator.py": "def ("}))
    assert exe.folder() == b  # damaged: not used
    online.update(sha=None)
    assert exe.folder() == b
    online.update(sha=D, files=good)
    assert exe.folder() == os.path.join(exe.DATA, D) and os.path.isdir(b) and not [x for x in os.listdir(exe.DATA) if x.startswith(C)]
finally:
    exe.urllib.request.urlopen = real
srv.shutdown()
shutil.rmtree(tmp, ignore_errors=True)
print("all good")
