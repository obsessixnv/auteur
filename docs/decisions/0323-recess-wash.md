# 0323 · Stain sheltered joints in a rigid assembly

20 December 2026

## Why

A plaster moulding on a damp wall leaves dirt under its lip. A strap on
an oak door shelters the wood beneath it. The shared tile cannot know
where a carpenter put a strap, and an elliptical wash must be repainted
after each change to the joinery.

The artist can opt in to a local `recess` wash at assembly level. All
triangles of that assembly can shelter the named finishes. A door leaf
carries its pigment when it opens. The frame and the other leaf have
no influence. The author should split parts that move relative to one
another. This is a material change. Existing maps, illumination, contact
shadows, animation, physics and saved games remain independent.

## Generation

Keep the normal streaming path for unpainted assemblies. If the wash
is present, retain that assembly's finished batches until all material
slots have flushed. Put the receiving batches first in a temporary
packet. Each point and normal comes from the exact float32 corner
destined for glTF. Test against both sides of every face, including
faces of other materials. Return the weights to the original batch IDs
and restore the ordinary emission order. Include the release executable
digest in that assembly's cache key. Neither an unpainted assembly nor
a shared tile needs to inspect the engine binary.

Use the same acceleration structure as the diffuse light bake. Sample
a spiral on a disk with equal area per ray and project up to the
hemisphere of the surface normal. For radius r and nearest distance d
within that radius, take t = 1 − d/r. The contribution is
t²(3 − 2t). A miss contributes zero. The origin bias along the normal
is 1.2% of the radius, limited to 0.2–1 mm. Average the contributions
in a fixed order at each receiver. Interpolate from white to the chosen
linear tint, then multiply by the other washes. The resulting material
uses the existing [vertex colour path](0310-vertex-paint.md).

The build reports how many vertices saw nearby cover. Sparse meshes
can miss a detail or spread a stain across a large triangle. Extra
samples reduce angular noise but cannot add surface resolution. The
calculation ignores opacity. Keep glazing or free foliage separate
when their faces would block the rays.

## Private compiler exchange

```sh
eng recess assembly.bin --radius 0.065 --samples 32 --jobs 4 --out shelter.bin
```

All integers are unsigned 32-bit and all scalars are IEEE 754 binary32,
little endian. An eight-byte ASCII tag begins each file.

* `AUTRC001` is followed by vertex count, face count and receiver count.
  Every vertex has six scalars, local XYZ in metres and a unit normal.
  Each face has three zero-based indices. The receiver count selects
  a non-empty prefix of the vertices.
* `AUTRV001` is followed by the receiver count and one weight per
  receiver, in order, ranging from zero to one.

Reject extra data, impossible indices, non-finite fields, unnormalised
directions, empty or degenerate geometry and existing destinations. The
reader caps each count at two million. A radius of 0.005–2 metres, 8–256
samples per corner, 1–32 native workers and 128 million rays at most
bound a request. Architecture builds use their ordinary job count of
1–8. Publish the generation only after validating the reply. A failed
command leaves the requested drawing absent.

## Evidence

The release tests exercise a lid on both windings, a rear-facing
receiver, a gap beyond the selected radius, signed zero, malformed
packets and worker counts. A separate iron fitting shadows an otherwise
open face in a different batch. An authored wash multiplies its colour.
The porch fixture kept its world, PNGs, probes, geometry and native
state sequence. One and three workers gave identical directories.
A failed command, a truncated reply and NaN all left the destination
absent. Changing radius or engine version bypassed the assembly cache.

In the castle trial, nine assemblies supplied 103 batches containing
808,430 triangles. With 32 samples and a radius up to 122 mm, 830,920 of
980,016 selected corners measured some cover. All 735 gate states and
323 cue records matched the control. A dark tint over too large a radius
also obscured the exposed side of a fluted column. Compare several
radii at player distance before changing the material in a game.

```sh
cargo test --release --locked -p render --lib style::bounce::
cargo test --release --locked -p cli --bin eng recess::
cargo build --release --locked -p cli --bin eng
python3 -B -m unittest authoring.test_architecture authoring/architecture/test_*.py
```
