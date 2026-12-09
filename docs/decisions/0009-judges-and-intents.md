# 0009: Judges and intents

Status: decided for M4. Date: 2026-12-10.

## Intents

An intent is a line in the world file that states what should be true. It has a stable ID, two bodies, optional anchor points in each body's frame, and a tolerance.

```
30.intent hold 4 5
30.anchor1 0 0 0.075
30.anchor2 0 0.03 0
30.tolerance 0.02
```

| Intent | Means |
| --- | --- |
| `hold a b` | the anchor on `a` is at the anchor on `b` |
| `touch a b` | the surfaces of `a` and `b` touch |
| `plant a b` | while `a` touches `b`, its anchor does not move over `b` |

An intent does nothing to the world. It is not a joint. The kernel does not know intents exist (invariant 4): they are in `crates/store`, and only judges read them.

**A tolerance is required.** A world file with an intent and no tolerance is rejected (invariant 7).

## Judges

A judge reads one tick and gives one number per thing it watches. It never changes the world and never decides what to do.

| Judge | Watches | Number | Tolerance from |
| --- | --- | --- | --- |
| `contact_distance` | each `hold` | distance between the two anchor points, m | the intent |
| `mesh_gaps` | each `touch` | distance between the two surfaces, m (Avian's own distance query) | the intent |
| `foot_sliding` | each `plant` | speed of the anchor over the other body while they are within 0.01 m, m/s | the intent |
| `joint_limits` | every joint | how far past its limits, rad or m | `world.joint_tolerance`, default 0.01 |

Over a run of ticks a `Watch` keeps the worst number of each. One line per thing:

```
FAIL contact_distance 30: worst 0.2749 m at tick 1, tolerance 0.02 m, measured at 120 of 120 ticks
```

"Measured at M of N ticks" is there because a `plant` whose bodies do not touch has nothing to measure. A foot in the air is not a sliding foot, so those ticks do not fail.

## Choices

- **Judges read the same state the hash covers**, through the kernel's public API. A judge cannot see something a snapshot would lose.
- **The joint angles use the same definitions as Avian's solver** (copied from its XPBD code, with the source named in comments), so the judge and the solver cannot disagree about what "the angle" is.
- **Judges are plain functions with no state of their own.** Running them does not change a hash (test `judging_does_not_change_the_world`).

## Known limits

- **Avian's joints are soft.** Under impact, joints in the M1 chaos scene go up to 0.058 rad past their limits. A `joint_limits` failure can be the solver and not the content. The tolerance is one value for the whole world; a per-joint one may be needed.
- **A changed value jolts the world.** For a few ticks after an edit, judges show the jolt (0.16 rad at the wrist after the M4 fix). The `judge` description tells the agent to run some ticks first. There is no automatic settling.
- **A body at rest can report a velocity that is not zero.** In `scenes/m4_reach.world` the arm reports 0.7 rad/s around its long axis and does not turn: a contact and a joint push against each other each tick. A judge that reads velocities (`foot_sliding`) can fail on a body that does not move. A judge that compares positions over ticks would not have this problem.
- `mesh_gaps` measures two collider shapes, boxes and balls. There are no meshes in the engine yet, so the name is ahead of the thing.
- **A foot that never lands passes `foot_sliding`**, with `measured at 0 of N ticks` in its line. The reader has to look at that count. A `plant` that is never measured should probably be its own result, neither pass nor fail.
- `foot_sliding` has one fixed distance for "touching", 0.01 m.
