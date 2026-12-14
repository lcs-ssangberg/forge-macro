"""The AHK launcher edits settings through launcher.pyw's own writer. Checks (a scratch copy of config.json,
never the real one; no game needed). Run:  python tests/test_launcher_cli.py"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
LAUNCHER = os.path.join(ROOT, "launcher.pyw")
tmp = tempfile.mkdtemp()
cfg = os.path.join(tmp, "config.json")
shutil.copyfile(os.path.join(ROOT, "config.json"), cfg)  # (a copy: the real file is never opened for writing)


def run(*args):
    r = subprocess.run([sys.executable, LAUNCHER, *args], capture_output=True, text=True, timeout=60)
    return r.returncode, r.stdout.strip()


def raw():
    with open(cfg, "rb") as f:
        return f.read()


# get: every setting comes back (the default where the file doesn't have it)
rc, out = run("--get-config", cfg)
assert rc == 0, out
cur = json.loads(out)
assert {"hotkeys.toggle", "hotkeys.quit", "topdown.sprint", "topdown.stats_every_min", "topdown_sell.method"} <= set(cur), cur
before = raw()
before_json = json.loads(before.decode("utf-8-sig"))

# set: a bool, an int, a key and the method change; nothing else in the file does, and the layout stays
rc, out = run("--set-config", cfg, "topdown.sprint=" + str(not cur["topdown.sprint"]).lower(),
              "topdown.stats_every_min=7", "hotkeys.quit=f9", "topdown_sell.method=stash")
assert (rc, out) == (0, "saved"), (rc, out)
after = raw()
after_json = json.loads(after.decode("utf-8-sig"))
want = json.loads(before.decode("utf-8-sig"))
want["topdown"]["sprint"] = not cur["topdown.sprint"]
want["topdown"]["stats_every_min"] = 7
want["hotkeys"]["quit"] = "f9"
want["topdown_sell"]["method"] = "stash"
assert after_json == want, "something other than the chosen settings changed"
assert before.count(b"\n") == after.count(b"\n"), "the file's layout changed"
assert json.loads(run("--get-config", cfg)[1])["hotkeys.quit"] == "f9"

# setting the same values again changes nothing
mtime = os.path.getmtime(cfg)
assert run("--set-config", cfg, "hotkeys.quit=f9") == (0, "unchanged")
assert raw() == after and os.path.getmtime(cfg) == mtime

# bad input is refused and the file is left exactly as it was
for bad in (["topdown.sprint=maybe"], ["topdown.stats_every_min=0"], ["topdown.stats_every_min=999"],
            ["hotkeys.toggle=f9"],  # = the quit key
            ["hotkeys.quit=escape"], ["topdown_sell.method=fly"], ["nonsense.key=1"]):
    rc, out = run("--set-config", cfg, *bad)
    assert rc == 1 and out.startswith("error:"), (bad, rc, out)
    assert raw() == after, f"{bad} changed the file"
rc, out = run("--get-config", os.path.join(tmp, "missing.json"))
assert rc == 1 and out.startswith("error:"), (rc, out)

shutil.rmtree(tmp, ignore_errors=True)
print("launcher config command line ok (scratch copy; the real config.json was only read)")
