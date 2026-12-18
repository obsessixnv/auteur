# A first visit to Saltwake

A new agent played an earlier build of *The Last Sounding* with the
[keyboard and mouse player](../../authoring/AGENT.md#watch-a-fresh-player).
It had no source, solution, state values or audio. After each request it
could inspect the latest picture and choose a new input. The world waited
during deliberation. It reached an ending after **37,215 ticks**, or
**10 minutes 20.25 seconds of simulation**, with one defeat. The
agent skipped some scenes. This is one run. Human first-visit time,
combat feel and perceived difficulty remain open.

## What the recording showed

The table uses absolute ticks so a playtester and an author can discuss
the same moment. Later routes have different timings.

| Tick | Observation | Change |
| ---: | --- | --- |
| 399–554 | After a swing missed, holding the button produced no follow-up. | Show that each cut needs a tap in the tutorial and field notes. |
| 3,623 | A drink pressed while the diver was reeling never started. | Buffer a new request through the remaining stagger. |
| 5,959 | Rereading the first bell claimed to save progress. The next actual lantern refill came at 6,635. | Separate the bell inscription from the lantern and test the saved state and supplies. |
| 11,921 | The objective still directed the player east after they had reached the cloister. | Point to the local objective inside the room. Distinguish the two bell chambers and their defenders. |
| 24,338–27,996 | The player struggled to read the reach of Ora's hook. The first duel ended in defeat. | Give the duel camera room to keep the weapon and both bodies in view. Check against the same recorded inputs. |
| 26,015 | A drink began, then a hit at 26,063 interrupted it before it could heal. | Show that the player kept the cordial. Test one tick before, on and after the heal. |
| 28,143–35,954 | On retry the player rolled diagonally through swings, countered with a heavy cut and kept stamina for the raised hand. Both combatants were close to defeat in the last exchange. | Keep the short retry and the opportunity to answer the wind-up. |

## Separating the two missed drinks

A drink starts when `f0_act` becomes 8. The game increments `heals` when
the drink takes effect. We used the original recording and its hashes to
[check both events](../../docs/decisions/0223-input-responses.md).
Twelve of the thirteen presses started a drink on the next picture.
Eleven finished after 56 ticks.

On an isolated copy we changed only the recovery queue for drinking.
The hashes through picture **3,623** still matched. At picture 3,624 the
request had 21 ticks left instead of 14. The diver started the drink at
3,646, healed from 73 to 150 at 3,701 and used one of three bottles. The
second press came at input 3,704. Applying the same queue rule to every
action changes earlier combat as well, starting with a cut at picture 1,482.

## Recording identity

The original editable project and the relocated native package each
replayed the full take. All **37,216 states**, including picture zero, agreed
with the first visit. Both reported a win, score 1, and final hash
`a721c8f6a6805524`. No save event differed.

| File or inventory | SHA-256 |
| --- | --- |
| Earlier editable source | `542d9e319e6fe70448c0f03565d85950a46885eeae5ec10983aac295bc10c409` |
| Player input | `7124d068ce3d01eb71b80ba3b6f96fe0f22c2a981bac86042391badd2eca2ddd` |
| Recorded states | `7a7bae2b44e180d0eda3e8f83b2a9ac3d5be5f67fcab48e152209a02d7ca6cbe` |

These identifiers belong to the earlier playtest. The current [editable game](README.md)
includes revised rules, assets and its own recordings.
