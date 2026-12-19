# Pursuit in the House of Wax

The Cutter can keep sight of the Grafter over a shoulder even when a
pier blocks his next step. The controller checks sight with a single
chest-height ray. A separate disc sweep checks whether his body can
follow that line. When the sweep fails, he takes a corner of the pier
or door jamb. The duel still owns his reaction time, swing, dodge and
contact with the wall.

After losing sight he follows the last position he saw, looks both ways
for 57 ticks, then walks back to his post. A fresh sighting can interrupt
the search. No new strike begins while the Grafter is hidden.

## Assembly

Call `hunt.build(root/"rules", terrain, ids=(900,))` during assembly and
append its return value before `world.complete`. Omitting `ids` installs
two inactive functions and adds no world values. Unlisted guards keep
their existing behaviour.

In `orchardDefend`, after the health and role checks, place the following
ahead of the usual distance and sight gates.

```ts
const inquiry = briarHunt(w,f,all,kind)
if (inquiry) return inquiry
```

Include `|| briarSearching(w,c.base)` in the final distance test of
`orchardRoster` so a guard can finish his return outside the active
radius. Keep the existing check for fallen actors.

The generated route table uses this room's floor and eastern approach
on one level. Its clearances suit a Cutter. A different storey, a moving
obstruction or a large shield would need separate route checks.

## Rehearsal

Use a castle build containing `walk.json` from the House of Wax.

```sh
python3 -B games/briar/hunt/check.py target/castle
```

The check steps the physical guard against controlled observations.
It tests first sight, both shoulders at every pier, both sides of the
doorway, brief occlusion, a player pressed to the jamb and the walk home.
Two different tracks behind opaque cover must produce identical pursuit.

For a native recording, watch `hunt900_phase` alongside `cb900_x`,
`cb900_z` and `cb900_move`. Phases 0 through 4 mean at post, in sight,
approaching the last sighting, looking around and returning. The last
seen coordinates are `hunt900_x` and `hunt900_z`.
