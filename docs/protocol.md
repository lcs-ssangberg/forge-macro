# AHK <-> vision helper protocol

`vision_helper.py` is started once by the AHK side (`python -u vision_helper.py`). They talk with
**one JSON object per line** (UTF-8, ASCII-escaped): AHK writes a request on the helper's stdin, the
helper answers on its stdout. The helper never presses keys or clicks.

Everything else the macro prints goes to `%LOCALAPPDATA%\ForgeMacro\vision_helper.log`, so stdout
carries only protocol lines. (A reader may still skip any line that doesn't start with `{`.)

Version: 1. Add fields freely; change or remove one only with a new version in `ready`.

## Requests

`{"id": <number>, "cmd": "<name>"}` - the reply echoes `id`.

| cmd | reply |
|---|---|
| `ping` | `{"id":1,"ok":true}` |
| `nearest_rock` | `{"id":2,"ok":true,"rock":{"x":1234,"y":567,"kind":"grey","distance":210.5},"rocks":7,"field":true}` |
| `rocks` (optional `"n"`, 1-20, default 5) | `{"id":3,"ok":true,"rocks":[{"x":..,"y":..,"kind":"grey","distance":210.5}, ...],"field":true,"danger":{...}}`, nearest first |
| `player` | `{"id":4,"ok":true,"x":1440,"y":909,"touch_px":26,"window":[0,0,2880,1800]}` |
| `step` | `{"id":5,"ok":true,"keys":["d","s"],"arrived":false,"rock":{...},"rocks":7,"field":true,"danger":{...}}` |
| `quit` | `{"id":6,"ok":true}`, then the helper exits |

`nearest_rock` looks at the Roblox window once and answers with the rock the normal macro would go
for first (`find_rocks` + `not_by_pillar`, nearest edge first; `"mine": "moon_only"` in config.json is
respected).

- `rock.x`, `rock.y`: the rock's centre in **absolute screen pixels** (ready for a ToolTip or mouse).
- `rock.kind`: `"grey"` (Moon rock) or `"yellow"` (Eclipse rock).
- `rock.distance`: from the character to the rock's nearest edge, in screen pixels (~0 = touching).
- `rock` is `null` when no wanted rock is seen. `rocks` = how many were seen; `field` = `false` means
  the character isn't standing on the rock field (so `rock` is null for that reason).

`nearest_rock` and `rocks` also carry `danger`: `{"arena":412.0,"brick":null}`, how far (screen px) the
boss arena floor and the previous area's brick floor are, `null` = not in view.

`player` is where the character stands (`x`,`y` absolute screen px) and `touch_px`, the gap at which
the macro counts a rock as touched. `window` = `[left, top, width, height]` of the area being read.

`step` is for walking. It picks the rock the way `nearest_rock` does and answers with the keys to
hold **right now**, from `"w"`, `"a"`, `"s"`, `"d"` (0-2 of them, so diagonals work): the macro's own
direction choice (`sector_toward`) after its own safety (`safe_keys`: never toward the boss arena or
the brick floor, backing off when close). `arrived: true` = the rock is touching (gap <= `touch_px`):
hold nothing. `keys` empty with a rock in view and `arrived: false` = the safety is holding you back.
The helper still presses nothing: the caller holds the keys, asks again every ~100-150 ms, and must let
every key go when it stops asking or gets an error. (`step` re-decides from one picture each time; it
has no memory, no wall detour and no tracking of how far you walked.)

## Events (no `id`)

- `{"event":"ready","version":1}` - sent once, when the helper can answer (importing takes a few
  seconds; the first start after a missing Python package can take a minute, as it installs it).
- `{"event":"fatal","error":"..."}` - the helper couldn't start; it exits with code 1. Details in the log.

## Errors

`{"id":N,"ok":false,"error":"<code>"}`

| error | meaning |
|---|---|
| `roblox_not_in_front` | the window in front isn't Roblox (nothing was captured) |
| `bad_json` | the line wasn't a JSON object (`id` is `null`); the helper keeps running |
| `unknown_cmd` | no such `cmd` |
| `internal` | an exception while handling it (traceback in the log); the helper keeps running |

When stdin closes (AHK exited), the helper exits.
