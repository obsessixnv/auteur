# 0156. Present the earned frame while the disk flushes a checkpoint

Provisional, chosen unattended.

The first packaged Saltline run took 2.886 seconds between ticks 2,305 and 2,306. The player filed the report on that tick. Two reruns with warm and cold graphics caches did not repeat the stall. The first run had no I/O trace, so the exact cause remains unknown.

## Decision

Keep [the save format and replay checks](0112-levels.md). In a local campaign window, freeze the bytes of a checkpoint at the event tick. Hand the bytes and sole ownership of the slot to one writer. While it flushes and replaces the file, the player can keep driving. Check for errors every frame, including when paused. Before the next checkpoint or a normal return from play, join any pending writer and propagate errors. A writer failure cannot enable a later save to overwrite a file from another session.

Keep `run`, `film` and verification synchronous. The simulation makes no decisions based on the time a write takes. The window can still block if two checkpoints occur faster than the disk can write them. An abrupt shutdown during a write can lose the latest checkpoint. The prior completed save stays in place until the new one is published. There is no queue of unbounded snapshots. Undo by removing the opt-in call in the campaign window and the polling and finishing calls.

## A controlled delay

In two isolated source copies, insert a 350 ms delay before `tmp.sync_all()` in [the save path](../../crates/cli/src/levels/save.rs). Use `3513639` and the changed window. Build each copy separately. The delay is absent from the shipped executable.

Use [Saltline](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md), the `rescue` controls, a new `--progress` path for each run, `--for 2365 --pacing summary --size 1920x1080 --audio off` and a 120 Hz headless Gamescope display. Compare all 2,366 state lines and every save byte. Require zero missing poses and a maximum gameplay interval under 50 ms with the writer. Record the separate 16.67 ms frame budget as well.

| Runs in order | Old worst gameplay interval | Window writer worst | Skipped poses, old → writer |
| --- | ---: | ---: | ---: |
| PBR, old first | 361.951 ms | 18.670 ms | 4 → 0 |
| Balanced, writer first | 363.158 ms | 16.021 ms | 4 → 0 |
| PBR, writer first | 360.978 ms | 13.563 ms | 4 → 0 |

All six runs produced the same states and saves. The slowest writer run still had three intervals over 16.67 ms. The two other writer runs had none. [The tests](../../crates/cli/src/levels/save/tests.rs) hold a writer behind a gate, poll it 120 times, surface errors, submit eight successive checkpoints, preserve the original inputs and reject replacement of a competing file.
