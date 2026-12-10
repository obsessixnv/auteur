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
| `foot_sliding` | each `plant` | how far the anchor moved over the other body since the tick before, as a speed, while they are within 0.01 m at both ticks, m/s | the intent |
| `joint_limits` | every joint | how far past its limits, rad or m | `world.joint_tolerance`, default 0.01 |

Over a run of ticks a `Watch` keeps the worst number of each. One line per thing:

```
FAIL contact_distance 30: worst 0.2749 m at tick 1, tolerance 0.02 m, measured at 120 of 120 ticks
```

"Measured at M of N ticks" is there because a `plant` whose bodies do not touch has nothing to measure.

## Choices

- **Judges read the same state the hash covers**, through the kernel's public API. A judge cannot see something a snapshot would lose.
- **The joint angles use the same definitions as Avian's solver** (copied from its XPBD code, with the source named in comments), so the judge and the solver cannot disagree about what "the angle" is.
- **Judges are plain functions with no state of their own.** Running them does not change a hash (test `judging_does_not_change_the_world`).

## Known limits

- **Avian's joints are soft.** Under impact, joints in the M1 chaos scene go up to 0.058 rad past their limits. A `joint_limits` failure can be the solver and not the content. The tolerance is one value for the whole world; a per-joint one may be needed.
- **A changed value jolts the world.** For a few ticks after an edit, judges show the jolt (0.16 rad at the wrist after the M4 fix). The `judge` description tells the agent to run some ticks first. There is no automatic settling.
- `mesh_gaps` measures two collider shapes, boxes and balls. There are no meshes in the engine yet, so the name is ahead of the thing.
- `foot_sliding` has one fixed distance for "touching", 0.01 m.

## Added 2026-12-10: no evidence is a fail

Decided by the director. A judge that has no number for a thing at any tick of a run gives `no evidence`, and that counts as a fail:

```
FAIL foot_sliding 32: no evidence, tolerance 0.05 m/s, measured at 0 of 120 ticks
```

The rule is in one place (`Watch::verdicts`), so it holds for every judge, present and future. Tests: `a_judge_with_no_samples_has_no_evidence_and_fails`, and the foot in the air in `foot_sliding_is_the_speed_over_the_ground_while_touching`.

A consequence: `judge 0` looks at one tick, and one tick has no motion in it, so `foot_sliding` has no evidence there and fails. To judge sliding, run ticks.

## Added 2026-12-10: motion is measured from positions

Decided by the director. `foot_sliding` used the velocities the simulation reports. It now uses positions at two ticks next to each other: where the anchor is on the other body, in that body's frame, now and one tick ago. The distance between the two, times 60, is the speed. Both ticks must have the bodies touching. The first tick of a run has no tick before it, so a run of N ticks measures at most N - 1.

The other three judges already read positions only. No judge reads a reported velocity now.

### Why a resting body reports 0.7 rad/s

Found by the agent in M4 run 3 and reproduced in a world of three bodies (the test `foot_sliding_is_measured_from_positions_not_from_reported_velocity`): an arm on a hinge that rests on a bar.

What was measured:

| | |
| --- | --- |
| Reported angular velocity of the arm, about its own long axis | 2.4 rad/s, steady for 600 ticks |
| The same with the bar under the middle of the arm | 0.5 rad/s |
| The same with the bar under the other edge of the arm | 3.3 rad/s the other way |
| The same with no contact (the hinge's limit holds the arm above the bar) | 0 |
| Change of the arm's rotation over 300 ticks | under 0.002 |
| Speed of a point on the arm from its positions, worst tick | 0.044 m/s (0.7 mm in a tick) |
| Speed of the same point from the reported velocity | 0.17 m/s |

So the arm is not turning. It jitters by less than a millimetre a tick around one pose, and the reported velocity is about four times what the positions show and has a steady sign that the motion does not have.

The cause is that Avian 0.8 solves contacts and joints with two different methods that do not know about each other (read in its source, `dynamics/solver/schedule.rs` and `dynamics/solver/xpbd/plugin.rs`):

1. In each substep the contact solver works on velocities. It sees a box pressed on a bar off its centre and gives it a spin about the axis that is cheapest to turn, the arm's long axis. It does not know a hinge forbids that spin.
2. Positions are integrated with that velocity, so the arm turns a little.
3. The joint solver runs after, on positions (XPBD). It turns the arm back, and takes the correction out of the velocity.
4. The next substep the contact pushes again.

The two never agree, and the velocity that is written back at the end of a tick is what is left over from their argument. It depends on where the contact is, which is why it changes with the bar's place and goes away with the contact. I did not trace which term leaves the remainder.

What follows from it:

- Reported velocities of a body that is held by a joint and also touches something are not its motion. Judges do not use them.
- **Rules can still read them** (`body.velocity`, `body.angularVelocity` in the author API). A rule that acts on the velocity of such a body acts on noise.
- The jitter is real, if small: 0.044 m/s at the worst tick is close to the 0.05 tolerance of the M4 world's `plant`. A foot held by joints and standing on something could fail `foot_sliding` on jitter alone. Measuring over more than one tick would average it out; that is a change to what the number means, so it is not done.

## Added 2026-12-10: values can be marked as fixed

Decided by the director: "intent data can mark values as fixed". M4 runs 3 and 4 showed the need. The second test world can be put right by raising the handle or by letting the shoulder bend further, and the file could not say which of the two the director would accept. Both agents raised the handle, and one asked.

A `fixed` line is intent data: it has a stable ID and it states what is wanted, here what a fix may not touch.

```
40.fixed 5 20.limits 30.anchor2 world.gravity
```

Each word after `fixed` is one value (`20.limits`) or a stable ID alone (`5`: every value of body, joint or intent 5, and 5 may not be removed). A word that names nothing in the file is an error, so a slip does not leave a value open.

A running session treats a fixed value as it treats a tolerance (decision 0008): a file in which one is changed is refused whole, with the reason for each line, `(fixed by 40)`. The `fixed` lines themselves are the director's too. `status` lists what is fixed, so an agent can know before it tries.

Nothing is fixed unless a line says so. An intent's own anchors and bodies can be fixed like any other value (`40.fixed 30`); they are not by default.

Tests: `fixed_lines_round_trip_and_mark_values_as_the_directors` (store), `m4_a_fixed_value_is_refused_and_another_fix_is_taken` (over MCP: with the handle fixed, raising it is refused, taking the mark away is refused, and widening the shoulder limit is taken and passes 6 of 6).

Rejected: a mark on the value's own line (`5.position! 0.3 1.5 0.6`). It would change the meaning of a line by one character, and a diff of the value would then also be a diff of the mark.

The same limit as for tolerances holds: this guards a running session, not the file.

## Changed 2026-12-10: where tolerances and fixed lines are

The `N.tolerance`, `world.joint_tolerance` and `N.fixed` lines shown above are now in the director's file, not in the world file (decision 0008, last section). Their form and meaning are unchanged.
