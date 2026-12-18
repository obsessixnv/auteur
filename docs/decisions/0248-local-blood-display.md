# 0248. Choose pigment spray and stains per window

Provisional, chosen unattended.

The [material impact launch](0239-material-impacts.md) records an event
with a position, velocity and tick. A person playing, recording or watching
can now choose how much of that event to see. Two peers can make different
choices while sharing one simulation.

## What the setting covers

| Option | Airborne pigment | Deposits |
| --- | --- | --- |
| `--blood full` | Original 84 fragments including six strands | Original wet stains, gravity runs and drying for up to 60 seconds |
| `--blood reduced` | Eight small beads lasting less than 0.6 seconds including delay | Only the two leading beads can leave spots. No runs. Fade out by two seconds from launch |
| `--blood off` | Hidden | Hidden |

Omission selects full. A reduced bead has a maximum radius of
6.5 mm before the existing speed scale. Even at the maximum scale of
1.3, the radius stays below the 9 mm threshold for wall runs. Each
choice leaves dust, sparks, the older blue water spray, chips, hot
metal, water, imported artwork and sound intact. A cut drawn directly
in a texture remains part of that texture.

Use the option in `play`, `host`, `join`, a packaged game's window or
its `--film` mode. It also works in `film`, `highlight`, `run --pictures`,
`run --cuts --stream rgba`, rendered surveys, `profile` and
`player --render pbr`. A paused director note uses the same choice as
the window. Repeated and unknown values are errors. State-only player
feedback, verification, audio-only cuts and geometry-only surveys reject
the option. A packaged game uses the engine shipped in that package.
Rebuild with the new runner to expose the switch in an older game.

## Local ownership

[`render::Blood`](../../crates/render/src/effects/impact.rs) belongs
to one renderer. Set it on `Renderer::set_blood`,
`PreparedPlay::with_blood` or `Film::with_blood`. The draw layer filters
the existing visible launch history after the simulation has fixed its
ordering and capacity. A changed setting discards cached trajectories
and clears any unneeded meshes. Selecting full again at the same tick
reconstructs the same marks.

Filtering in an impact rule would alter hashes and potentially silence
a cue. A global setting could leak between a local window and an
independently captured picture. Keep both out of the rule API, world,
network protocol, input log, package manifest and save format. A recording
can be replayed with whichever setting the viewer chooses.

## Evidence

Run these checks with the pinned compiler and a native graphics adapter.

```sh
cargo test --release --locked -p render --lib effects
cargo test --release --locked -p render --test impacts -- --nocapture
cargo test --release --locked -p cli --test impacts --test effects
cargo build --release --locked --bin eng
python3 -B scenes/impact/check.py "${CARGO_TARGET_DIR:-target}/release/eng" --pictures
```

The [mixed reel](../../scenes/impact/check.py) renders five 640 × 360 PBR
pictures over 171 states per choice. Require byte-identical hashes,
cue and status lines, camera metadata and stereo WAV files across all
three choices. The first airborne picture must show some reduced pigment
and under one quarter the full coverage. At 130 ticks full stains must
remain while reduced and off match the opening. The later sparks must
remain visible with both filters. The observed airborne changes above
ten code values were 3,676, 42 and zero colour channels respectively.
Each replay has a 60-second timeout.
