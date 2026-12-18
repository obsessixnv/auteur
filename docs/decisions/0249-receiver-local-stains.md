# 0249. Direct pigment transfer to a rigid surface

Provisional, chosen unattended.

The [flight system](0239-material-impacts.md) derives a landing point
from current scenery. A stroke on a turning blade needs a particular
owner and a contact frame. Keep that information in a single authored
event. A renderer arriving at a later picture can reconstruct the mark
from the event, the visible mesh and the pose on that picture.

## One owner

`w.stain(body, localPoint, localVelocity)` writes
`effect T stain ID LX LY LZ VX VY VZ`. The position is in local metres.
The velocity is relative motion in local m/s. Require an existing,
nonnegative safe integer ID, exactly two finite three-component vectors,
and a nonzero velocity with representable squared length. The receiver
must survive the launch tick. Removing the body later retires its marks
before an ID can be reused.

The [kernel](../../crates/kernel/src/effect.rs) shares the existing limit
of eight effects per tick and the latest 96 pigment or stain events with
whole ticks retained. A mark lives for up to 3,600 ticks. This event has
no physics or sound of its own. The [optional combat bridge](../../authoring/impact/combat/transfer.ts)
gives primary spray and cue events priority. It transforms the target
surface point and the opposing edge point into their respective frames
at the fractional contact time. New poses begin at their first committed
location. Held poses use the last body transform. The existing
`emitImpacts` call remains unchanged.

Existing event lines and hashes retain their encoding. The new script
method changes the prelude revision. Keep the previous executable and
its saves together. The strict [upgrade-save check](0159-save-transfer.md)
requires identical histories. An additional launch changes that history.
Use [reearn-save](0230-reearn-checkpoint.md) only for an explicitly
requested checkpoint comparison. Normal save identity checks still apply.

## Surface limits

Use the named opaque rigid model, or a box when there is no model.
Both physics bodies and pose-driven props are eligible. Exclude covered
pivots of skinned and deforming models, unlit, masked, additive and
opacity-driven surfaces. Deforming cloth needs different anchors.
An in-place mesh revision reprojects the local point onto the new mesh.
Airborne droplets keep the original static receiver policy.

* Look up only the active owner IDs. Use a separate local index, up to
  65,536 triangles per part and 262,144 total in stable ID order.
  Skip a part beyond either budget.
* Search within 90 mm of the proxy contact on this part. Reject a query
  exceeding 4,096 candidate faces. Use the closest point on a triangle,
  including its edges, preferring the incoming side on an exact tie.
* Use the tangential velocity to orient a shallow deposit. Clamp the
  speed for drawing at 18 m/s. Clip against up to 160 receiving faces
  to cross small raised bands and inlays. Draw direct patches first
  within the [existing 98,304-vertex budget](0253-impact-vertex-uploads.md).
* Cache the clipped polygons in the [receiver frame](../../crates/render/src/effects/impact/transfer.rs).
  Transform points, normals and tangents with the displayed body. Film
  spreads, dries and fades in place. A gravity run fixed to a spinning
  surface would change its apparent downhill direction.
* [Reduced presentation](0248-local-blood-display.md) keeps a small spot
  for up to two seconds. Off omits the mark. Both keep every event.

## Checks

Run these commands from the repository root with a release executable.
Give the final command a fresh output directory.

```sh
cargo test --release --locked -p kernel --lib -- effect::tests batch::tests
cargo test --release --locked -p cli --test impacts -- --nocapture
cargo test --release --locked -p render --lib -- assembly effects
cargo test --release --locked -p render --test impacts
python3 -B scenes/impact/rigid.py NEW_OUTPUT --check target/release/eng
```

The [study](../../scenes/impact/rigid.py) reuses the combat workshop's
sword and sallet. Two identical helmets start coincident. Only one
receives pigment. Both it and the sword move and turn. At 960 × 540 the
PBR cut changed 3,301, 2,039 and zero channels by more than ten levels
across the left, centre and right thirds at picture 13. At 123 the
counts were 3,405, zero and 1,722. The clean helmet at centre stayed
clean. A fresh cut to 123 matched its pixels. The three local options
matched all 127 state hashes. A separate process resumed at checkpoint
53 with all 74 states and four PNG files identical.

The link test compares 118 displayed samples after joining each of two
takes. Static props use the last reliable pose edit. Dynamic bodies use
the delayed guest sample. Compare the selected events at each shown
tick against the recorded host poses and check both final states exactly.
Snapshot restore and replay also match. Retiring a part during its own
launch tick fails atomically.
