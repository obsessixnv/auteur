# 0268 · Let dressed cloth trail the body on pivots of its own

Provisional, chosen unattended on 19 December 2026.

[0255](0255-wardrobe.md) weights the mantle, cape and skirt to the body's
18 pivots with authored lag. They turn with the trunk as one piece. In
play the camera sits behind that cloth, so it needs to move a moment
after the body does.

## Resolution

`dress(directory, sway=True)`, or `--sway` on the command line, adds up to
ten hanging pivots per actor at IDs `base+70` to `base+79`. A design asks
for one with `outfit.swing(part, parent, anchor, length, ...)` and weights
cloth to the returned slot. The call returns `None` without sway, so one
design serves both modes and the default build is unchanged.

`dress` then writes each pivot as a static body without collision, ten
world values named `ws<ID>_*` and [rules/wardrobe_sway.ts](../../authoring/wardrobe/sway.ts)
with the pivot table. The rule is self-contained. A host does not call it.

Each pivot is a damped pendulum on its parent. The tip is pulled toward a
rest direction that mixes the parent's own down with true vertical, is
kept from passing through the body on the side named by `keep`, and is
held inside a cone. The pivot is placed on the parent and turned along
the pendulum. Rules read poses from the start of the tick, so the anchor
leads the parent by its last step. A step over 25 cm resets the pendulum.

Sway is world state. The pivots and their values enter the state hash,
replay, restore and forks. A dressed scene with sway therefore has hashes
of its own. It must not change what the fight decides.

Apply `roster.place` and `roster.instance` before fitting. At tick zero a
hanging pivot starts at its parent's authored pose. The roster rejects
an attempt to relocate a fighter with external pivots. A failed fit
leaves the original directory usable. Removing a fit checks the
generated file list and hashes, including the fitted scene and rule,
so an edit survives an attempted removal.

## Evidence

`python3 -B scenes/wardrobe/check.py OUT --full --pictures --package`, pinned engine:

| Measurement | Result | Limit |
| --- | --- | --- |
| Second build and second run | files, world text and all 621 hashes identical | identical |
| Fight | every value outside `ws*`, every sound and all 6 contacts equal the build without sway | identical |
| Swing over the drill | skirt 24°, mantle 30°, cape 30° at most from the parent | at least 8° once, never past the pivot's cone plus 50° of lean |
| Joints | 15 joints, 780,000 rays per outfit on the swung poses, none open | none open |
| Opt-out | `undress` restores the world bytes and removes the rule | identical |

In a copy of the integrated crossing the recorded win kept every game
value, sound and level change over 3,601 ticks with sway spliced in.
Frames are under `/mnt/ssd/auteur-night/dec19/c29b/sway`.

The integrated crossing exposed a 13.12 m stretch at tick zero when
placement followed fitting. Placing first fixed the opening frame.
All 115 transforms in a fresh fit matched the repair, and ticks 1
through 3,600 kept the same hashes as the previous crossing.

## Tried and set aside

| Approach | Why it went |
| --- | --- |
| Sway without state, from the current pose alone | A pendulum needs its last position and speed. Without them cloth can lean but cannot trail or settle. |
| Keeping the dressed hashes equal to the undressed scene | Not possible once the pivots are bodies. The check compares what the fight decides instead. |
| Placing the pivot on the parent's pose as read | That pose is a tick old, which opens a seam of up to a step's length at the yoke. The anchor leads by the last step. |
| Moving the fighter after fitting | The roster only moves the fighter's own pivots. Its hanging cloth starts at the previous spawn point until the first simulation step. |

## Limits

* One pendulum per garment. Folds do not travel along the cloth and a
  blow or wind does not move it.
* The cone and the `keep` side stand in for collision with the body.
  A deep crouch can still lay the skirt into the thigh plates.
