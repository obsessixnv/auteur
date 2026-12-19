# 0290 · Break individual flags along the walk

19 December 2026. Extends [0263](0263-paving.md).

In a low, wet shot a painted fault shares the highlight of the surrounding floor. The opening at Castle Ilex needs light to catch two worn shoulders and a thin exposed bed between them. A second independently placed flag would also restart the veins in the stone.

A flagstone course can now set `fracture` from zero to one. Each eligible flag samples a copy of the sequence used for its dressing. Both halves take their UVs from the original slab. Raising the rate adds breaks without moving the neighbouring joints or changing the next slab's atlas choice. Leave pieces under 190 mm in either direction intact. Budget 288 triangles for the pair and 96 for a whole stone. Collision still follows the support box.

The test splits 27 slabs, requires each triangle edge to have exactly one reversed mate and checks each pair stays inside one atlas cell. The generated navigation must match the unbroken route byte for byte, with visible support error below 10 mm. A separate local sweep of 162 varied layouts produced 1,148,664 triangles with no open edges. This checks topology. Wet highlights and silhouettes still need a walk at the intended lens height.

```sh
python3 -B -m unittest -v authoring.architecture.test_paving
```
