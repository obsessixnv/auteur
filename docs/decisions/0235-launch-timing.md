# 0235 · Measure the whole launch inside the game

Provisional, chosen unattended.

A full Drowned Noon run reported just over eight seconds of opening intervals. The
window had already loaded the content before that timer began. On a saved run it
had also replayed the controls to the checkpoint. A player experiences all of it.

## Boundaries

Keep the existing interval counters and their pause rules. Add a launch line to
`--pacing summary`, available as `./game play --pacing` in a project. Timestamp
the start of command processing, entry to local play, completion of game setup,
the first pose passed to the window and the first pose free of the graphics hold.
Use one monotonic clock. The elapsed time between the outer two timestamps is
`ready_ms`. All times are in milliseconds.

| Span | Work included |
| --- | --- |
| `dispatch_ms` | Read arguments and the embedded manifest, including any standalone file verification |
| `load_ms` | Open game content and rules, replay a save or seek, prepare the first sound block and plan material uploads |
| `window_ms` | Initialize the window and renderer through the first pose submission |
| `warmup_ms` | Hold the starting pose until the window releases the graphics hold |

The launch measurement includes time waiting for graphics even if a player has
yet to press a start chord. A later pause cannot reset it. A first submission
that is already released has zero warmup. Closing before a boundary leaves
`unobserved` for every missing duration. The older `opening_ms` still excludes
paused intervals. It can overlap warmup, so never add it to the four spans.

The adapter label comes from the active Bevy renderer and uses the same name,
backend and driver information as the offscreen profiler. Print it as a quoted,
escaped field beside the timings. All samples stay outside the rules, state,
saves and input log. Print once at the end of play. The measurement excludes
the shell, any Python launcher, OS process creation and display scanout.
Graphics preparation has a bounded hold. Release does not certify that every
shader a later scene will use has finished compiling.

## Check

The test clock covers launch without submissions, an incomplete warmup, a player
waiting across the release, a first pose already released and later play. Existing
interval tests still cover level transitions, pauses and rolling windows.

The first Drowned Noon preview supplied a local test fixture on Linux. A fresh
package contained byte-identical data to the previous native build and matched
all 2,421 recorded states of the approach. Two launches of the same packaged
binary in an isolated KWin virtual display used the same controls through
tick 180. Both returned `41348bb086dac3b0`. The PBR window was 1280 × 720 on an
RTX 3060, Vulkan driver 610.57.04, audio off. The first launch started with
an empty private shader cache. The second reused it.

| Launch | Dispatch | Load | Window | Warmup | Ready |
| --- | ---: | ---: | ---: | ---: | ---: |
| First | 134.024 | 1,531.370 | 418.490 | 9,357.076 | 11,440.961 |
| Repeat | 119.184 | 1,508.510 | 537.058 | 2,176.056 | 4,340.808 |

The editable campaign also returned the same tick-180 hash. A separate
single-world run exercised the other play entry point. The virtual display and
workload affect timing. These measurements identify costs on this machine.

The same package also reopened the save immediately before the final duel.
It reached the first unheld submission in 27,794.876 ms. Loading with replay
accounted for 19,800.422 ms and graphics warmup for 7,221.281 ms. The package
restored tick 16,447 and played 180 more inputs. All 16,628 states matched
the uninterrupted control byte for byte. The saved file remained unchanged.
