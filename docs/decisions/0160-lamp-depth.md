# 0160. Show the same lights on the first frame and after a cut

Provisional, chosen unattended.

An agent often renders one picture of an unfamiliar game. That picture needs to agree with the same instant in motion. At picture 493 of the Saltline rescue, 721 pixels differed between an isolated request and a request that also included picture 276. All differences disappeared when the three boatyard lamps were removed. The isolated shot had lost their light.

## What happened

Bevy 0.20.1 divides a camera's view into clusters for local lights. The default configuration uses the furthest clusterable object reported by GPU readback. With a new camera the depth went from 1,000 m to 5 m for several draws before reaching 220.94 m. A cut from picture 276 inherited 257.62 m. Several draws could agree while the information was still missing. Waiting for two equal pictures was insufficient.

The [camera setup](../../crates/render/src/style.rs) now fixes the grid's far depth to the same perspective projection used to draw the scene. The number of slices, light radii and visibility checks are unchanged. Lights near the camera may share larger clusters, so heavily lit scenes may cost more. This choice avoids a GPU stall or an arbitrary number of rehearsal frames. Revisit it if the camera exposes a custom far plane.

## Checks

Run `cargo test --locked --release -p render --test lighting -- --nocapture` on a machine with a graphics adapter. The added test requires a lamp to brighten over 500 pixels on the first draw, compared with an unlit control. A cut away and back must give the same pixels. The earlier renderer brightened zero.

On the RTX 3060, render the `rescue` case at 1920 × 1080 PBR with `--pictures 493` and then `--pictures 276,493`. On `82c6694` the PNGs differed. With the revised renderer both matched the earlier lit picture byte for byte. All four replays produced the same 2,311 state lines. This checks repeatability on one device and driver.
