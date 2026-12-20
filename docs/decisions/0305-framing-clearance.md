# 0305 · Keep room around a subject

20 December 2026. A camera can still see the centre of a fighter when
the edge of a pier hides the blade. A single bad frame can disappear
in an average over a cutscene.

## Decision

Give the [framing check](../../authoring/framing.py) one optional integer
limit. With `--min-clear-rays N`, require at least N clear positions in
the [existing five by three grid](0177-framing.md) for each measured
picture of each target. Accept 1 through 15. Use `min_clear_rays` on
the MCP tool. Omit it to keep the previous report and verdict.

Count a position if it projects on screen and its ray has no crossing
within the configured depth interval and mesh selection. An entirely
off-screen grid has zero clear positions. Skip filtered pictures. Keep
the separate limits for blocked centres and missing subjects, including
when those limits allow a failure. The [group](0199-framing-group.md)
still requires all subjects and the shared camera movement to pass.

Report the threshold, the number of pictures below it and the earliest
worst picture under `clearance`. Include the first failure if any in
`first.clearance`. At each of these moments, `clear + hits + outside`
equals 15. These are counts of grid positions. The outer `outside`
field still counts frames. Reuse the native rows. The trace, recording
and simulation formats stay the same.

## Checks

* With a clear centre, clip one column. Require a pass at 12 and a
  failure at 15. Check the first tied minimum and reject 0 and 16.
* Obscure just the second subject while allowing all blocked centres.
  Require the overall failure and the same measurements through MCP.
* In a seven-state recording with two selected pictures, count exactly
  two failures. Changing a skipped state must still fail verification.
* During the Crown Garden salute, the old track crosses a pier. Matching
  all 14,346 states still allows a different camera. For the selected
  garden meshes the old view fell short on 27 of 73 pictures for the
  Grafter and 15 for Avel. Cutting to the shoulder clears all 2,190
  positions. Inspect the pictures as well. A clear grid says nothing
  about a blade beyond the patch or the density of the fog.
