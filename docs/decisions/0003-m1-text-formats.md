# 0003: Text formats used in M1

Status: decided for M1 only. The world file format is an open decision for M2 (AGENTS.md section 8). Date: 2026-12-09.

- **Scene** (`scenes/*.scene`): one body or joint per line, stable ID first. Described in `crates/kernel/src/scene.rs`.
- **Input log** (`scenes/*.log`): `tick x y z`, integers, one record per tick. A missing tick is the zero input. Described in `crates/kernel/src/input.rs`.
- **Hash file**: `tick hash` per line, the starting tick included, so `--ticks 600` gives 601 lines. The hash is 64-bit FNV-1a over, for each rigid body in stable-ID order: the ID, then the raw bits of position, rotation, linear velocity and angular velocity, little-endian.
- **Snapshot**: a short header, the inputs to replay and the edits made (M2, decision 0005), then a scene. Described in `crates/kernel/src/snapshot.rs` and decision 0002.

## Floats in text

Floats are written with Rust's `Display`, which gives the shortest decimal that parses back to the same bits. Parsing is correctly rounded on every platform. So text is exact, and a human can still read it. Inputs are integers; the scene gives the scale.

Rotations are used exactly as written. The parser rejects a quaternion that is not unit length rather than normalising it, because normalising on load would change bits each time a snapshot is restored.

## Stable IDs

IDs are written in the scene. Entities are spawned in ID order, bodies first, then joints. Bevy `Entity` values are used only to tell Avian which bodies a joint connects, inside one world build.

## Test data

`scenes/m1_chaos.scene` and the two input logs were generated once by a throwaway script and are now the source. `m1_inputs_b.log` equals `m1_inputs_a.log` up to tick 299 and differs from tick 300. `m1_hashes_a.txt` is the output of `eng run` on Linux x86-64 and is what T4 compares against.
