# 0001: Kernel setup for a deterministic, windowless world

Status: decided (M1). Date: 2026-12-09.

## Versions

Checked on crates.io on 2026-12-09. All match AGENTS.md section 3.

| Crate | Pinned | Newest on crates.io |
| --- | --- | --- |
| bevy | =0.20.1 | 0.20.1 |
| avian3d | =0.8.0 | 0.8.0 |
| lightyear (not added yet) | 0.31 | 0.31.0 |
| rmcp (not added yet) | none stated | 3.13.0 |

Rust is pinned to 1.100.1, the current patch release of 1.100.
The workspace has no dependencies besides `bevy` and `avian3d`. Argument parsing, text formats and the hash are written by hand so that nothing outside section 3 is needed.

## How the world is stepped

- `App::new()` with no Bevy plugin groups. No window, no renderer, no `TimePlugin`. `App::update` is never called.
- One schedule of our own, `SimTick`, with the single-threaded executor. Avian is added with `PhysicsPlugins::new(SimTick)`.
- `Kernel::step` adds a constant 16 666 666 ns to the `Time` resource and runs `SimTick` once. Nothing reads a real clock inside the simulation. `eng bench` reads one outside it, to measure.
- Avian's interpolation plugin is disabled. It is for rendering and uses Bevy's real-time clocks.
- Avian adds two systems to Bevy's `Update` schedule (collider constructors for meshes). They never run. M1 does not use them.

## Hazards from AGENTS.md and what was done

| Hazard | Finding | Action |
| --- | --- | --- |
| Physics keeps state between ticks | True, and the state is private. | See decision 0002. |
| Avian multithreading | The `parallel` feature changes how work is split. | Feature off. Bevy's `multi_threaded` feature off. The global compute pool is created with one thread, so the core count of the machine cannot matter. |
| Background tasks | Avian optimises its collider tree in a task by default (`ColliderTreeOptimization::use_compute_task`). | Set to `false`. The optimisation runs on the simulation thread. |
| System order | Avian's inner `PhysicsSchedule` already fails on ambiguous order. Its outer sets are chained. | `SimTick` uses the single-threaded executor. Our one system, `apply_input`, is ordered before `PhysicsSystems::First`. |
| Float functions | glam uses the platform's sine and cosine by default. | Avian feature `enhanced-determinism` is on. `cargo tree` confirms `libm` and `scalar-math` on glam 0.33 (the one Bevy and Avian compute with) and `enhanced-determinism` on parry3d. |
| Hash map order | The kernel uses `BTreeMap` and sorted vectors only. | None needed. |

One thing left open: `obvhs` (Avian's collider tree) brings its own glam 0.34 without `libm`. The tree only decides the order in which overlapping pairs are found. T4 passed on three platforms and two CPU architectures, so it has not mattered so far.

## Build profiles

`dev` and `release` both use `opt-level = 3`, so tests and the release binary run the same float code. Debug assertions stay on in `dev`.

## Rejected

- `MinimalPlugins` with `TimeUpdateStrategy::ManualDuration`, as Avian's own tests do. It works, but it brings Bevy's whole main schedule and the real-time clocks into the simulation. Running one schedule by hand is smaller and has no clock to get wrong.
- `App::empty()`. Avian needs the `Schedules` and type-registry resources that `App::new()` creates.
