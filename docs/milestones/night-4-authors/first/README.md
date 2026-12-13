# First ten briefs

Each title opens the author's controls and notes. Times include both cold MCP outcomes on the first playable revision. Ticks and scores are for the submitted version. [Method and verification](../README.md).

| Game | Seconds | Win tick, score | Loss tick, score | Evidence |
| --- | ---: | ---: | ---: | --- |
| [01 · Wicklight](01/NOTES.md) | 198.21 | 182, 3 | 35, 0 | [film](01/win.mp4) · [files](01/game/) · [tape](01/wire.jsonl) · [hashes](01/score.json) |
| [02 · Ridge Line](02/NOTES.md) | 229.46 | 700, 2 | 300, 0 | [film](02/win.mp4) · [files](02/game/) · [tape](02/wire.jsonl) · [hashes](02/score.json) |
| [03 · Slack Tide](03/NOTES.md) | 179.29 | 570, 15 | 300, 0 | [film](03/win.mp4) · [files](03/game/) · [tape](03/wire.jsonl) · [hashes](03/score.json) |
| [04 · Six Suns](04/NOTES.md) | 199.52 | 360, 18 | 360, 17 | [film](04/win.mp4) · [files](04/game/) · [tape](04/wire.jsonl) · [hashes](04/score.json) |
| [05 · Star Echo](05/NOTES.md) | 238.27 | 1920, 5 | 420, 0 | [film](05/win.mp4) · [files](05/game/) · [tape](05/wire.jsonl) · [hashes](05/score.json) |
| [06 · Tern / 06](06/NOTES.md) | 266.12 | 300, 40 | 300, 0 | [film](06/win.mp4) · [files](06/game/) · [tape](06/wire.jsonl) · [hashes](06/score.json) |
| [07 · Chimney Chase](07/NOTES.md) | 201.85 | 195, 24 | 225, 23 | [film](07/win.mp4) · [files](07/game/) · [tape](07/wire.jsonl) · [hashes](07/score.json) |

## 01. Wicklight

> Guide a lantern through a gusty cave, collecting three fireflies in flight before the flame goes out or you hit the rock.

A gust changes the lantern’s vertical speed as it coasts. The winning flight weaves around the rock and takes all three flies. Moving straight across hits the first peak. An additional timed-out route exhausts the flame.

**Authoring notes**

The last downdraft needed an earlier climb. The author verified that static decorations can move and found that the status body count continued to include removed fireflies.

[![Wicklight in play](01/view.png)](01/win.mp4)

## 02. Ridge Line

> Build a rail-switch puzzle in which the player must deliver two coloured trains to matching platforms without a collision.

The trains share a bridge. A detour separates them in time. Switching the exit after the first train clears it delivers both colours. Sending both down the short approaches produces a collision. The rule tests the oriented train rectangles.

**Authoring notes**

The bottom of a camera-facing label sank into its backing. Raising the text cleared it. The author also had to test whether a static train and switch blade could move.

[![Ridge Line in play](02/view.png)](02/win.mp4)

## 03. Slack Tide

> Make a harbour game in which two players share a tugboat, one steering and the other controlling the throttle, to dock safely before the tide turns.

One player controls heading, the other speed. Holding the entire hull in the berth at one knot or less within 15 degrees for half a second earns the win. An untimely turn hits the pier. Removing either participant eliminates the win.

**Authoring notes**

The author confirmed that static artwork can be moved and rotated. The game checks the oriented hull against the quay and obstacles itself.

[![Slack Tide in play](03/view.png)](03/win.mp4)

## 04. Six Suns

> Make a small orchard where the player allocates scarce water between three trees across six days to meet a fruit order before the market closes.

The player allocates two cans per day. Each tree has its own double-yield days. Two final routes both harvested 18 pieces. The losing order lacked a peach and the extra plum did not count.

**Authoring notes**

A button silently clipped its caption. The author widened the footer after looking at the frame and requested a character-width rule.

[![Six Suns in play](04/view.png)](04/win.mp4)

## 05. Star Echo

> Create a visible memory game in which the player repeats progressively longer sequences shown by a row of four luminous stones before making two mistakes.

Start time selects one of eight melodies. The player repeats two through six notes. The first miss replays the round. The second ends the run. The same submitted game passed all five rounds and lost at the first one.

**Authoring notes**

There was no documented way to change a surface colour or make a stone glow on demand. The author exchanged the cut gem and added a bright halo and glints, after testing static-body movement.

[![Star Echo in play](05/view.png)](05/win.mp4)

## 06. Tern / 06

> Build a lunar lander that must touch a narrow pad upright and gently on a limited fuel supply, with a crash or a missed landing ending the flight.

A single burn costs fuel every tick. The lander passed on the pad with 40% reserve and 9 dm/s descent. The hard landing arrived at 29 dm/s. Replaying additional logs recovered from the tape separately exercised a missed pad, 30-degree lean, excess drift and zero fuel.

**Authoring notes**

A collision can already have slowed a body by the time the rule reads its contacts. The author saved the pre-impact velocities to judge the incoming landing.

[![Tern / 06 in play](06/view.png)](06/win.mp4)

## 07. Chimney Chase

> Make a turn-based rooftop race against a rival where the player chooses when to sprint and when to recover on the way to the last chimney.

Energy runs out after two consecutive sprints. Recovering on weak wind turns let the player reach 24 while the rival was at 21. A different sequence finished 23–24. The rival wins ties.

**Authoring notes**

The recovery caption clipped. Shortening it and checking the 640 × 360 view solved it. The author wanted a width and clipping rule.

[![Chimney Chase in play](07/view.png)](07/win.mp4)
