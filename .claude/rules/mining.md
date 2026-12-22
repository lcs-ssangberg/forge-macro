---
paths:
  - "forge_topdown.py"
  - "forge_macro.py"
  - "rock_map.py"
  - "launcher.pyw"
  - "vision_helper.py"
  - "ahk/main.ahk"
  - "ahk/helper.ahk"
  - "ahk/vision_loop.ahk"
  - "tests/*.py"
---

# Mining macro and launcher

- The AHK launcher has only been watched for minutes with mining: for an overnight mining run use `launcher.pyw` or `Start ore hunt.bat`.
- forge_topdown.py is ~5,400 lines. Search it with grep for the function you need; don't read it whole.
- Screen coordinates were tuned on 2880x1800; pixel values in config.json assume that unless scaled.
- launcher.pyw and ahk/main.ahk both drive the Python macro over stdin ("toggle" / "quit"); the AHK one has most of its features (Discord setup is still only in launcher.pyw) and is meant to replace it, then later a Rust UI. Settings are read and written only through `launcher.pyw --get-config / --set-config`.
- `ahk/main.ahk` has `#SingleInstance Force`: starting a second copy kills the live one (and so the macro). Test on a
  copy named differently, with `FORGE_CONFIG` pointing at a scratch config, and have drivers find the window by process
  id / handle, never by the title "Forge macro".
- `vision_helper.py`, `ahk/vision_loop.ahk`, `ahk/helper.ahk`, `docs/protocol.md` and `tests/test_helper.py` are the
  AHK-walks experiment (kept, not used). `tests/test_helper.py` rebuilds rock_spots.json and looks at the game if Roblox
  is in front. Logs of the experiment: vision_helper.log, ahk_macro.log, ahk_events.log in %LOCALAPPDATA%\ForgeMacro.
