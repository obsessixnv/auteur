# Same ten briefs after the guide revision

Each title opens the author's controls and notes. Times include both cold MCP outcomes on the first playable revision. Ticks and scores are from the earliest matching MCP replies on the submitted version. The author may have reported a result earlier inside a multi-tick step. Some notes run a few extra ticks to show the ending. [Method and verification](../README.md).

| Game | Seconds | Win tick, score | Loss tick, score | Evidence |
| --- | ---: | ---: | ---: | --- |
| [01 · Wicklight](01/NOTES.md) | 222.30 | 253, 3 | 29, 0 | [film](01/win.mp4) · [files](01/game/) · [tape](01/wire.jsonl) · [hashes](01/score.json) |
| [02 · Pine Junction](02/NOTES.md) | 267.17 | 548, 2 | 163, 0 | [film](02/win.mp4) · [files](02/game/) · [tape](02/wire.jsonl) · [hashes](02/score.json) |
| [03 · Whistle Bay](03/NOTES.md) | 208.64 | 447, 23 | 144, 0 | [film](03/win.mp4) · [files](03/game/) · [tape](03/wire.jsonl) · [hashes](03/score.json) |
| [04 · Six Sunsets](04/NOTES.md) | 208.14 | 550, 20 | 550, 17 | [film](04/win.mp4) · [files](04/game/) · [tape](04/wire.jsonl) · [hashes](04/score.json) |
| [05 · Star Choir](05/NOTES.md) | 265.32 | 1970, 5 | 892, 1 | [film](05/win.mp4) · [files](05/game/) · [tape](05/wire.jsonl) · [hashes](05/score.json) |
| [06 · Moth 07](06/NOTES.md) | 191.96 | 240, 230 | 270, 0 | [film](06/win.mp4) · [files](06/game/) · [tape](06/wire.jsonl) · [hashes](06/score.json) |
| [07 · Chimney Dash](07/NOTES.md) | 222.37 | 360, 18 | 360, 17 | [film](07/win.mp4) · [files](07/game/) · [tape](07/wire.jsonl) · [hashes](07/score.json) |
| [08 · Petal Pipes](08/NOTES.md) | 310.12 | 306, 1524 | 1830, 0 | [film](08/win.mp4) · [files](08/game/) · [tape](08/wire.jsonl) · [hashes](08/score.json) |
| [09 · Night Post](09/NOTES.md) | 271.84 | 960, 9 | 205, 0 | [film](09/win.mp4) · [files](09/game/) · [tape](09/wire.jsonl) · [hashes](09/score.json) |
| [10 · Tide Tilt](10/NOTES.md) | 186.24 | 465, 457 | 100, 0 | [film](10/win.mp4) · [files](10/game/) · [tape](10/wire.jsonl) · [hashes](10/score.json) |

## 01. Wicklight

> Guide a lantern through a gusty cave, collecting three fireflies in flight before the flame goes out or you hit the rock.

A copper lantern climbs through two winds. Collect all three flies and avoid the angled stone faces. Right alone leads into the first ridge. One short press and a wait costs the flame at tick 540. The submitted win begins at 230 and is first recorded at 253.

**Authoring notes**

The author enlarged the gust arrows after inspecting the route, tested both ways to restart and reported no missing instructions. The two authors chose the same title independently. Their geometry, controls, rules and flight paths differ.

[![Wicklight in play](01/view.png)](01/win.mp4)

## 02. Pine Junction

> Build a rail-switch puzzle in which the player must deliver two coloured trains to matching platforms without a collision.

Hold one train on a detour while the other crosses a single bridge. Change the exit switch between trains. Mirrored choices work too. The two short paths collide at tick 163. A train sent to the wrong station also loses.

**Authoring notes**

The author checked the tilted engines with a test along each of their local axes. The rule draws its ending from the previous outcome. The text changes one tick after the score.

[![Pine Junction in play](02/view.png)](02/win.mp4)

## 03. Whistle Bay

> Make a harbour game in which two players share a tugboat, one steering and the other controlling the throttle, to dock safely before the tide turns.

One player controls heading and the other acceleration. Neither station can reach the berth alone. Follow the marked channel, turn the bow east, slow below the speed limit and hold position. A hard arrival breaches the hull. A short rudder tap and no throttle runs out the tide.

**Authoring notes**

Static quays require a separate overlap check. The author tested that against a rotated hull, including a shared keyboard restart. On an independent run two processes reproduced the same collision and docking hashes.

[![Whistle Bay in play](03/view.png)](03/win.mp4)

## 04. Six Sunsets

> Make a small orchard where the player allocates scarce water between three trees across six days to meet a fruit order before the market closes.

Water two of the three trees each day. Two consecutive days of water double that tree’s yield. Using the same number of buckets can fill all three crates or leave one short. Five apples and enough pears and plums still lose.

**Authoring notes**

The lower hint needed a change of depth to avoid the crates’ shadows. The author asked for a worked example of projecting 3D positions onto the 640 × 360 screen to line up the crates and controls.

[![Six Sunsets in play](04/view.png)](04/win.mp4)

## 05. Star Choir

> Create a visible memory game in which the player repeats progressively longer sequences shown by a row of four luminous stones before making two mistakes.

A tune chosen by the start tick grows from two notes to six. Watch four highlighted stones or listen to their tones. The first mistake repeats a round. A second mistake ends the run. The two recordings start on the same tick.

**Authoring notes**

The guide’s bright shell approach worked. The author moved the keycaps forward when the stones cast shadows on them. A shadow example was missing. The author checked named sound requests in silent MCP films.

[![Star Choir in play](05/view.png)](05/win.mp4)

## 06. Moth 07

> Build a lunar lander that must touch a narrow pad upright and gently on a limited fuel supply, with a crash or a missed landing ending the flight.

The tilted craft starts with sideways drift. Brake and level it so that both skids line up with the pad. Both speeds, the angle and the remaining fuel matter. Starting the same burn eight ticks earlier crashes. Missing the pad with three green lights also loses.

**Authoring notes**

The author projects the lowest skid and interpolates its first crossing of the surface. They checked thrust stopped with an empty tank. No guide omissions reported.

[![Moth 07 in play](06/view.png)](06/win.mp4)

## 07. Chimney Dash

> Make a turn-based rooftop race against a rival where the player chooses when to sprint and when to recover on the way to the last chimney.

The orange cat can recover a point of distance and two energy, or sprint farther at a cost. Two gusts extend a sprint. Use both gusts and win 18–16. Spending both energy points early loses 17–18. Ties go to the rival.

**Authoring notes**

Two MCP previews failed to settle. The cause was depth ties, reproduced from a recorded launch and fixed in the renderer after the author trial. The original errors and the recorded scores remain on the tape.

The [original reference to the win](07/score-before-review.json) used
a channel that subsequently failed to settle on a picture. The
[through-exit check](../../../decisions/0088-complete-evidence.md)
uses the later clean channel 1181384 already on that tape. The same
world, input, tick, score, final hash and initial pair time are preserved.
The accepted final winning reply moves from 266.34 to 280.79 seconds.

[![Chimney Dash in play](07/view.png)](07/win.mp4)

## 08. Petal Pipes

> Create a little plumbing puzzle in which rotating elbow pipes must carry water from a tank to a flower before the garden floods.

Water follows a connected path through the brass elbows. Rotating a section can cut off the downstream flow. The winning route takes nine turns and fills twelve elbows. The shorter attempt ends with a flooded garden. The mouse route also works.

**Authoring notes**

The author raised the outlet to keep it clear of the rising water. They wanted a worked projection example and a note on releasing a recorded pointer click on the next tick.

[![Petal Pipes in play](08/view.png)](08/win.mp4)

## 09. Night Post

> Create a sorting desk where the player uses pointer buttons to route a moving queue of parcels to three destinations, with two bad deliveries costing the shift.

Dispatch nine moving parcels to three destinations by clicking the matching slots. One wrong parcel still allows an eight-point win. Two errors or two missed deadlines end the shift.

**Authoring notes**

A wider banner covered stray letters. The author noted that an ending read from the saved outcome appears on the next tick, with the old controls still visible when the rule reports.

[![Night Post in play](09/view.png)](09/win.mp4)

## 10. Tide Tilt

> Make a marble game where the player tips the board to roll through two gates in order and into a cup without falling over an edge.

Tilt around two inside corners. Cross the orange gate, pass the teal gate and brake into the cup. Rolling left takes the marble into the sea. Skipping the first gate prevents a win.

**Authoring notes**

The first playable version worked. A later change attempted to assign to a read-only vector field and failed TypeScript compilation. The corrected revision passed both outcomes and a retry. The guide now includes a local coordinate example.

[![Tide Tilt in play](10/view.png)](10/win.mp4)
