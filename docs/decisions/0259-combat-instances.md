# 0259 · Share a rig without sharing the outcome of its strikes

Provisional, chosen unattended on 18 December 2026.

The first roaming guard needed the same two-handed rig as the player
with a different spawn, timing, allegiance and damage. A visual copy
alone could still hit with the player's weapon. Copying numeric strings
could change an asset path or a coordinate.

Use [combatInstance](../../authoring/combat/roster.ts) for the attack
edges, guard volumes and hurt zones of a contiguous rig. Require each
of these references to lie in the declared span. Leave immutable motion
data, action IDs and cancel windows alone. For the [world rows](../../authoring/combat/roster.py)
start with the pose function's parts. Copy the non-colliding static
pivots, change the owners and deform joint list, insert the new pose
and keep the same asset paths. Refuse external joints, reused owners
and unrecognised fields on an instance. A mount or driven value might
need a separate ID or control.

The first attempt only allocated memory for the new fighter. The
first active player strike queried `cb100_hit300` at tick 274 and
failed. Every attacker remembers the last strike on **each** potential
victim independently. Generate the complete set of declarations with
the old roster and the additional actor. Emit only the missing rows.
This also covers a change of team during a fight.

Run `python3 -B -m unittest authoring.combat.test_roster`. Compare the
whole declared state with a three-person allocation from scratch. Test
real shield and sword owners, numeric filenames, missing pivots, external
joints, non-finite poses and reused IDs. A native 620-step check in the
district then crossed the original failure with a moving hero, a shield
guard in the court and a third actor below the stair. The contacts in
that run concern only the first two fighters. A separate encounter must
test decisions by the third.
