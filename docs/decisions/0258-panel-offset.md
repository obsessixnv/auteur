# 0258. Move screen artwork with two named values

Provisional, chosen unattended.

A focus mark can follow a projected point without hundreds of preplaced
copies. Keep the [screen artwork](0155-screen-artwork.md) passive.
The [panel](../../crates/store/src/panel.rs) has an optional pair of
value names. The first is a displacement to the right, the second down,
both in logical pixels on the 640 × 360 canvas.

```text
world.atlas art/marks.png
value.lock_dx 0
value.lock_dy 0
value.lock_on 0
774.panel 308 168 24 24
774.crop 0 0 128 128
774.offset lock_dx lock_dy
774.show lock_on
```

In the rule that calculated the [following camera](0252-follow-camera.md)
use the point and camera from the same picture. A point behind the near
plane has no projection. Supply an additional visibility test when the
mark should disappear behind a wall.

```ts
const p = followProject(shot, point);
w.set("lock_on", p ? 1 : 0);
if (p) {
  w.set("lock_dx", 640 * p.u - 320);
  w.set("lock_dy", 360 * p.v - 180);
}
```

Keep the authored destination fully inside the canvas and the entire
strip inside the atlas. Require both named values when loading a level.
A missing binding during a live edit hides the panel. The offset can be
locked as a director field. The [dependency index](../../authoring/index.py)
links both names to the panel.

Resolve visibility, opacity, frame, fill and each digit as before.
Translate each resulting quad and intersect it with the canvas.
An entirely outside quad is absent. A crossing quad keeps its original
scale by trimming the corresponding sides of the source crop. Clip before
narrowing double precision offsets to single precision coordinates.
Skip zero displacement on each axis. Retain the full selected tile for
[linear filtering](0216-panel-edges.md), even at a cut through a gradient.
The native renderer and mounted trace share this calculation. No new
clock, shader, input target or simulation event is involved.

## Checks

```sh
cargo test --release --locked -p store --test textures -- panels
cargo test --release --locked -p render --test panels -- --nocapture
python3 -B -m unittest -v authoring.test_project.Workflow.test_offset_panel_clips_the_recording_without_taking_pointer_hover
```

The native PBR check compares a 1280 × 720 reference with a shift of
half a logical pixel and four corner crossings. It uses both fill directions, a
frame strip, three digits and a one-texel swatch next to magenta gutters.
On the RTX 3060, all five moves had zero channel differences over the
visible artwork. No neighbouring blue leaked in. A first draw at picture
80 matched the sequential result and reversing the seek restored the
original picture. The authoring check verifies clipped quads in a replay,
the frame query and unchanged pointer hover underneath.

In a 620-step sparring run the mark tracked the second actor's waist.
Its centre stayed within 0.000021 logical pixels per axis of a separate
projection of the recorded pivot and camera. With the same values and
rules, the prior engine, the new engine with no offset and the new engine
with zero displacement agreed on 621 states and five native PNGs.
