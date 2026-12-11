# Engine: instructions for coding agents

Read this file fully before doing anything. It is the only context you need.

## 1. What this repository is

A game engine whose main user is an AI coding agent and whose reviewer is a human ("the director").
It is built in Rust on top of Bevy. You are building the engine itself, not a game.

Current milestone: **M5, review surface and two peers** (section 7). M1 to M4 are done; their reports are in `docs/milestones/`.

## 2. Invariants

These hold for every change. If a task seems to require breaking one, stop and ask.

1. **One source of truth.** Every value exists in exactly one place. Never copy a value into a second file or component.
2. **State lives in the world.** Authored state is text files in git. Runtime state is the world. Nothing else holds game state.
3. **The simulation is deterministic and windowless.** Fixed tick, no wall-clock time, no unseeded randomness, no dependence on iteration order of hash maps or on entity IDs.
4. **The core knows no game concepts.** No "player", "level", "character controller", "camera rig" or any genre idea in core crates.
5. **The engine never calls an AI model.** It produces numbers, frames and logs. The connected agent does the reasoning.
6. **Bevy stays underneath.** Bevy types must not appear in any public API meant for game authors (from M3 on).
7. **Every check has a tolerance and a budget.** A check without a pass threshold is not finished.

## 3. Stack

| Part | Choice | Notes |
| --- | --- | --- |
| Engine code | Rust 1.100 (stable) | Pin it in `rust-toolchain.toml`. Lightyear needs 1.97.1 or newer |
| Engine base | Bevy 0.20.1 | Pinned. Never upgrade without asking |
| Physics | Avian 3D 0.8 | The release that supports Bevy 0.20 |
| Networking (M5) | Lightyear 0.31 | Supports Bevy 0.20. Not needed before M5 |
| Game logic (M3) | TypeScript, checked with TypeScript 7 | Runs in V8 through the `v8` crate (decision 0006). Node and npm are needed for development only. Script math goes through `libm` |
| Rendering (F2) | Bevy's own rendering features (`bevy_pbr`, `png`) | Approved 2026-12-10. Enabled only in `crates/render`. Off-screen, no window, no windowing library |
| Agent interface (M4) | Our own MCP server and CLI | Same command set in both. Build the server on `rmcp`, the official Rust SDK for MCP, which needs `tokio` |

These versions were checked on 2026-12-09. Confirm each one on crates.io before adding it, and report any mismatch instead of picking a different version yourself.

**Do not write Bevy, Avian or Lightyear code from memory.** Their APIs change every release and your training data is older than the pinned versions. Before using an API, read it in the docs for the pinned version on docs.rs, or in the crate source under `~/.cargo/registry`. If a call does not compile, read the source; do not guess a second time.

## 4. Repository layout

Create a directory only when the current milestone needs it.

```
crates/kernel/     world, tick loop, stable IDs, hashing, snapshot, fork, replay   (M1)
crates/cli/        the `eng` command                                               (M1)
crates/store/      text world files and transactions                               (M2)
crates/script/     TypeScript host and game-author API                             (M3)
crates/judges/     motion, visual, play and performance checks                     (M4)
crates/mcp/        MCP server                                                      (M4)
crates/net/        host sends state: host, clients, test link (Lightyear); platform stand-in, room: lobby and voice  (M5, M6 groundwork)
crates/render/     off-screen drawing of the world, films; the window of `eng play`  (F2)
review/            local review page                                               (M5)
scenes/            test scenes as text
games/             four small games of the spread test: world, rules, inputs; shared/ holds rule code they share
docs/decisions/    one file per decision: NNNN-short-title.md
docs/milestones/   one report per milestone
```

## 5. Vocabulary

- **World**: all runtime state of a game at one tick.
- **Tick**: one fixed simulation step. The kernel advances only when told to step.
- **Stable ID**: our own identifier component on every entity. Bevy `Entity` values are never stored, hashed or compared.
- **Input log**: the ordered list of inputs per tick. A world plus an input log fully determines the future.
- **State hash**: a hash of the world at one tick, computed over entities sorted by stable ID.
- **Snapshot**: a serialized world that can be restored into a fresh process.
- **Fork**: two worlds restored from one snapshot that then run independently.
- **Replay**: re-running an input log from a snapshot or from tick 0.
- **Judge** (M4): code that measures a result and returns numbers with pass or fail.
- **Intent** (M3): a stated constraint such as "hands hold the handles", stored as data.

## 6. How to work

- **Done means observed.** A task is done only when its test passes and you have run it and read the output. Never report done on work you did not run.
- **Stop at the pass test.** Do not polish beyond it. Do not add features that no test asks for.
- **Record decisions.** Any choice a later session would need goes in `docs/decisions/`, including approaches you tried and rejected, with the reason.
- **Read before you start.** At the start of each session read `docs/decisions/` and the current milestone report.
- **Small steps.** One passing test per commit. Keep the build and all earlier tests green.
- **Stop and ask the human** before: adding a dependency not listed in section 3, changing a pinned version, changing an invariant, or choosing between designs listed as open in section 8.
- **If a design question has no answer**, write the options and trade-offs in `docs/decisions/` as "open" and ask. Do not pick silently.

## 7. Milestones

### M1: kernel spike (done)

**Question to answer:** can a windowless Bevy world with Avian physics be snapshotted, forked and replayed with bit-identical results?

**Build**

1. A Cargo workspace with `crates/kernel` (library) and `crates/cli` (binary `eng`).
2. A windowless app: Bevy without rendering or windowing plugins, Avian 3D, a fixed tick of 60 per second. Time advances only through `step(n)`. No real-time clock anywhere.
3. A stable ID component, assigned in deterministic order.
4. A test scene in `scenes/` that is chaotic on purpose: at least 100 dynamic bodies in stacks, several joints with limits, and one body driven by inputs from the input log.
5. An input log format in text, one record per tick.
6. A state hash over position, rotation, linear velocity and angular velocity of every body, using the raw bits of each float, in stable-ID order.
7. Snapshot to a file and restore into a fresh world in a new process.
8. CLI commands:
   - `eng run <scene> --ticks N --inputs <log> --hashes <out>` writes one hash per tick
   - `eng snapshot <scene> --at-tick T --inputs <log> --out <file>`
   - `eng resume <snapshot> --ticks N --inputs <log> --hashes <out>`
   - `eng bench <scene> --ticks N` prints ticks per second

**Pass tests**

- **T1 repeat:** two fresh runs of 600 ticks with the same input log give the same hash at every tick.
- **T2 resume:** snapshot at tick 300, restore in a new process, run to tick 600. Hashes for ticks 300 to 600 equal those of the uninterrupted run.
- **T3 fork:** two restores of one snapshot with the same inputs give equal hashes. With different inputs the hashes differ.
- **T4 cross-machine:** the hash file from `eng run` is identical on two different machines. Add CI on Linux and Windows if available. Otherwise produce the file and ask the human to run the second machine.
- **T5 speed:** report ticks per second from `eng bench`. No threshold yet; record the number.

**Known hazards, check these first**

- Physics keeps internal state between ticks, such as contact data used to warm-start the solver. If the snapshot misses it, T2 fails even when T1 passes. Find out what Avian keeps and either snapshot it or rebuild it deterministically.
- Avian's multithreading feature can change results between runs. Start with it disabled.
- Bevy runs systems in parallel and may order ambiguous systems differently between runs. Give every simulation system an explicit order.
- Float functions such as sine and cosine can differ between platforms. Check whether the math crates offer a software-math feature for cross-platform determinism, and enable it if so.
- Hash map iteration order differs between runs. Never iterate one inside the simulation.

**If a test cannot pass**

Do not hide it and do not weaken the test. Write down exactly which test fails, at which tick, and why. Then propose options, for example: replay from tick 0 with periodic checkpoints, or our own storage in place of Bevy's for simulated state.

**Deliver**

`docs/milestones/m1-report.md` with: result of T1 to T5 with command output, what broke and how it was fixed, the ticks-per-second number, and a recommendation to keep Bevy's storage or replace it.

### Later milestones

| # | Name | Pass test |
| --- | --- | --- |
| M2 | World store | A value changed in a text file updates the running world with no restart, and the diff shows only that value |
| M3 | Game layer | A one-line rule change in TypeScript is running within one second of saving |
| M4 | Agent interface and first judges | A connected agent fixes a planted "hand off the handle" bug and proves it with judge numbers. First judges: contact distance, foot sliding, joint limits, mesh gaps |
| M5 | Review surface and two peers | The director approves a change from a film alone, and two simulated peers agree on one event under 200 ms of simulated lag |
| M6 | First game slice | Four people play one 20-minute session on Steam with no desync and no crash |

## 8. Open decisions (the human decides)

- Script runtime: **decided 2026-12-10: V8** (decision 0006).
- Network model: **decided 2026-12-10: one host owns the state, with prediction for the local player.**
- Text format for world files: **accepted as provisional 2026-12-10** (decision 0004).
- What a snapshot holds: **decided 2026-12-10: replay from tick 0 is the exact snapshot; a cold fork on request; no physics-engine spike** (decision 0002).
- Where tolerances are: **decided 2026-12-10: in the director's file beside the world file** (decision 0008).

## 9. Out of scope

Do not build any of these unless a milestone asks for it: an editor or any GUI, rendering beyond what F2 asked for (boxes and balls, one light, flat colours, off-screen), audio, asset generation, any call to an AI model, a game or gameplay code, console or mobile targets, an installer, a website.
