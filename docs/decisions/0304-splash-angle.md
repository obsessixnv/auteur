# 0304 · Keep a perpendicular splash compact

20 December 2026. A presentation change for pigment, wet transfers and
water. The launch, trajectory, first collision and lifetime stay the same.

At the edge of a wet dial, several separate cuts read as parallel brush
strokes. A quarter of the drops could skid even when they landed head on.
The old grazing impressions also left very few detached beads on one side.

## Shape

Use the cosine of incidence at the receiving face. The projected length
of a circular footprint grows by its reciprocal. In the
[receiver frame](../../crates/render/src/effects/impact/deposits.rs)
limit this growth near grazing and reduce it for tiny drops. Keep a little
seeded variation in the extra length. Select a skid from the resulting
aspect. A high velocity along the normal can widen the mark without
switching it to a skid. Keep the centre of first contact over the collision
point as the mark stretches.

The [atlas](../../crates/render/src/effects/impact/atlas.rs) keeps the
same sixteen cells. Six compact and four directional impressions have
short fingers around the core, individual beads beyond their tips, and
smaller drops along the path of flight. Compute thickness, colour, opacity
and normals from the same boundary. The two tiny-drop cells and four
rivulets retain their outlines. The mesh and [face budgets](0300-stain-coverage.md)
are unchanged.

## Checks

* Sweep 96 seeds across normal, steep, shallow and fine strikes. A direct
  hit stays within 1.2 to 1, a steep hit within 1.3 to 1. A grazing hit
  falls between 3 and 4.02 to 1. A fine drop stays within 2 to 1.
  Recover the hit point within one micrometre.
* At half resolution, require a wet contact point, at least six separate
  groups of three or more opaque pixels, 350–1,640 wet pixels and at
  least fourteen outer pixels on either side. The old seventh impression
  had thirteen on one side. The new ten have 18–26 groups and 1,002–1,236
  wet pixels apiece. The GPU wall, floor and moving surface tests pass.
* At 1920 × 1080 compare the near side of the dial at tick 12,854 and
  the return past the scales at 13,567. The first brush study still
  stretched steep hits. Correcting incidence kept all 14,346 game
  states, events, watched fields and 4,207 cues of the same recording.
