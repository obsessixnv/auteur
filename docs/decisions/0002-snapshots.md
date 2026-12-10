# 0002: What a snapshot holds

Status: **decided by the director, 2026-12-10: replay from tick 0 is the exact snapshot. No physics-engine spike.** See "Decided" at the end. First written 2026-12-09.

## The finding

A world rebuilt from the position, rotation and velocities of every body is equal to the original at that tick and different one tick later. In the M1 scene, rebuilt at tick 300: 93 of 123 bodies differ at tick 301, largest position error 0.95 mm, growing every tick. The test `a_world_rebuilt_from_body_state_alone_diverges` keeps this on record.

The cause is state that Avian 0.8 keeps between ticks:

| State | Where | Why it matters |
| --- | --- | --- |
| Contact pairs, manifolds and their stored impulses | `ContactGraph` | The solver starts each tick from last tick's impulses |
| Which constraint is in which colour | `ConstraintGraph` | Fixes the order constraints are solved in. Depends on the order contacts began |
| Islands and sleep timers | `PhysicsIslands`, `BodyIslandNode`, `SleepTimer` | Decide which bodies are simulated |
| Solver body slots | `SolverBodies`, `SolverBodyIndex` | Index order |
| Collider tree | `ColliderTrees`, `MovedProxies`, `EnlargedProxies` | Updated in place. Decides the order pairs are found |
| Joint graph | `JointGraph` | Order |
| Bevy change ticks | every component | Avian uses `Changed`, `Added` and `LastPhysicsTick` in about 100 places. A restored world looks "all new" |

`ContactGraph` and `ConstraintGraph` have private fields and no constructor that takes their contents. Their edge IDs come from the history of contacts starting and ending. They implement `Clone` but not Serde, even with Avian's `serialize` feature. So this state can be neither written to a file nor rebuilt in the same order through Avian's public API.

This is a limit of Avian, not of Bevy's storage. Everything the kernel itself puts in the world restores exactly.

## What is implemented

A snapshot is text: the world at the start of the current **epoch** as a scene, plus the inputs applied since. Restoring builds that scene and steps through those inputs. `Kernel::with_epoch_ticks(scene, E)` sets the epoch length:

- **E = 0 (default): one epoch, never ends.** The snapshot holds the scene and every input since tick 0. Restoring replays from tick 0. Physics is untouched.
- **E > 0: every E ticks the kernel throws the Bevy world away and builds a new one from the values a snapshot holds.** The uninterrupted run and the restored run do the same rebuilds, so they agree by construction. A snapshot holds at most E − 1 inputs.

`eng run`, `eng snapshot` and `eng bench` take `--epoch E`. T1, T2 and T3 pass with E = 0 and with E = 60.

## Measured cost (AMD Ryzen 7 PRO 2700, release build, M1 scene, 6000 ticks)

| Epoch | Ticks per second | Restore cost | Effect on physics |
| --- | --- | --- | --- |
| 0 | 7305 | replay from tick 0: 0.2 s for tick 300, grows with the tick | none |
| 600 | 5931 | at most 599 ticks | a jolt every 10 s |
| 60 | 2173 | at most 59 ticks | a jolt every second |

One rebuild costs about 18 ms in the M1 scene, most of it Bevy and Avian setting up schedules again. The jolt: the solver loses its stored impulses, so resting contacts are solved cold for one tick. In a stack of 10 boxes at rest, peak speed is 0.006 m/s without epochs and 0.10 m/s with them. Measure again with `cargo test --release -p kernel --test experiment -- --ignored --nocapture`.

## Options for the director

1. **Replay from tick 0 (the default now).** Exact and fast to simulate. Restore time grows with session length: a 20-minute session is 72 000 ticks, about 10 s here. Fine for agent test runs of a few hundred ticks. Too slow for a peer joining late in M5 or M6.
2. **Epochs.** Restore time has a limit, but every epoch costs 18 ms and a visible jolt. A judge that measures motion would see the jolt. Not recommended as the default.
3. **Patch Avian** to read and write its graphs. Exact snapshots at any tick with no jolt. We would carry a fork of a pinned dependency, and Bevy's change ticks and table order would still need the same treatment.
4. **Keep physics state in storage we own**, with an engine whose whole state serialises (Rapier documents this), driven from the kernel and mirrored into Bevy. This changes section 3 of AGENTS.md.

My recommendation: keep option 1 through M2 to M4, where runs are short, and spend one short spike on option 4 before M5, where bounded restore becomes a requirement.

## Rejected

- **Writing Avian's resources to the snapshot.** Not possible: private fields, no Serde.
- **Re-creating contacts in a new world and copying impulses in through collision hooks.** The impulses could be set, but the colour of each constraint and the order of edges come from history and cannot be set. The result would be close, not bit-identical.
- **Resetting the world in place at an epoch (despawn and respawn).** Entity generations and free lists would differ from a fresh process, and Avian orders work by `Entity`. A new `App` is the only reset that is equal in both.

## Notes for later sessions

- `Kernel` keeps the scene of the epoch start. Shapes, joints and gravity are read only from there, because nothing in M1 changes them. When M2 makes them editable at run time, capture must read them from the world.
- Epoch rebuilds wake every body and reset sleep timers.

## Decided 2026-12-10

1. **The exact snapshot is replay from tick 0** (option 1). Options 3 and 4 are not pursued; there is no spike on another physics engine.
2. **A late joiner gets state from the host**, so M5 needs no restore with a bounded cost.
3. **A cold fork is added**: on request, a new world is built from the position, rotation and velocities of every body at a tick. It is a new timeline, not a copy: it equals the original at that tick and can differ from the next tick on (the finding at the top). Epochs stay as they are; a cold fork is the same rebuild done once, on request.
   - `Kernel::cold_fork()` gives the new world and leaves the original as it is.
   - `eng fork <world> --at-tick T --inputs <log> --out <snapshot>` writes it; `eng resume` runs it.
   - `fork` in `eng live` and `eng mcp` replaces the running world with its cold fork.
   - A snapshot of a fork starts at the fork: the bodies at that tick and nothing to replay. A snapshot may therefore start at any tick.
4. **Judges ignore a settle window after a cold fork or an edit.** `Kernel::disturbed_at()` is the tick of the last cold build (fork, epoch, or a restore that starts at one) or of the last edit other than of velocities alone. For `judges::SETTLE_TICKS` = **30 ticks** (0.5 s) after it, every judge counts the tick and takes no number. The ticks show in the report (`measured at 90 of 120 ticks`), and a judge with no measured tick fails with `no evidence`.

### How the window was chosen

`cargo test --release -p judges --test settle -- --ignored --nocapture`, 2026-12-10. Speeds are from positions over one tick.

Cold fork, against the same world not forked, 240 ticks:

| World | Fork at tick | Largest change of a judge's number, as part of its tolerance | Extra speed of the fastest body | Last tick with more than 5 mm/s extra |
| --- | --- | --- | --- | --- |
| m4_handle and m4_reach, fault and fixed | 1 to 600 | 0.000 | at most 0.0008 m/s | none |
| stack of 10 boxes at rest, intents between neighbours | 120 to 1200 | 0.045 | 0.077 m/s | 18 |
| m1 chaos, at rest | 300, 600 | 0.000 | at most 0.0003 m/s | none |
| m1 chaos, in motion | 60, 150 | 1.56 and 0.66, to the end of the run | 3.1 and 1.7 m/s | never ends |

An edit to a world at rest (120, 300 and 600 ticks old gave the same numbers):

| Edit | Last tick a judge is over tolerance | Fastest body | Last tick over 0.05 m/s |
| --- | --- | --- | --- |
| m4_handle `22.anchor2 0 0.03 0` | 2 | 14.6 m/s at tick 1 | 17 |
| m4_reach `20.limits -2 0.5` | 2 | 3.7 m/s at tick 1 | 6 |
| m4_reach `5.position 0.3 1.72 0.6` | 4 | 6.9 m/s at tick 4 | 18 |

The longest time back to rest is 18 ticks, for the stack after a fork and for a moved handle. 30 ticks is that with a margin of two thirds.

### Limits

- **No window makes a forked moving world equal to the original.** In the chaos scene in motion the fork is a different future for as long as it runs. The window covers the solver's jolt, not this. A fork is for "go on from here", never for comparing with the original tick by tick.
- The window is one number for every world. A heavier or softer world than the test worlds may need longer to rest. The measurement is kept as a test so it can be run on any world.
- A rule that moves a body by setting its position every tick keeps the window open, and the judges then measure nothing and fail with `no evidence`. Rules that set velocities do not.
- The first ticks of a world built from a file are not in a window: the M4 worlds start in a pose they do not rest in, and that fall is content, not a jolt. `eng review --judge-from T` is for that.
