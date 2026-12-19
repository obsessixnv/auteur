# 0288 · Resize a carving about its seat

19 December 2026

A figure and its carved surround have dozens of dependent dimensions. Changing the height of the doorway should leave the figure's footing, the spacing between copies and the pattern on each fold predictable. Manually scaling every diameter, control point and sweep radius introduced separate copies of the same sculpt.

Allow a positive uniform `scale` on architectural `items` groups and named `use` instances. Compose the factor below the placement and repeat station. Apply it when transforming points. Keep the rotation axes unit length so normal and tangent directions stay valid. A child placement inherits the parent's factor, including along an arch. The local surface chart stays attached to the carving, including glass and dressed stone. A relief map still has the physical depth given in the shared material. Rigid assembly transforms, explicit collision boxes and the world format are unchanged.

Each local factor and cumulative product must be in [0.01, 100]. Existing position, batch size, nesting and triangle limits still apply. A compiler change invalidates the local architecture cache. For a different profile in one dimension, edit the recipe.

Run `python3 -B -m unittest authoring.test_architecture.Architecture.test_hung_groups_keep_anchor_normals_and_chart`. The test reads the exported glTF. It checks every vertex against a half-size instance and a nested double-size insert within one micrometre, requires identical indices, normals and UVs, and rejects invalid factors.
