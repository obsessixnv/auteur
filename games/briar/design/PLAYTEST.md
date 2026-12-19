# Production log

## 19 December 2026 · Starting point

Clean game source directory. The toolchain check passed with the native
release engine fingerprint `3b6beb21651715df` and TypeScript 7.0.2.
The [art target](graft-stair.png) is a generated concept. Verify gameplay
and captures separately following the [production brief](BRIEF.md).

## 19 December 2026 · The Graft Stair

The first encounter runs in the native player. It includes a lockable
Warden, shears, a physical pavise, two directions of travel on sixteen
stone treads, a fighting camera, gauges, contact audio, impacts and retry.
The rest of the castle is still in production. The recorded time covers a single practiced encounter.

The four `./game check --case NAME` cases below use input logs.
Their checks require the named outcome and material cues where listed.

| Name | Ticks | What to check |
| --- | ---: | --- |
| `smoke` | 60 | Idle pose, no terminal outcome |
| `gate` | 734 | Shield deflection, wound, metal, parry and Warden down |
| `return` | 1,010 | Grafter loses, falls and respawns |
| `stone` | 160 | Strike a column and hear stone chips |

An independent draft build and the full-detail project matched through
all 735 states of the gate recording. After relocating the native Linux
package, `--verify` matched both the full gate trace and all 1,011 states
of the death and retry trace.

The first lighting inspection found the front edges of the treads
covered by mortar. Reorienting the courses exposed the worn edges. A
low wall then hid the finish during a rightward evade. The lens now
rises over the coping calculated from the same coordinates as the
collider. Impact preparation moved into warmup after the first cut stalled
for 548 ms on one RTX 3060 run. Keep testing native frame delivery as
more of the castle opens.

Remaining issues in this pass include the exposed south end of the walk,
the empty space beyond the illuminated arch, clipping during a fall on
the stairs and thin detailing on the higher roofs. The swinging doors
have hinge pivots. They do not yet open onto an accessible return route.

The relocated package also replayed all 735 matching states in a real
1280 × 720 play window on an isolated virtual KWin display, using the
RTX 3060. The first run took 16.34 s to be ready. Of 733 gameplay
intervals the median was 16.67 ms, 95th percentile 19.38 ms and worst
41.56 ms. Seven poses were skipped. These are local results with muted
window audio. The sound cues are included in replay tests and films.
