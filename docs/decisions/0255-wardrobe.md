# 0255 · Dress the grounded humanoid without touching the fight

Provisional, chosen unattended on 18 December 2026.

The [combat study](../../scenes/combat/README.md) draws its two fighters
with four or five meshes from one tiled material sheet. At the shoulder
camera the armour reads as round shells and tube straps, and the back of
the player is a flat slab for most of play. Replace the drawings only.
Leave the 18 pivots, canonical lengths, weapon sockets, contact volumes,
strike timing, rules and state as [0238](0238-motion-and-combat.md),
[0242](0242-motion-clips.md) and [0259](0259-combat-instances.md) left
them.

## Resolution

[authoring/wardrobe](../../authoring/wardrobe/README.md) is an opt-in
Python and Node library. `dress(directory)` takes a directory written by
`scenes/combat/make.py`, standalone or `--fragment`, and rewrites the
`deform`, `model` and `mount` lines of each actor's 80 reserved IDs. It
generates meshes, recipes and maps from source into `wardrobe/` and
records the original text and a digest of every file in `wardrobe.json`.
`undress` restores the bytes. No native code, rule API or upstream source
changed.

Two original designs fit the roster. The **warden** wears an inherited
white harness on the two-handed actor. The **reeve** wears a brigandine,
kettle hat and tarred cape and carries a three-board hand pavise. Their
identities are in the [module guide](../../authoring/wardrobe/README.md#the-two-designs).

* Each outfit has two weighted meshes on the upstream owners and rigid
  mounts for everything hard. A body appears in one weighted mesh.
* Every surface is a charted grid at one texel density per atlas.
  Silhouette relief is geometry and the finer relief is painted into the
  normal map by the same call, at the same place.
* Hand equipment is drawn to the working metres the rules report: edge,
  tip, radius, second grip and the guard capsules.
* Elbows, knees, shoulders and hips carry a ball that does not change
  with the pose. Trunk and seat are closed solids.

## Evidence

Run on the pinned engine from a clean output directory.

```sh
python3 -B -m unittest authoring.wardrobe.test_wardrobe -v
python3 -B scenes/wardrobe/check.py OUT --full --pictures --package
```

| Measurement | Result | Limit |
| --- | --- | --- |
| Second build | 109 files and the dressed text byte-identical | identical |
| States, values, sounds, contacts | all 621 ticks and 6 contacts equal the undressed drill, also from the relocated package | identical |
| Triangles | warden 119,290 in 19 meshes, reeve 59,625 in 13. Upstream 42,385 and 45,815 | 120,000 per outfit, 20,000 per mesh |
| Joints | 15 joints, 400 directions, 130 poses per outfit including tick 567: 780,000 rays each, none open | none open |
| Two-handed sword | tip error 0.0 mm, edge radius 24.8 mm, grips 15.5 to 18.4 mm | 4 mm, 39 mm, 12 to 22.5 mm |
| Short sword | tip error 0.0 mm, edge radius 26.0 mm, grip 16.0 mm | as above |
| Pavise | 100% of the guard volumes covered, 10.5 mm outside, handle 17.8 mm | 95%, 12 mm, 12 to 22.5 mm |
| Colour maps | at most 0.1% near black, tone spread from 16 of 255 | 8%, 9 |
| Offline pictures | ten 1280 × 720 PBR runs took 33 s undressed and 64 s dressed, loading included | none set |
| Opt-out | drill and `--fragment --impact` take undress to their original bytes. One actor can stay undressed | identical |
| Build time | 30 to 38 s for both outfits at 2048 px on six workers | none set |

The build integrated on 18 December at 16:31 UTC, version A, was
reproduced file for file: all 109 files of that directory match a local
rebuild from the same source. Version B is the later rear-quarter pass.
It writes the same 55 world lines and the same 109 file names, so it
replaces the `wardrobe/` folder and nothing else. Dropped into the
integrated crossing, the recorded win reproduced its state hashes at
ticks 428, 1,179, 1,612 and 2,180. Under the crypt lamps the first steel
read chalk white, so the tint went from 170 to about 147 with a darker
oil film, and the thread was brightened.

An outside reviewer then judged gameplay frames of version B against the
earlier ones: better, not yet at the bar. Acted on: steel tint to about
130 with a darker film, thread toned back from a glow, mantle flutes
deepened from 32 to 50 mm and stood further off the plate, the lining
darkened and its rips widened so they stop reading as spikes, the kettle
hat changed from russet to worn bare steel, and the gate painted through
the shield's middle board with only the crest of the ridge shod. The
measurements in the table were taken again after these changes.

A second reviewer with no history saw the final frames and the plain and
dressed pairs and said no: the reeve's limbs read as bare tubes, the
warden's skirt as a bright rigid shade, and the upstream suits carry more
mass and surface density than either outfit. A fourth pass darkened and
broke up the skirt, roughened the steel, dulled the gilt, quilted and
filled the reeve's sleeves, bagged the breeches, deepened the cape and
greyed the muffler and shield ground. The table holds for that pass. The
warden's thin legs and long feet, the crude device and the narrow sword,
which is bound to the contact radius, stand as that reviewer left them.

A reviewer saw daylight between the reeve's neck and hat at the lean on
tick 567. A collar fixed to the chest now stands inside the coif and
muffler. Tick 567 is a named pose of the joint test.

An author building a new action slice could not dress a third fighter.
`dress(directory, copies={300: 100})` now gives a `roster.instance` copy
the lines of its source under its own IDs and the same files. A unit test
compares the two sets of lines, and a held scene with three dressed
fighters and five hanging pivots repeated its hashes over 120 ticks on
the pinned engine. The courtyard keeps the older harness on its lower
guard, as its generator states.

## Tried and set aside

| Approach | Why it went |
| --- | --- |
| The upstream tiled 4 by 4 material sheet | One tile per substance cannot place a rivet, a seam or wear where the form has them. Charts with their own marks replaced it. |
| Rivets and edges in the normal map only | They vanish in silhouette at head-and-shoulders distance. Domes, rolled edges and plate thickness are geometry. |
| Layer shading traced in the bind pose without a bias | An arm beside the ribs blackened both, and plates blackened the cloth under them. Limbs are spread and ray origins lifted before tracing. |
| Ragged chart rows for a torn hem | The couched device smeared along every row. Rows follow the smooth cut and only the lowest gather into the rips. |
| A joint ball fixed to the chest at the shoulder | The joint moves against the chest when the arm goes overhead. The ball rides the arm. |
| Wrist probes at the hand pivot | That pivot is the middle of the grip. The probes sit on the forearm, 50 mm short of it. |
| Grip thickness from mesh vertices | A long block grip has no vertex where the hand closes. Five plane sections through each hand are measured. |
| A one-board pavise painted across its ridge | It stood 27 mm outside the three guard capsules at the wing tops, against a first guess of 30 mm for the limit. The limit became 12 mm, which admits only the 10.5 mm rim, and the shield became three boards that lie as the capsules do. |
| Shield fit from corners only | A long triangle can reach out between two corners that pass. Edge and face centres are sampled too. |

## Known limits

* The warden is 710 triangles under its budget. Further geometry needs a
  second pass over what the shoulder camera cannot see.
* Without [sway](0268-wardrobe-sway.md) the mantle, cape and skirts follow the bones with authored
  lag. A blow or wind does not move them either way. [0264](0264-deforming-stains.md) marks are not
  bound to these meshes yet.
* Version A has not been run through the final joint test. It predates
  the joint balls and closed trunk.
* Picture quality is the director's call. The measurements above cannot
  make it.
