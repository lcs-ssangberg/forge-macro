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
| `reset` | `{"id":6,"ok":true}`: start of a run (here is home, nothing remembered as mined, tracker at full speed) |
| `walk` | `{"id":7,"ok":true,"state":"walking","keys":["d"],"arrived":false,"rock":{...},"danger":{...}}` |
| `mine_start` | `{"id":8,"ok":true}`: we are at the rock `walk` arrived at |
| `mine_check` | `{"id":9,"ok":true,"state":"mining","swing":true,"keys":[],"hold_ms":0,"gone":0,"elapsed":3.2}` |
| `stop` | `{"id":10,"ok":true}`: pause (the tracker idles; home and the mined spots are kept, the next `walk` resumes) |
| `quit` | `{"id":11,"ok":true}`, then the helper exits |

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

### The mining session (`reset`, `walk`, `mine_start`, `mine_check`, `stop`)

`nearest_rock` / `rocks` / `step` look at one picture and remember nothing. These use the Python
macro's own loop machinery instead: its tracker (how far we walked), `scan()` (where we are, leftover
bases of rocks we mined hidden), `allowed_rock` (the leash around home, the boss arena) and its mining
watch. They remember things from look to look, so call `reset` once when a run starts and `stop` to pause it (`walk` and `mine_check` start a run by
themselves if you forget; call `reset` again only to start over from a new home). Still no input: the caller
holds the keys and the mouse button.

`walk` - one step toward the next rock. `state`:
- `walking`: hold `keys` (as for `step`) and ask again. It keeps following the same rock, and keeps its direction
  until the rock is clearly in another one. `gap` = px to the rock's edge. `hold_ms` 0 = keep holding until the next
  reply; above 0 = the rock will be touched in about that long (the picture is already old): hold the keys that
  long, let go, and look again. `keys` empty with state `walking` = it would be there by now: let go and look.
- `arrived`: touching the rock. Let go of the keys, call `mine_start`, then `mine_check` in a loop.
- `none`: no rock near home. `inside_rock`: a rock spawned on us - hold the mouse button until it changes.
- `full`: the stash is full (the macro would sell here).
- `stuck`: not at the rock after `approach_timeout_s` (a wall?): that spot is skipped for `skip_s`; call `walk` again.

`mine_check` - one look while swinging. `state`: `mining` (keep going), `mined` (gone, or shrunk to
its base; its leftover is now hidden from `walk`), `full`, `gave_up` (still there after `max_mine_s`),
`closeup` (the camera kept going into the rock; it is left alone for `skip_s`). On every reply:
`swing` = hold the left mouse button (false while it makes sure the rock is gone, or the camera is
in the rock), and `keys` + `hold_ms` = a short tap to make (face the rock, get closer, or back off).
After `mined` / `full` / `gave_up` / `closeup` call `walk` again.

Extra errors: `disconnected` (Roblox shows its Disconnected box: stop everything; the helper sends no
phone message), `no_mine_started` (`mine_check` before `mine_start`).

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
| `disconnected`, `no_mine_started`, `ore_hunt_not_supported` | see the mining session (`"mine": "ore_hunt"` isn't ported: `walk` refuses it) |
| `internal` | an exception while handling it (traceback in the log); the helper keeps running |

When stdin closes (AHK exited), the helper exits.
