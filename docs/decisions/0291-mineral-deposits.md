# 0291 · Let a mineral deposit affect the glint on wet stone

19 December 2026. Extends [0263](0263-paving.md).

The approach to Castle Ilex needs a surface that changes where the lamp catches it as the player walks. A pale overlay leaves the reflection intact. Raising every patch including the bottom of a puddle roughens the water.

Add optional `deposits` to procedural stone and flagstone materials. A seeded field combines metre-scaled mottling, cavity depth and the current finish. The damp boundary darkens the pigment. A dry crust can raise the surface and increase roughness. Preserve the smoothest pooled areas of paving even when the colour below them changes. Derive relief depth, occlusion and normals once, after settling. The cavity probe wraps on continuous stone and clamps at the edge of a paving chart. The author controls the colour and strength. No runtime layer, extra map or change to the walking surface is required.

The tests require 5–50% of texels raised by over eight height units in two fixed materials, a visible share of both pale and dark colour changes, identical maps at strength zero and an unchanged water surface. The first run exposed a very rough stone becoming smoother under the crust. Roughness now increases only where the current finish is smoother than the powder. A local 239-state opening walk retained every hash after five material changes. This compares simulation, with appearance checked separately on six rendered frames.

```sh
python3 -B -m unittest -v authoring.architecture.test_deposits
```
