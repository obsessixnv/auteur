# 0093. Textured models measured in metres

**provisional, chosen unattended**

Keep the [original checks](0023-models.md). A recipe can request
`longest 0.32` to set the largest dimension to 32 cm after node scaling,
with the existing scale and size bounds. It cannot also specify
`scale`. The output stays within 20,000 triangles and the recipe
budget. Over-budget imports still fail unless the recipe explicitly
opts in with `simplify yes`. Validate the entire source, including
unused vertices, connectivity, normals and UVs, before any reduction.
Allow at most 80,000 source triangles with this option. Recheck the
result, including orientation, valid UVs and bounds. If the requested
budget is impossible, refuse it and preserve the last accepted world.

`N.shape fit` takes the tight local box of the scaled mesh and centres
the visible vertices on the box. Rotate the two together. Write
`fit` on round trips, keep the resolved dimensions in the simulation
and report changes of those dimensions on `N.shape` for the director's
fixed-value checks. A fitted box leaves space around curves and
indentations. Explicit collider shapes remain available.

One opaque glTF material uses UV0, an sRGB colour map, a tangent-space
normal map, and a linear map with green roughness and blue metalness.
Read PNGs from sibling files or embedded data. Cap each dimension
at 4096 and each picture at 4,194,304 pixels. Refuse remote paths,
incomplete materials, missing data and unusable projections. Include
image bytes in asset identity. Build a fresh tangent basis on the
accepted geometry. Keep painting and drawing out of the state hash.
The local provider is only invoked by an explicit rebuild. Import and
play must never run a generator.

## Pass tests before the first full run

Use 20 seeds with different profiles, colours, scales, triangle
budgets, placements and rotations. Each must actually shed triangles,
retain one connected component and all extrema, fit the approved size
within 0.01 mm and keep every vertex inside the collider within 0.01 mm.
Rebuilding identical recipes must reproduce identical bytes. Roll a
fitted dynamic body down onto a floor, check actual contacts and compare
its whole simulation trace with the same explicit box. A material-only
edit must change no simulation hash. Compare pictures of the accepted
geometry with a full-detail import. Toggle the colour, normals and
roughness separately, holding the others and the camera fixed, and
measure the changed pixels. Keep bad-source tests, including reloads
under a director lock.

## Packages and undo

Two direct edges use the exact packages already in Cargo.lock under
Bevy. `png 0.18.1` (MIT OR Apache-2.0) is for bounded, windowless PNG
decoding and local encoding. `bevy_mikktspace 1.0.0`
(Zlib AND (MIT OR Apache-2.0)) generates a tangent basis with the
same convention as the renderer. These do not download another
package. Neither API appears in the world or rule interface.

Undo by setting explicit box dimensions, removing the textured model
line and using an original static mesh and its unmodified recipe.
The importer and surface modules isolate the new paths.

## Reject the inside of a prop

Provisional, chosen unattended. Before and after simplification, check
the direction of each triangle against its average normal. Require
opposite directions along shared edges of faces with matching vertex
positions and normals, including UV splits. Treat a sharp normal seam
as a potential split. Refuse a normal opposed to every incident face.
This does not prove that a shell encloses a solid. Open sheets are
valid assets. Preserve the supported material subset by failing on
unhandled drawing properties instead of silently ignoring them.

Undo by removing the orientation check and supported field lists.
Leave the independent failure examples in the test suite.
