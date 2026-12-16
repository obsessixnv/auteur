# 0150 · Declare the number of pieces in a rigid model

Provisional, chosen unattended.

The mirrors, cab and recovery equipment on a vehicle move together. A single connected surface forced an artist to weld unrelated vertices, invent strips of geometry, or give each fitting its own body. The last approach also made the rules responsible for keeping every fitting aligned on each tick.

## Contract

One static glTF mesh can contain several connected components in its single triangle primitive. Add `parts 5` to the recipe for exactly five. Omission still requires one. The importer welds identical positions at float32 precision before counting components. A shared point joins two pieces even across a UV seam. The count must be between one and the triangle budget. Unused vertices, inconsistent winding, degenerate triangles and invalid texture coordinates still fail. The checks run again after scaling, simplification and tangent construction when applicable. A distant mesh must keep the same count. Skinned actors still require one connected surface.

The recipe records the expected topology. A loose triangle or missing part can therefore break the import. The count alone cannot identify two pieces that traded places. Check a rendered view. The whole asset has one transform, one material and one physical body. Use separate bodies for moving wheels and other articulated parts.

The [fixture writer](../../scenes/look/stylised/build.py) can count components when called with `assembly=True`. It writes the resulting integer into the recipe. Check the first result before using it as a reference. Ordinary exports still require one component.

## Evidence

Run `cargo test --locked --release -p store --test models`. Two offset triangles loaded with `parts 2` retained one 0.1 m spherical collider. The importer rejected the same file with the old single-piece recipe, a joined pair with the two-piece recipe, repeated keys, impossible counts and a degenerate part.

The first textured five-piece test rig had 396 triangles. Its project audit reported the exact count. The renderer drew pictures 0 and 60 and the final campaign hash matched the headless check. A more detailed cab and recovery bed loaded as 343 parts in 6,766 triangles. Each wheel used 110 parts in 3,152 triangles. Four test-stage views shared the same final state hash before and after the bed and front assembly were added.
