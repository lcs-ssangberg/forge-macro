"""find_ahk() finds a per-user AutoHotkey install (no game, nothing is started)."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from setup_macro import find_ahk

with tempfile.TemporaryDirectory() as tmp:
    exe = os.path.join(tmp, "Programs", "AutoHotkey", "v2", "AutoHotkey64.exe")
    os.makedirs(os.path.dirname(exe))
    open(exe, "w").close()
    os.environ.update(ProgramFiles=os.path.join(tmp, "none"), ProgramW6432=os.path.join(tmp, "none"), LOCALAPPDATA=tmp)
    assert find_ahk() == exe, find_ahk()
print("ok")
