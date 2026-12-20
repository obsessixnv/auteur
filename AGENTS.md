# Auteur coding guide

Read [the director’s notes](docs/director.md) first. Then read this guide
in full and the [README](README.md). See the [build guide](BUILD.md)
for build instructions. Read the [decisions](docs/decisions/README.md),
[current plan](docs/plan.md) and [authoring handover](docs/milestones/authoring.md) before making changes.
For work inside a game, use the [author guide](docs/game-author.md).

## 1. What this repository is

Auteur is a Rust game engine built on Bevy. An agent edits a text world
and TypeScript rules. The human reviewer, called the director, sets the
constraints, reviews films and decides which changes to accept. The
examples exercise the engine through its author interface. Keep their
game logic outside the core.

For the current priorities and exit tests see the [engine plan](docs/plan.md).
The [Night 5 report](docs/milestones/night-5-report.md) records existing scene and controller evidence.
The director’s pending film and gameplay decisions remain open.

## 2. Invariants

These hold for every change. If a task seems to require breaking one, stop and ask.

1. **One source of truth.** Every value exists in exactly one place. Never copy a value into a second file or component.
2. **State lives in the world.** Authored state is text files in git. Runtime state is the world. Nothing else holds game state.
3. **The simulation is deterministic and windowless.** Fixed tick, no wall-clock time, no unseeded randomness, no dependence on iteration order of hash maps or on entity IDs.
4. **The core knows no game concepts.** Numbered players identify input streams. Keep player behaviour, level design, character controllers, camera rigs and genre-specific logic outside core crates.
5. **The engine never calls an AI model.** It produces numbers, frames and logs. The connected agent does the reasoning.
6. **Bevy stays underneath.** Bevy types must not appear in any public API meant for game authors (from M3 on).
7. **Every check has a tolerance and a budget.** A check without a pass threshold is not finished.

## 3. Stack

Use the pins in `rust-toolchain.toml`, the Cargo manifests, `Cargo.lock`
and `package-lock.json`. Check the exact release before adding a package.
Report a mismatch instead of selecting another version silently.

| Part | Built with | Boundary |
| --- | --- | --- |
| Toolchain | Rust 1.100.1, edition 2024, rustfmt, Clippy | Keep dev and release optimisation aligned. |
| Simulation | Bevy 0.20.1 with defaults off, Avian 3D 0.8.0 with XPBD and enhanced determinism | The kernel uses fixed 60 Hz ticks, sorted stable IDs and 6 solver substeps by default. |
| Authored worlds | The local text readers in `store` and `kernel` | `.world` and `.director` have different owners. The original `.scene` remains supported. |
| Game rules | TypeScript 7.0.2, Node.js, embedded V8 via `v8` 158.1.0, libm 0.2.16 | CI uses Node 24. Run `npm ci`. Node and the installed compiler are used when loading rules. |
| Agent interface | rmcp 3.13.0 over stdio, Tokio 1.54.1 in the lockfile | Live and MCP use the same session and checks. The local review page belongs to the director. |
| Networking | Lightyear 0.31.0 for the in-memory link, standard-library TCP for two to four local windows | The host owns the world, events and outcome. Local sockets bind only 127.0.0.1. Lobby and voice use a stand-in. |
| Pictures and play | Bevy PBR, PNG, winit, X11, Wayland and audio in `render` | Films and windows share lighting, materials, skinned characters and timed effects. Optional FFmpeg assembles MP4 files. Input adapters use Linux joystick events and Windows XInput. |
| Assets | Local static glTF 2.0 subset, WAV PCM and one shape provider | Bevy audio and glTF were approved. The offline glTF reader uses rmcp's JSON re-export. Audio uses Bevy with locally decoded PCM. |
| Test tools | Python 3 standard library, Node, Rust integration tests, GitHub Actions | Python builds fixtures, runs the second spread, aggregates measurements and compares traces. |

**Do not write Bevy, Avian or Lightyear code from memory.** Their APIs change every release and your training data is older than the pinned versions. Before using an API, read it in the docs for the pinned version on docs.rs, or in the crate source under `~/.cargo/registry`. If a call does not compile, read the source before trying again.

## 4. Repository layout

Create a directory only when the current milestone needs it.

| Path | Responsibility |
| --- | --- |
| [crates/kernel](crates/kernel/) | Fixed ticks, physics, torque-limited motors, stable IDs, controls, effects, input logs, hashes, snapshots, forks and edits |
| [crates/store](crates/store/) | World and director files, atomic changes, intent drives, glTF and WAV imports, shape recipes |
| [crates/script](crates/script/) | Strict TypeScript compilation, rule checks, deadlines, V8 bindings and the [public API](crates/script/api/engine.d.ts) |
| [crates/judges](crates/judges/) | Contact distance, joint limits, foot sliding, mesh gaps and evidence counts |
| [crates/mcp](crates/mcp/) | Session commands, stdio server, review listener, evidence and decision queue |
| [crates/net](crates/net/) | Host, client, prediction, interpolation, binary state patches, simulated link, loopback and platform stand-in |
| [crates/render](crates/render/) | Off-screen pictures, films, window stage, controls, input events and sound playback |
| [crates/cli](crates/cli/) | The `eng` program, profiling, highlights, controller mapping, play loops and process-level tests |
| [review](review/) | HTML template, sample proposals, pending options in `queue/`, decisions in `records/` and `choices/` when made |
| [scenes](scenes/) | M1–M5 fixtures, local play, generated models and sounds, scale, walking and [jointed characters](scenes/body/) |
| [games](games/) | [The Sable Orchard](games/briar/), the active game |
| [starters](starters/) | Editable project generators used by the authoring CLI |
| [fixtures](fixtures/) | Engine inputs, recorded controls, [scenario tests](fixtures/SPREAD.md) and [multiplayer checks](fixtures/PARTY.md) |
| [docs](docs/) | Author guide, numbered decisions, reports, audit evidence, films and reproduction scripts |
| [.github/workflows/ci.yml](.github/workflows/ci.yml) | Linux, Windows and macOS checks, scale trace comparison and Linux and Windows [program artifacts](docs/decisions/0036-ci-artifacts.md) |
| `target/` | Ignored build output, temporary rule projects, generated scale and walk worlds, pending review evidence |

## 5. Vocabulary and contracts

- A **world** holds the state at a tick. The last nonblank line of an authored world is `world.complete`. A missing marker rejects the entire change.
- A **director file** owns all intents, their anchors and tolerances, fixed fields and the joint tolerance. Joint anchors remain in the world. Each intent names two different bodies. Preserve the opening director settings throughout a session.
- A **tick** is one simulation step. Wall time can pace a window, time a command or stop a stuck rule. It cannot change a simulation result.
- A **stable ID** identifies an authored object across runs. Keep Bevy entity handles internal. Order simulation results by stable ID.
- An **input log** describes named actions by tick and player. With the same starting world and rules it determines the replay. Treat text entries as recorded game data.
- The **state hash** covers body poses and velocities, values, controls, active effects and outcome. Compare hashes at matching ticks. A hash alone does not identify a rule file or all of a world's structure.
- An exact **snapshot** restores by replay. A **cold fork** starts with a fresh solver. Keep the distinction in [0002](docs/decisions/0002-snapshots.md).
- A **rule** runs before physics. Changes commit together. Reject mutable state outside the function. An interrupt names the offending rule. A failed reload keeps the running world and rules.
- A **judge** reads the world without changing it. Keep the tolerance, budget and sample count visible. No evidence is a failure. Never use a pose edit to conceal sliding during the settling window.
- A **review** records what was shown. A **queue entry** compares measured alternatives without applying them. Approval, rejection and choosing an option are director actions.

## 6. How to work

- **Done means observed.** A task is done only when its test passes and you have run it and read the output. Never report done on work you did not run.
- **Stop at the pass test.** Do not polish beyond it. Do not add features that no test asks for.
- **Record decisions.** Any choice a later session would need goes in `docs/decisions/`, including approaches you tried and rejected, with the reason.
- **Read before you start.** At the start of each session read `docs/decisions/` and the current milestone report. Later decisions supersede historical reports.
- **Small steps.** One passing test per commit. Keep the build and all earlier tests green. Report pre-existing failures separately. Never weaken a test or tolerance to get a pass.
- **Stop and ask the human** before adding a dependency not listed in section 3, changing a pinned version, changing an invariant, or choosing between designs listed as open in section 8.
- **If a design question has no answer**, write the options and trade-offs in `docs/decisions/` as "open" and ask. Do not pick silently.

## 7. Milestones and checks

Track priorities and acceptance tests in the [engine plan](docs/plan.md).
The [earlier assessment](docs/plan-2026-12-12.md) preserves the director’s scores.
Use the [handover](docs/milestones/authoring.md) for recent authoring results.

| Milestone | Result | Evidence |
| --- | --- | --- |
| M1, deterministic kernel | Passed repeat, restore, fork and cross-machine comparisons. Measured speed. | [M1](docs/milestones/m1-report.md) |
| M2, world store | A one-value change applies in place and the diff names just that value. | [M2](docs/milestones/m2-report.md) |
| M3, game rules | A one-line rule edit runs within one second. V8 was selected. | [M3](docs/milestones/m3-report.md) |
| M4, agent interface and judges | Five independent author runs fixed two planted faults using measurements. | [M4](docs/milestones/m4-report.md) and [audit](docs/milestones/audit-m2-m4.md) |
| F2, drawing | Hashes agree with and without drawing. Repeated PNGs match on one machine. | [F2](docs/milestones/f2-report.md) |
| M5, review and peers | The two-peer event test passed at 200 ms. The director's approval from a film alone is still required. | [M5](docs/milestones/m5-report.md) and [current host protocol](docs/decisions/0014-host-sends-state.md) |
| Original spread and play | Four games exercise API v2, named inputs and recordings. | [Original spread](docs/milestones/spread-report.md) |
| Night 3 | Audit, review, play, network measurements, a fifth game, models, audio, profiling, walking, queued decisions, scale, controls, four more games, highlights, local recipes and CI builds. | [Item-by-item results](docs/milestones/night-3-report.md) |
| Night 4 | Bounded character drives, three co-op games, lighting and skins, single-brief author trials and regression checks. | [Rung table](docs/milestones/night-4-report.md) and [author evidence](docs/milestones/night-4-authors/README.md) |
| M6, first game slice | Future goal of four people playing a 20-minute Steam session without a crash or desynchronisation. Local stand-ins do not establish this. | [Platform boundary](docs/decisions/0011-platform-stand-in.md) |

Keep the M1 checks when changing storage or physics. Repeat 600 ticks,
restore tick 300 in another process through tick 600, compare equal
and different input forks, compare the whole trace across systems and
report ticks per second. Read [0001](docs/decisions/0001-kernel-setup.md)
and [0002](docs/decisions/0002-snapshots.md) for ordering, floating point,
warm starts and epoch trade-offs. For M2 and M3, keep the one-second
budgets inside the engine, measured through the first updated tick.

Run relevant tests before committing. From the repository root, typical
checks are

```sh
cargo fmt --all -- --check
cargo build --locked --workspace --bin eng
cargo test --locked --workspace --no-fail-fast -- --include-ignored --nocapture
python3 fixtures/spread2.py
```

The ignored cases include benchmarks. A run without graphics hardware
or a display can report missing coverage. Check the output for
`SKIPPED` before claiming the rendering or window tests passed.

**Regression checks.** The night 3 shortfall in
`three_clients_at_100_ms_each_way` was fixed by
[preserving short inputs at admission](docs/decisions/0047-join-history.md).
Keep the minimum of four contact starts and the replay and error
checks. For character controllers, test repeated loads in one world
as well as independent trials. Consult the current rung table for
unresolved failures. Report the test, tick, evidence and possible
causes. Keep the failing case visible until it is resolved.

## 8. Decisions for the director

- The M5 film still needs the director's own verdict. The [reach alternatives](review/queue/faabd8594fbb4923.json) also await a choice. Never file a real decision on the director's behalf.
- The [one-value-per-line format](docs/decisions/0004-world-file-format.md) remains provisional. Use [0016](docs/decisions/0016-director-intents.md) for the current ownership and completion rules.
- V8, exact replay snapshots, host authority with local prediction, intents beside tolerances and engine-measured reload time are settled. Follow the [decision index](docs/decisions/README.md) for details.
- A note marked **provisional, chosen unattended** records a reversible implementation choice. Keep its status until the director changes it.

## 9. Scope

Work to the requested milestone. Current scope includes the local review
page, off-screen films, play windows, controllers, UI controls, generated
fixtures, local sound and shape recipes. Keep simulation independent of
the window, device and renderer. Local play and review stay on loopback.
The platform module is a stand-in. An editor, external platform integration,
hosted services, mobile or console ports, an installer and publishing
require separate instructions.
