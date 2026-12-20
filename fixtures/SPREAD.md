# Four more games

After building `eng`, run the commands below from the repository root.
Use `target/debug/eng` if the program is outside your search path.
Escape closes each game. To play a recording, append the input and tick
limit shown in the table.

| Game | Controls and goal | Recording |
| --- | --- | --- |
| [Hoist](hoist/) | Both hold Space in their own windows. Player 1 steers left and right, player 2 up and down. Take the yellow crate through both gaps into the green dock in 15 seconds. | `--inputs fixtures/hoist/duet.log --for 300` |
| [Crossfade](crossfade/) | Click a square to invert its row and column. The intersection flips once. Light all 64 in at most 12 moves. | `--inputs fixtures/crossfade/solve.log --for 260` |
| [Echo](echo/) | Listen. Press Left for a low note and Right for a high note while the bar is in the green band. Answer all eight notes once each. | `--inputs fixtures/echo/perfect.log --for 420` |
| [Sift](sift/) | Steer the basket with Left and Right. Catch round gold fruit for one point each. Blue husks cost two points. Reach 54 by the end of 16 rows. | `--inputs fixtures/sift/harvest.log --for 480` |

```sh
eng play fixtures/hoist/game.world --rules fixtures/hoist/rules
eng play fixtures/crossfade/game.world --rules fixtures/crossfade/rules
eng play fixtures/echo/game.world --rules fixtures/echo/rules
eng play fixtures/sift/game.world --rules fixtures/sift/rules
```

With two people on one keyboard, Hoist uses Space and Left/Right for
player 1, J and I/K for player 2. For separate windows, start the first
command in one terminal and the second in another on the same machine.

```sh
eng host fixtures/hoist/game.world --rules fixtures/hoist/rules
eng join
```

The two local windows can play `--inputs fixtures/hoist/host.log --for 600`
on the host and `--inputs fixtures/hoist/guest.log` on the guest. The
combined log [session.log](hoist/session.log) preserves the actual times
the host received each input. A scheduled demo can miss a gate if the
guest gets behind. [late.log](hoist/late.log) is such a run.

## Reproduce the checks

```sh
cargo build --locked --workspace --bin eng
python3 fixtures/spread2.py
python3 docs/milestones/night-3-perf.py hoist crossfade echo sift
```

Each scenario runs in two separate processes. The test checks the
replayed hashes, body positions, scores, sounds and negative controls.
The input recordings are readable without Python. Running `make.py`
in Crossfade, Echo or Sift reproduces those generated boards, sounds
and recordings. `python3 fixtures/echo/demo.py` combines Echo's recorded
sound requests with a film using the local ffmpeg program.
