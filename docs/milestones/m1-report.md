# M1 report: kernel spike

Date: 2026-12-09. Commit under test: see `git log` for this file.

## Answer to the M1 question

> Can a windowless Bevy world with Avian physics be snapshotted, forked and replayed with bit-identical results?

**Replayed: yes.** The same scene and input log give the same hash at every tick, in every process, on Linux x86-64, Windows x86-64 and macOS ARM64.

**Snapshotted and forked: yes, but only by replay.** A snapshot that holds the bodies' state alone does not work. Avian 0.8 keeps solver state between ticks in private structures, and a world rebuilt without it leaves the original on the very next tick. The snapshot implemented here holds a scene and the inputs applied since, and restore replays them. That passes T2 and T3 as written. It is not a state snapshot, and restore time grows with the tick. Decision 0002 is open for the director.

## Results

| Test | Result |
| --- | --- |
| T1 repeat | Pass |
| T2 resume | Pass (restore replays inputs) |
| T3 fork | Pass |
| T4 cross-machine | Pass on Linux x86-64, Windows x86-64 and macOS ARM64 |
| T5 speed | 7825 ticks per second on the development machine |

The tests are in `crates/cli/tests/m1.rs`. They start the `eng` binary, so every run and every restore is a new process. `cargo test` runs them.

The scene is `scenes/m1_chaos.scene`: 100 boxes in 5 leaning stacks of 20, three chains of 6 links on revolute, spherical and distance joints with limits (18 joints), and one ball driven by the input log. 119 dynamic bodies.

### T1 repeat

```
$ eng run scenes/m1_chaos.scene --ticks 600 --inputs scenes/m1_inputs_a.log --hashes run1.txt
$ eng run scenes/m1_chaos.scene --ticks 600 --inputs scenes/m1_inputs_a.log --hashes run2.txt
$ cmp run1.txt run2.txt
T1 identical, 601 lines, 601 distinct hashes
```

601 distinct hashes means the world changes on every tick; the test checks this too.

### T2 resume

```
$ eng snapshot scenes/m1_chaos.scene --at-tick 300 --inputs scenes/m1_inputs_a.log --out t300.snap
$ eng resume t300.snap --ticks 300 --inputs scenes/m1_inputs_a.log --hashes resumed.txt
$ tail -n +301 run1.txt | cmp - resumed.txt
T2 identical, 301 lines
```

### T3 fork

```
$ eng resume t300.snap --ticks 300 --inputs scenes/m1_inputs_a.log --hashes fork_a2.txt
$ cmp resumed.txt fork_a2.txt
T3 same inputs identical
$ eng resume t300.snap --ticks 300 --inputs scenes/m1_inputs_b.log --hashes fork_b.txt
$ head -2 resumed.txt
300 b70de5e87fddcd58
301 c626fcd4d3165ccf
$ head -2 fork_b.txt
300 b70de5e87fddcd58
301 978254902525f714
T3 lines that differ: 300 of 301
```

Same world at tick 300, different at every tick after it.

### T4 cross-machine

`scenes/m1_hashes_a.txt` is the hash file from the development machine (Linux x86-64, AMD Ryzen 7 PRO 2700). CI runs `cargo test`, which compares against it, and uploads the hash file each runner produced.

```
fde783d159e9b32b0be39ff619342ba1984513a9a6ef0eedcd6772a69bc6050d  hashes-macos-latest.txt
fde783d159e9b32b0be39ff619342ba1984513a9a6ef0eedcd6772a69bc6050d  hashes-ubuntu-latest.txt
fde783d159e9b32b0be39ff619342ba1984513a9a6ef0eedcd6772a69bc6050d  hashes-windows-latest.txt
fde783d159e9b32b0be39ff619342ba1984513a9a6ef0eedcd6772a69bc6050d  scenes/m1_hashes_a.txt
```

All three runners gave the recorded file, bit for bit, across two CPU architectures. The first macOS job was cancelled by GitHub for lack of runners and passed on a rerun. CI run: https://github.com/obsessixnv/auteur/actions/runs/48370462699

### T5 speed

```
$ eng bench scenes/m1_chaos.scene --ticks 6000
6000 ticks in 0.767 s = 7825 ticks per second
```

130 times real time for 119 dynamic bodies on one thread. CI runners: 8183 (Linux), 8307 (Windows), 8389 (macOS ARM64). The bench runs with no inputs. A 600-tick run from process start, while the stacks are still falling, measured about 2000 ticks per second.

## What broke and how it was fixed

1. **A world rebuilt from body state diverges at once.** Rebuilt at tick 300 from position, rotation and velocities: equal at tick 300, 93 of 123 bodies differ at tick 301, largest position error 0.95 mm, 6.5 mm by tick 310. Cause: Avian's contact graph, constraint colours, islands, collider tree and Bevy's change ticks, listed in decision 0002. The contact and constraint graphs have private fields and no Serde support, so they can be neither saved nor rebuilt in the same order. Not fixed; worked around with replay. The test `a_world_rebuilt_from_body_state_alone_diverges` keeps the failure on record.
2. **Avian runs a background task by default** to optimise its collider tree. Turned off (`use_compute_task = false`).
3. **Avian needs Bevy's global compute pool** even with its `parallel` feature off. Without one it panics. The kernel creates it with one thread, so the machine's core count cannot change a result.
4. **`App::empty()` panics** because Avian expects resources that `App::new()` creates. Uses `App::new()`.
5. **Normalising rotations on load would change bits on every restore.** The scene parser now rejects a quaternion that is not unit length, and the kernel uses the value as written.

Nothing else broke. With one thread, one schedule and software math, Avian 0.8 was deterministic on the first run.

## Recommendation: keep Bevy's storage or replace it

**Keep Bevy's storage for what the kernel owns. Plan to move physics state out of Avian's private structures before M5.**

Bevy's storage was not the problem. Stable IDs, positions and velocities restore exactly, and stepping is deterministic across processes and operating systems. The problem is that Avian's solver state cannot be read or written.

For M2 to M4, replay from tick 0 is enough: agent test runs are a few hundred ticks, and restoring tick 300 takes 0.2 s. For M5 and M6 it is not: a peer that joins 20 minutes into a session would replay 72 000 ticks.

The kernel also has an epoch mode (`--epoch E`) that limits restore to E ticks by rebuilding the world every E ticks. It passes T1 to T3, but costs 18 ms per rebuild and jolts resting bodies, so I do not recommend it as the default. Numbers and the four options are in `docs/decisions/0002-snapshots.md`.

## Needs the director

- **Decision 0002**: which snapshot design to carry forward. My recommendation is replay now, and a short spike before M5 on a physics engine whose full state serialises. That spike would change section 3 of AGENTS.md, so it needs approval.
- **Rust 1.100.1** is pinned, the current patch of the 1.100 named in section 3.
