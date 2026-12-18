# 0242 · Sample authored controls on the simulation clock

Provisional, chosen unattended on 18 December 2026.

Use a project-local [motionclips extension](../../authoring/motionclips/README.md)
to transfer authored rigid transforms to posed bodies, weapons and props.
Share `motion.ts` with [0238](0238-motion-and-combat.md). Reuse glTF 2.0
channel semantics, the inclusive sample convention of [timeline clips](0103-clips.md)
and the [half-turn rule](0054-half-turn.md). A project can use the two
motion helpers independently of combat. Projects using physical motors
retain their existing timeline and joint limits. No native dependency,
rule API change or mutable script clock is needed.

## Resolution

The offline reader extracts one named action and its parent-first node
hierarchy. Fold static uniform scale into translations and their derivatives.
Validate dense float32 accessors, ranges, sample times, unit rotations,
unique targets and hierarchy before writing a project. Limit the document,
referenced buffers, nodes and keys. Read only embedded or local data.
Keep artwork and its bindings outside the motion data.

Hold STEP keys, take the shortest rotation for LINEAR, and evaluate
CUBICSPLINE with signed components and derivatives per second. Normalize a
cubic quaternion after interpolation. A pair of valid endpoint rotations
can cross zero before normalisation. Reject a curve unless recursive
subdivision can exclude zero from each Bezier control hull box.

Map a joint by its change in world orientation from its source bind.
Rotate that change into the destination axes and reconstruct local frames
on the new hierarchy. This preserves different rest orientations and
limb lengths. Blend locally, then solve reach and attached sockets.
Actors driven by the humanoid helper can supply only selected controls.
Grounding, both grips and hit reaction still apply.

Sample a moving root at the beginning and after each interval of the
move. Project onto its forward axis. Store the signed cumulative distances
next to the action. Consume each increment at most once, on an unfrozen
simulation tick. Root constraints can alter the result. Mount the pose
with zero root translation scale to avoid applying travel again. Predict
foot goals from the same track and the requested landing picture. An
empty list of foot plants holds the initial supports.

## Evidence

Run the [import and support tests](../../authoring/motionclips/README.md#input-boundaries)
and the [native paired study](../../scenes/combat/README.md#an-authored-step).
The latter can also include the gate and material responses.

- A copy of the Signal wave replayed identically twice. The named hand
  followed the source angles within 0.002 mm at the authored keys. Check
  GLB, inline and relative buffers, mixed curves, malformed data, layer
  masks, arbitrary bind frames and 288 two-link reaches.
- Two actions ran on four rigs in consecutive 130-tick trials per action.
  Heights ranged from 1.57 to 2.15 m. Two floor slopes included oblique
  approaches. The worst measured heel, link, sole and grip errors were
  each below 0.0003 mm against 0.01 mm limits. Check joint rotations
  below 30° per tick. The largest was 19.7°.
- The [original performance](../../scenes/combat/action.py) used separate
  body and hilt keys. An early version placed most travel after heel
  contact, crowding both boots under the hips. Move 558 mm forward by
  release and land the lead foot 548 mm ahead of the root at reference
  height. The final right heel reached the world mark within 0.00007 mm.
  Measure the rolling heel edge, since the centre rises and falls.
- On picture 112 at fraction 0.65380859375 the edge hit leather at
  5.41 m/s for 34 damage. The reported point lay 0.020 mm from the
  reconstructed swept edge. The stationary take missed while matching
  all 90 blade orientations within 0.000003°. The smallest 16 by 9 boot
  or tip margin was 4.51%. All 211 states repeated. Restoring at the hit
  recovered 99 states including the frozen pose. All 621 prior sparring
  hashes and event rows also matched after the extension changes.
- In an optional Blender 5.2.1 test, importing the cubic control rig shifted
  an intermediate point by 55.5 mm. Feeding the editor a linear 60 Hz
  sample copy preserved the intended pictures. Export a merged GLB and
  [check the returned action](../../scenes/combat/README.md#edit-the-controls).
  The native tip differed by at most 0.000834 mm across the 211 pictures
  against a 0.01 mm limit. Contact tick, fraction, zone and damage matched.

## Limits and reversal

The portable path accepts rigid TRS performances. It does not interpret
skin inverse binds, compressed or sparse accessors, dynamic scale, morph
targets, arbitrary root turns or a moving support platform. Supply the
intended rest axes and mapping. Retiming can skip fast events. The optional
editing copy linearly joins the requested pictures and changes motion
between them. Keep the original file and check the effective clock after
returning from an editor. The paired study establishes geometric and
timing bounds. Movement quality and player handling still need review.

To remove the feature, omit the extension, generated declarations and
sampled controls. Existing authored distances and procedural poses work
without a clip. Each installed project retains its own source.
