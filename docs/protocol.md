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

`walk` - one look of the macro's own approach loop (`forge_topdown.approach`). `state`:
- `walking`: nothing to do but ask again (~every 20 ms of pause + the look). The helper holds and
  releases the keys itself, as **events** (below): it keeps them down continuously, sprints when far, goes
  round rocks in the way, steps aside when blocked, and its tracker lets go the moment the rock is touched
  (that arrives as key-up events within ~70 ms). It keeps following the same rock and puts up with a few
  unseen looks (`misses`). `keys` = the movement keys it has down, `gap` = px to the rock's edge.
- `arrived`: touching (or bumped into) the rock; the keys are already up. Call `mine_start`, then `mine_check` in a loop.
- `lost`: lost track of the rock (the keys are up); call `walk` again to pick another.
- `none`: no rock near home. `inside_rock`: a rock spawned on us - hold the mouse button until it changes.
- `full`: the stash is full (the macro would sell here).
- `stuck`: not at the rock after `approach_timeout_s`, or blocked after two steps aside: that spot is skipped
  for `skip_s`; call `walk` again.

`mine_check` - one look while swinging. `state`: `mining` (keep going), `mined` (gone, or shrunk to
its base; its leftover is now hidden from `walk`), `full`, `gave_up` (still there after `max_mine_s`),
`closeup` (the camera kept going into the rock; it is left alone for `skip_s`). On every reply:
`swing` = hold the left mouse button (false while it makes sure the rock is gone, or the camera is
in the rock), and `keys` + `hold_ms` = a short tap to make (face the rock, get closer, or back off).
After `mined` / `full` / `gave_up` / `closeup` call `walk` again.

Extra errors: `disconnected` (Roblox shows its Disconnected box: stop everything; the helper sends no
phone message), `no_mine_started` (`mine_check` before `mine_start`).

## Events (no `id`)

`vision_helper.py --direct-keys` (an A/B switch, off by default): the helper presses the movement keys and the
mouse button itself with pydirectinput, as `forge_topdown.py` does, and sends no `key`/`mouse` events. It
exists to tell a problem of the AHK key path from one of the walking logic. The `ready` event says which.

- `{"event":"key","key":"d","down":true}` / `{"event":"mouse","button":"left","down":false}` - **the helper asks
  you to press or release something.** It presses nothing itself: the macro's own movement code (`set_keys`,
  the tracker letting go at the rock, the sprint key) calls key/mouse down/up, and those calls come out here
  instead. They can arrive at any time, also while you wait for a reply (the tracker runs on its own
  thread): apply them at once, in order. Keys: `w a s d shift`. `stop`, `walk` finding Roblox not in front,
  and `quit` all release everything first. If you release keys yourself (a pause), send `stop` too, so the
  helper's idea of what is held matches yours.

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
