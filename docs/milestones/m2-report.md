# M2 report: world store

Date: 2026-12-09.

## Pass test

> A value changed in a text file updates the running world with no restart, and the diff shows only that value.

**Pass.** The test is `crates/cli/tests/m2.rs`; `cargo test` runs it.

| Check | Result | Tolerance or budget |
| --- | --- | --- |
| The value reaches the running world, same process, next tick | Pass | The hash one tick later must differ from the unchanged run |
| Time from saving the file to the stepped world | 2.5 ms (5.8 ms with epochs) | Budget 1 s |
| `eng diff` shows only that value | Pass | Exactly one line |
| The file differs in only that value | Pass | Exactly one line |
| A bad change is rejected whole and the world goes on | Pass | Hash at tick 300 equals the M1 reference |
| The same change at the same tick gives the same world | Pass | Bit-identical hashes at ticks 301 and 600 |
| A snapshot taken after the change restores to the same world | Pass | Bit-identical hashes at ticks 301 and 600 |
| The world file gives the same world as the M1 scene | Pass | Hash at tick 300 equals the M1 reference |

All M1 tests still pass, and `scenes/m1_hashes_a.txt` is unchanged.

## What it looks like

One world kept running; the file edited with `sed` between two commands:

```
$ eng convert scenes/m1_chaos.scene --out demo.world
$ eng live demo.world --inputs scenes/m1_inputs_a.log
step 300
ok tick 300 hash b70de5e87fddcd58
        (in another shell: sed -i 's/^104.shape box 1 0.5 1$/104.shape box 1 0.5 2/' demo.world)
step 1
~ 104.shape box 1 0.5 1 -> box 1 0.5 2
ok tick 301 hash 7fdcc044e375e789
body 104
position [-4.9286284, 2.2444272, -0.07059136]
...
```

Without the change the hash at tick 301 is `c626fcd4d3165ccf`. Box 104 kept the position it had reached; only its shape changed.

```
$ diff demo_old.world demo.world
32c32
< 104.shape box 1 0.5 1
---
> 104.shape box 1 0.5 2
$ eng diff demo_old.world demo.world
~ 104.shape box 1 0.5 1 -> box 1 0.5 2
```

## What was built

- **`crates/store`**: the world file format (`format.rs`), the diff between two files as lines and as edits (`diff.rs`), and `Store::sync`, which applies what changed in the file to a running world.
- **Kernel edits** (`crates/kernel/src/edit.rs`): `Edit` (gravity, add body, set values of a body, add or replace joint, remove) and `Kernel::apply`, all or nothing. Edits are recorded with their tick and travel in snapshots.
- **CLI**: `eng live`, `eng diff`, `eng convert`. `run`, `snapshot` and `bench` read world files too.

How a change reaches the world, and why the file is read at each step and not watched, is in decision 0005.

## What broke and how it was fixed

1. **A resting body ignored its new shape.** Avian reuses the contacts of bodies that have not moved. Fixed by taking the collider off and on. Details in decision 0005.
2. **A sleeping body ignored some edits.** Fixed by marking its position changed, which wakes it.
3. **Deep overlap after a large shape change is resolved slowly and the body may sleep while overlapping.** Not fixed; recorded as a limit in decision 0005.

## Needs the director

- **Decision 0004, the world file format.** Section 8 says this is yours to decide at the start of M2. You were away, so I implemented my recommendation (one value per line, `owner.field value`) as a provisional default and wrote up five options. Changing it touches one file of about 170 lines. Until you choose, the M1 scene format is kept alongside it.
- Decision 0002 (snapshots) is still open. M2 was built on replay, which is what I recommended there; edits are simply more lines in the replay log.
