"""AutoHotkey detection: find_ahk() finds a per-user install, and Start raids.bat gets as far as starting the macro
(run on a copy with the launch line replaced by an echo: no game, nothing is started)."""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from setup_macro import find_ahk


def run_bat(tmp, ahk_found):
    lines = open(os.path.join(HERE, "Start raids.bat"), encoding="ascii").read().splitlines()
    lines = ["echo LAUNCH" if line.startswith('"%AHK%"') else line for line in lines]
    check = next(i for i, line in enumerate(lines) if line.startswith('if not exist "%AHK%" ('))
    lines.insert(check, f'set "AHK={sys.executable if ahk_found else os.path.join(tmp, "none.exe")}"')
    copy = os.path.join(tmp, "start.bat")
    with open(copy, "w", encoding="ascii", newline="\n") as f:    # LF, as in a GitHub download
        f.write("\n".join(lines))
    return subprocess.run(["cmd", "/c", copy], capture_output=True, text=True, input="\n\n").stdout


with tempfile.TemporaryDirectory() as tmp:
    out = run_bat(tmp, True)
    assert "LAUNCH" in out and "Install it" not in out, out
    out = run_bat(tmp, False)
    assert "LAUNCH" not in out and "is not installed" in out and "Install it" in out, out

    exe = os.path.join(tmp, "Programs", "AutoHotkey", "v2", "AutoHotkey64.exe")
    os.makedirs(os.path.dirname(exe))
    open(exe, "w").close()
    os.environ.update(ProgramFiles=os.path.join(tmp, "none"), ProgramW6432=os.path.join(tmp, "none"), LOCALAPPDATA=tmp)
    assert find_ahk() == exe, find_ahk()
print("ok")
