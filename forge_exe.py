"""What Forge.exe and the python.exe beside it run (made by tools/build_app.py; not for use from source).

    Forge.exe                    opens the app (macro\\forge_app.py)
    python.exe script.py ...     runs one of the macro's scripts, like the real python.exe: the app, the launcher and the AutoHotkey
                                 scripts all start "python", and the app puts this folder first in PATH

The scripts are not inside the exe: they are plain files in macro\\, so an update only has to replace those."""
import os
import runpy
import sys

HOME = os.path.dirname(sys.executable)
MACRO = os.path.join(HOME, "macro")
os.environ["PATH"] = HOME + os.pathsep + os.environ.get("PATH", "")
args = sys.argv[1:]
if os.path.basename(sys.executable).lower() == "python.exe":
    while args and args[0] in ("-u", "-W"):
        args = args[2 if args[0] == "-W" else 1:]
    if not args:
        sys.exit("usage: python.exe script.py ...")
    for s in (sys.stdout, sys.stderr):  # (a frozen Python doesn't look at -u or PYTHONIOENCODING)
        s.reconfigure(encoding="utf-8", errors="replace", write_through=True)
else:
    args = [os.path.join(MACRO, "forge_app.py")] + args
sys.argv = args
sys.path.insert(0, os.path.dirname(os.path.abspath(args[0])))
runpy.run_path(args[0], run_name="__main__")
