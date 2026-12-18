# 0216. Keep linear filtering inside each panel tile

## Reproduction

The first build of The Last Sounding magnified a small swatch in its 2,048 × 3,769
interface sheet to draw the top and bottom bars of a film. At 1,280 × 720 the first
pixel of the black upper bar read RGB (14, 23, 28). The authored colour was
(1, 4, 7). The renderer sampled the transparent gutter and showed the world behind it.
The same problem can put a neighbouring digit or animation frame in a panel.

## Decision

Keep the existing linear sampler. Split the panel mesh at the centres of the first
and last texels of its selected tile. Hold the sample constant outside those lines.
The middle retains its original mapping. Each axis uses at most four coordinates,
so an active panel needs at most 16 vertices and 18 triangles in the existing batch.
A one-texel swatch needs only the original four vertices.

The store can emit the selected tile alongside a visible quad. A fill shortens the
quad. It keeps the original tile for filtering so a gradient stays fixed as a bar
empties. Frame selection and digit layout each choose their own tile first. Existing
callers of `Panel::draw` keep their interface.

Drawing an extra one-pixel ring of matching colour around every sprite worked in
the game. Keep that workaround for the frozen release. It cannot protect the seam
between consecutive digits or frames in a strip. Moving the two UV endpoints in
would blur a native-resolution image. Nearest sampling would lose smooth scaling.

## Checks

Run `cargo test --release --locked -p render --test panels -- --nocapture` with
a GPU. The new fixture puts saturated magenta next to each tile. Before the fix a
single pixel stretched across the screen read (28, 4, 28) at its centre. Require
the exact colour at every pixel of the 640 × 38 bar and zero blue from adjacent
frames. Native gradients and both directions of fractional fill must agree with
their references within one channel unit. A missing adapter leaves this check open.

On the RTX 3060, the original unpadded cinema card rendered through the new engine
and the manually padded card on the starting engine differed by at most one unit per
channel across 1,280 × 720 pixels. Both corners read (1, 4, 7). Replaying the same
Seal input through both binaries preserved all 30,500 state hashes and every sample
of the stereo mix. The store and renderer suites passed 288 tests on Linux.
