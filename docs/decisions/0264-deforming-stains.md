# 0264. Keep a contact on the same thread through a bend

Provisional, chosen unattended on 18 December 2026. Rechecked on 19 December.

At a strike the sleeve can be stretched across two joints. On the first
picture after a cut both joints may have moved. Finding the nearest face
to either joint at that later time can put the mark on a different fold.
Resolve the actual posed contact once in the rule. Store its point in
the fabric's original coordinates. At each draw follow the three corners
of the same triangle.

## Authoring

Add a single field to the owner of a `.skin` or `.deform` binding.
This example uses the two-joint [ribbon](../../scenes/pennant/ribbon.world).

```text
10.deform ribbon.gltf 11
10.stains bind
```

The [reader](../../crates/store/src/skin/surface.rs) rejects other modes,
unbound owners, non-root joints, ambiguous bindings and body IDs outside
the exact integer range of the rule language. Keep at most 128 marked
bindings with 262,144 triangles in total. Count every instance. The
field round-trips and supports director locks. Changing it has no effect
on the simulation. Unmarked covered parts keep their earlier behaviour.
The [rigid path](0249-receiver-local-stains.md) still handles gear and
other rigid bodies. The [ballistic path](0239-material-impacts.md) still
lands drops only on eligible rigid surfaces.

For a posed world contact, follow the
[authoring instructions](../../authoring/impact/README.md#stains-on-weighted-cloth-or-skin).
The offline [exporter](../../crates/store/examples/stain_bindings.rs)
writes a fresh TypeScript file, capped at 32 MiB. It uses the same fitted
points, joint indices, weights and inverse bind translations as the
display. Rebuild the table after geometry or rig edits. Ship it with
the matching rules and assets. A stale table cannot describe a new
mesh. Existing save signature checks and the
[migration procedure](0159-save-transfer.md) still apply. New launches
change the recorded history. Keep older builds with their saves.

The [projection](../../authoring/impact/combat/bind.ts) gets a pose for
each pivot. The optional [combat bridge](../../authoring/impact/combat/transfer.ts)
samples at the fractional time of the hit. It respects fresh and held
poses and gives the primary launches and sound cues priority.

* Split by longest axis into blocks of up to 512 triangles, then into
  groups of up to 32. At each level a sphere for each contributing joint
  encloses its corners. The union's bounding box encloses the blended
  points. Reuse an affine matrix per pivot, reject disjoint blocks and
  skip disjoint groups before parsing any of their corners.
* Test the posed triangles along the supplied outward normal, up to 9 cm
  on each side. The first face stops the query even when it faces away.
  Missing poses, misses and queries needing more than 4,096 triangles
  give no contact. There is no search on another body.
* Convert barycentric coordinates back to the original triangle. Map
  tangential velocity through the two edges, preserving slip speed and
  incidence as the fabric shears. Emit one existing `w.stain` event
  addressed to a joint of the chosen binding.

For a known material point, `w.stain(id, p, v)` also works directly.
Use metres in the bind pose, subtract the named joint's bind centre
from the point and express incoming velocity in the same axes in m/s.
No triangle IDs, palettes or additional pose history enter the kernel.
The ordinary whole-tick retention limit, expiry and
[local display options](0248-local-blood-display.md) apply.

## Rendering

The [receiver](../../crates/render/src/effects/impact/bound.rs) builds a
bind-pose spatial index and edge adjacency on the first enabled picture.
Changes to the mesh revision, fit or joint assignment invalidate it.
Weld split corners only where positions and skin weights agree. Stop
at open, inconsistently wound or non-manifold edges. A material point
must land within 0.15 mm of the front surface. Disconnected coincident
sheets or more than 1,024 nearby candidates cause the mark to be skipped.

The [brush](../../crates/render/src/effects/impact/bound/paint.rs) visits
connected receiving faces only, retaining at most 160 clipped pieces
per mark. Folded backs and nearby loose panels get no second copy. For
every picture, blend the same four displayed joint matrices as the skin
shader and transform the corner normals by the inverse transpose. Each
patch transforms every contributing corner once, even where six faces
meet. Interpolate each clipped vertex from its deformed source triangle.
Blending the joint weights again at those new vertices would bow a flat
triangle and lift the film off it. Skip collapsed triangles and incomplete
palettes. On a tight bend, taper the impression toward the outer edge
of the brush as the fabric curves away from the contact plane. Orient
normal-map tangents with the stroke. Apply the usual spread, drying
and fade. This shares the
[98,304-vertex deposit budget](0253-impact-vertex-uploads.md).

## Checks

Build the release executable and exporter. If using a shared target,
substitute that target's release directory. Give the silk study a fresh
output directory. For an output outside the checkout, set `ENG_TSC` to
the installed TypeScript compiler.

```sh
cargo build --release --locked -p store --example stain_bindings
cargo build --release --locked -p cli --bin eng
cargo test --release --locked -p store --lib --test stain_bindings --test deform --test skins --example stain_bindings
cargo test --release --locked -p render --lib -- effects skin --nocapture
cargo test --release --locked -p render --test bound_stains --test impacts --test palette -- --nocapture
cargo test --release --locked -p cli --test impacts
python3 -B scenes/impact/cloth.py NEW_OUTPUT --pressure --duel \
  --bindings target/release/examples/stain_bindings --check target/release/eng
```

The [binding checks](../../crates/store/tests/stain_bindings.rs) cover
the bundled standing rig, a fitted glTF rig and an arbitrary joint
palette. Live selection, removal, invalid edits and director lock
refusals all preserve the running state hash.

In the [bend check](../../crates/render/src/effects/impact/bound/tests.rs)
one pivot stays fixed. The other moves 80 cm upward, shifts in X and Z
and turns. The largest observed vertex error across twelve poses at
three film ages was 0.1632 micrometres against a 15 micrometre limit.
A second sheet 1 mm away received no geometry.
The [native check](../../crates/render/tests/bound_stains.rs)
observed an 89.46-pixel shift in PBR and 89.38 in Balanced at 640 × 360.
Looking at the back of the strip matched the unmarked image.

An additional strike on the plane `z = x + y` at velocity `(3, 3, -3)`
left the picture unchanged despite a recorded launch. Changing X to
3.01 made it visible. The nearly zero tangential velocity contained
rounding error parallel to the normal. Normalising that vector reduced
the brush width to zero. At a slip speed below eight float32 epsilons
times the incoming speed, use a perpendicular unit vector. The corrected
native test counted 136 affected pixels in both modes and 115 / 113
for the 3.01 control. It requires more than 50 in each case.

The [silk study](../../scenes/impact/cloth.py) uses 48 moving pivots and
13,720 triangles. The two marks straddle the central embroidery and a
wingtip. All 216 hashes matched with full, reduced and off. A separate
process resumed at picture 94 and reproduced all 122 remaining states and
four PNGs. Drawing 211 first without particle warmup also matched. On
the earlier turning helmet and unmarked wardrobe controls, all twelve
PNGs and 748 recorded states matched the preceding engine. Reusing the
posed corners within a patch preserved six more PNGs and all 181
states under 64 active contacts.

## What survives the player's view

The optional `--duel` check dresses the [combat study](../../scenes/wardrobe/make.py)
with [sway](0268-wardrobe-sway.md) and sound. It marks four weighted
meshes and exports a 5,099,876-byte contact table. The control removes
only the four `.stains` fields. Spray, sword marks, footsteps, shadows
and poses stay in both pictures. Each pair uses the same camera. The
eight runs matched all 621 states and 71 sound entries, with final hash
`e6843a99af70d7c5`. A separate build of the same study reproduced all
48 PNGs byte for byte.

The reeve's shield arm took a 27.25 m/s strike at picture 507, 91.08%
through the step. The slower 13.84 m/s strike landed on the upper body
at 553, 93.64% through the step. The logs show the two transfers to
joints 204 and 202 and the opposing marks on blade 116. The helper
clamps the first speed to 18 m/s.

At 1280 × 720 PBR, count pixels changing by more than ten levels in any
RGB channel. The pre-strike pairs must match exactly. Require more than
100 changed pixels in each of the first three rear views after contact
and more than 500 in both front views after the second strike.

| View | 505 | 512 | 530 | 552 | 560 | 585 |
|---|---:|---:|---:|---:|---:|---:|
| Over the warden's shoulder | 0 | 0 | 0 | 0 | 0 | 37 |
| Reeve, front quarter at 38° | 0 | 34 | 79 | 0 | 3,509 | 1,769 |
| Reeve, rear quarter at −108° | 0 | 390 | 497 | 471 | 338 | 652 |
| Wide duel | 0 | 0 | 0 | 0 | 198 | 49 |

The first mark stays in shadow under the cape. The second is clear
on the lit shoulder as the reeve folds forward. From behind the warden,
the shield and the nearer fighter hide almost all of both contacts.
The mark alone gives a weak signal from that camera. Keep the impact
sound, motion and spray when checking hit readability. The test only
opts this fixture into weighted marks. Existing outfits keep their
original drawing unless a project selects the receiver and emits events.

## Timing the moving receiver

The `--pressure` option builds four cases with identical geometry,
weather, opening preparation and the same 1.67 MB contact table.
The [timing rule](../../scenes/impact/pressure.ts) begins at tick 24,
projects up to two contacts per tick and keeps the marks through 180.
For each of `load0`, `load1`, `load16` and `load64` use the following
commands in the output directory. Run the profiles, then the player,
then repeat each in reverse order.

```sh
eng profile stress.world --rules load64 --ticks 180 --frames 180 \
  --size 1280x720 --render pbr
eng play stress.world --rules load64 --keys play.keys --inputs quiet.log \
  --for 180 --pacing summary --size 1280x720 --render pbr --audio off --pad off
```

18 December, Linux Vulkan, RTX 3060, four logical CPUs. Profiles measure synchronous
readback after warmup. Player measurements use a private virtual KWin
display. Its own swap cadence varied, including with zero marks. Measure
play intervals separately from startup. Entries give both runs in
milliseconds, forward then reverse. Skips count missed poses.

The first implementation tested every small group and transformed the
same corner for every incident face.

| Marks | Readback p95 | Readback peak | Play p95 | Play peak | Skips |
|---|---|---|---|---|---|
| 0 | 13.591 / 5.950 | 18.146 / 6.869 | 19.291 / 19.175 | 20.512 / 24.325 | 1 / 1 |
| 1 | 5.007 / 5.730 | 5.365 / 6.153 | 18.442 / 18.542 | 27.149 / 26.745 | 0 / 0 |
| 16 | 6.030 / 6.703 | 7.305 / 8.649 | 19.353 / 18.196 | 25.946 / 26.876 | 1 / 1 |
| 64 | 9.007 / 10.292 | 10.131 / 10.911 | 18.595 / 18.192 | 32.187 / 30.992 | 3 / 1 |

During the ten seconds immediately before this run, mean CPU busy
time was 17.3% and mean GPU usage was 17.9% at a median 210 MHz.
Aggregate CPU load peaked at 96% during measurement. The first
zero-contact player startup took 8.633 seconds. Later runs took
2.376–2.981 seconds. The six nonzero cases had their slowest play
interval at tick 24 or 25. A second trial doing four extra queries
at tick zero moved the delay there, up to 51.808 ms. That trial is
excluded from the shipped rules.

The revised implementation rejects whole blocks, reuses affine joint
transforms and transforms shared corners once per patch.

| Marks | Readback p95 | Readback peak | Play p95 | Play peak | Skips |
|---|---|---|---|---|---|
| 0 | 6.041 / 5.284 | 7.265 / 5.528 | 18.604 / 19.580 | 20.728 / 22.348 | 1 / 0 |
| 1 | 5.669 / 5.271 | 6.065 / 5.867 | 18.786 / 18.600 | 23.575 / 25.742 | 1 / 1 |
| 16 | 5.892 / 6.086 | 7.382 / 7.874 | 18.400 / 18.671 | 23.395 / 24.081 | 1 / 1 |
| 64 | 8.362 / 8.005 | 9.158 / 9.201 | 17.795 / 18.179 | 24.953 / 27.712 | 1 / 1 |

Every profile matched its undrawn replay and each corresponding player
run at tick 180. The first window took 8.406 s to become ready and
the others 2.380–2.624 s. With 64 marks, the slowest play intervals
started at ticks 0 and 24. The whole machine was quieter for this
series, peaking at 37% CPU busy. The measurements cannot isolate the
speedup from the change in load. All eight readback p95s met 16.7 ms.
All eight gameplay p95s missed that target, including both clean runs.

### Shared machine at 1920 × 1080

On 19 December the release executable with SHA-256 prefix
`fb1f43df6150` supplied the silk, duel and following profile checks.
It preceded the perpendicular-strike fix, which the native test above
checks independently. Use the same profile command with
`--size 1920x1080`, first PBR in increasing count order, then Balanced
in decreasing order. Reverse the entire sequence for the second pass.
Linux, Ryzen 7 PRO 2700, CPUs 10–13, RTX 3060, Vulkan 610.57.04.
Each entry gives both passes in milliseconds after warmup. These are
180 synchronous draw and readback samples per run.

| Mode | Marks | p50 | p95 | p99 | Peak | Peak tick |
|---|---:|---|---|---|---|---|
| PBR | 0 | 8.460 / 6.729 | 11.463 / 7.771 | 15.086 / 8.480 | 21.067 / 9.350 | 178 / 95 |
| PBR | 1 | 9.305 / 6.854 | 17.171 / 8.656 | 20.612 / 9.499 | 27.355 / 9.590 | 46 / 61 |
| PBR | 16 | 9.808 / 7.744 | 13.021 / 9.833 | 15.265 / 10.660 | 15.528 / 10.896 | 31 / 114 |
| PBR | 64 | 10.161 / 12.418 | 14.238 / 17.044 | 17.280 / 23.327 | 25.030 / 25.242 | 66 / 134 |
| Balanced | 0 | 5.937 / 6.320 | 6.685 / 7.033 | 7.207 / 7.478 | 7.433 / 7.576 | 129 / 113 |
| Balanced | 1 | 6.111 / 6.274 | 6.701 / 8.655 | 6.862 / 9.439 | 7.031 / 11.415 | 81 / 69 |
| Balanced | 16 | 6.925 / 7.015 | 7.551 / 8.100 | 9.186 / 9.343 | 10.435 / 9.592 | 108 / 142 |
| Balanced | 64 | 9.196 / 9.573 | 12.219 / 13.177 | 13.842 / 13.796 | 18.924 / 14.096 | 170 / 55 |

All 16 replays agreed with the 720p hashes. Two PBR runs exceeded
16.7 ms at p95. All p99s stayed below 33.3 ms. Concurrent builds and
captures shared the device. Whole-machine CPU busy time averaged 69.6%
and 47.3% over the two passes, with peaks of 100% and 86%. Import took
0.464–1.146 s, renderer setup 0.328–0.693 s and warmup 1.677–6.902 s.
Peak process RSS ranged from 506,592 to 606,212 KiB. Device-wide memory
reached 5,315 MiB at half-second sampling. The short study leaves
1080p window pacing in a full fight unmeasured.
