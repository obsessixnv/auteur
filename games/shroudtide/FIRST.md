# First rules test, 17 December 2026

The [brief](BRIEF.md) is frozen. This is a result from the **rules-only** export. No measurements below include drawing, animation, audio, user interface or a first-time human visitor.

## Reproduce

From the repository root with the pinned compiler and release engine installed, choose a new directory. Set `AUTEUR_ENGINE` to an absolute path to select a particular engine.

```sh
python3 games/shroudtide/rehearse.py target/shroudtide-check --jobs 3
```

[The planner](passage.cjs) reads the game rules to select ordinary inputs. It knows the layout, opponents and attack timing. It plays with stick values, camera displacement and button actions. The native runtime independently loads the game from tick zero and receives only the resulting input log. [The audit](audit.py) checks for scene coverage, completed and optional interactions, the selected outcome and water level, terrain support, wall penetration, supply limits and agreement with the planned route. A different native outcome or a position discrepancy above 0.51 mm at a sampled point fails the check. Input planning is allowed 120,000 ticks per route. See the JSON `.audit` for the event frames.

| Route | Total ticks | Game time | Final hash | Harpoon results |
| --- | ---: | ---: | --- | --- |
| Sever, running | 23,979 | 6m 39.65s | `5623b026353b5109` | 13 shield pulls, 3 crossings, 3 interrupted calls |
| Bind, walking | 28,134 | 7m 48.90s | `0478db447063fbd0` | 14 shield pulls, 3 crossings, 3 interrupted calls |
| Defeat | 2,077 | 34.62s | `f6ba396273496d3a` | Killed at 1,449. Recovered at 1,626. |

Both winning routes used six rests, found every upgrade and opened the shortcut. Taking the walking route changes the order in which alerted enemies reach the diver. Resting can bring opponents back. The two routes register 44 and 45 kills including those repeats and the boss.

## What failed

* A field list built from the first world required a gate in the last one. The planner caught this on the third exit. Generate the gate values separately for each world.
* The opening lens entered the hull of the wreck. Replaying all three takes after moving the lens and refocusing changed 2,936 of 54,193 hashes. In every changed state, differences among the named values were confined to camera position, focus distance and pupil diameter. The input logs remained byte-identical.
* Scattered light made the two invisible bounce sources into conspicuous glowing orbs. The first export disables the shared halo effect. A per-light switch would let game authors keep halos at lanterns.
* The save worked but took too long to open. After a new process loaded the checkpoint on tick 20,030, all 3,950 hashes from there through tick 23,979 matched uninterrupted play. A separate single-tick test took 19.077 s with that save and 0.325 s from the start on the same host. This is one observation of loading plus one tick, including process startup. Auteur [currently replays the input history](../../docs/game-author.md#connecting-levels-and-saving-progress) before continuing. Measure costs with the full game before choosing an engine change.

## Interpretation

This result demonstrates two reachable outcomes. A first visit has to be tested separately for navigation, understanding, pacing and combat. An informed route with no deaths and advance knowledge of each attack gives a useful lower estimate for a completionist run. It cannot establish the target playtime. The next comparison needs the same inputs on a complete playable export.
