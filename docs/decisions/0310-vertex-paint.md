# 0310 · Paint the corners of a model in linear light

20 December 2026. A pier is damp near the ground while the capitals
above it stay dry. Both use the same stone. A body tint reaches the
whole pier. Making another set of maps for every variation gives up
texture sharing and still repeats each mark at the UV boundary.

## Decision

Accept an optional glTF `COLOR_0` of linear RGB multipliers. Require
one finite 32-bit float triplet in 0 to 1 per position. Keep the
existing opaque material contract. Reject alpha, normalized integers
and sparse storage here. Carry the values through tangent splits,
simplification and the second level of detail. Protect boundaries
where coincident corners disagree. The reducer can still refuse a
budget.

The direct view and the static light bake interpolate the three
multipliers at the sample. Emission retains its own mask. The
experimental ray query uses the triangle mean on a secondary hit,
alongside the object's average diffuse texture. Store the loss from
white as three bytes in the unused component of the face normal.
Their packed integer fits exactly in a float. Zero keeps the former
result for all unpainted hits.

Use `AUT3D004` for editor scenes containing paint. Each mesh carries
a stride of 32 or 44 bytes. Keep the previous encoding when there
is no paint, including collider exports. The editor interpolates the paint in
linear light and uses the same gamma approximation as the body tint.

For architecture, [a wash](../../authoring/architecture/README.md#paint-a-wash)
selects final material names in one assembly. Evaluate the field in
metres on the rotated geometry before translation. Corners on either
side of a texture seam get the same value. Leave unaffected batches
alone. Changing a wash invalidates that assembly in the geometry
cache and preserves the material maps.

## Evidence

On the flask import, the accepted mesh and its 1,700 triangle
detail level kept the same positions, indices and tangents with
and without paint. Every retained colour matched the function of
position that produced it. Both imports refused a budget of 1,500.

Two cards shared white maps at 640 × 360. Paint the right card from
red to blue. Average 16 × 16 pixels at x = 434 and y = 95 and 265.
The same three samples on the left card at x = 206, including the
middle at y = 179, kept their rounded RGB values.

| Mode | Upper RGB | Lower RGB |
| --- | --- | --- |
| PBR | 211, 63, 110 | 98, 59, 215 |
| Balanced | 210, 61, 108 | 97, 57, 215 |
| Judge | 193, 61, 92 | 92, 62, 195 |
| Rays | 212, 67, 115 | 103, 63, 216 |

Chrome with software WebGL showed the same gradient in the editor.
Switching to colliders and back restored every pixel. The native
import, renderer and CLI suites passed 98, 165 and 108 tests. The
architecture suite passed 69, including local material substitution,
cache reuse, identical geometry and unchanged replay under paint.
