# Clover Run

Get all three sheep through the mint flags on the left before the sun sets in 45 seconds. One sheep through the red flags on the right ends the round. Score 100 per sheep plus seconds remaining for a complete flock.

Move the collie with arrows or WASD. Approach from the right in short runs. Tap Space to bark for extra reach, then let the sheep settle. Hold Shift to creep around a stray without pushing it. Press Enter or click the result to replay.

## Verified recordings

From `game/`, start a fresh stdio MCP process per row. After `initialize` and `notifications/initialized`, call `step` with the listed tick count, then `status` and `film` with 60 ticks. All three runs used identical world, rules, keys and audio.

| Command | Step ticks | Result | Visible ending |
| --- | ---: | --- | --- |
| `../server win.log` | 624 | `won 335` | ALL THREE HOME! Three sheep settle on hay, 35 seconds left. |
| `../server lose.log` | 552 | `lost 0` | SHEEP ESCAPED! One sheep runs out onto the track, 36 seconds left. |
| `../server watch.log` | 2700 | `lost 0` | SUNSET! TIME UP. Guarding the gap kept every sheep inside the field. |

## Checks and obstacles

One flag covered the GAP sign in the first preview. Moving the sign cleared it. Single-frame previews exceeded the rendering budget during warmup. Final 60-frame means were 36.9, 31.3 and 29.6 ms respectively. MCP confirmed the sound requests and both replay inputs. Windowed key bindings and audible playback were outside this test. The guide covered the required API. A note that MCP replays actions directly without testing the physical key map would help.
