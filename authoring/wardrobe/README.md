# Wardrobe

Opt-in equipment for the grounded humanoid of [authoring/combat](../combat/).
Two original outfits replace the drawings of an 18-pivot actor. Pivots,
lengths, weapon sockets, contact volumes, rules and state stay as they
were, so the engine hashes equal the undressed scene tick for tick. See
[0255](../../docs/decisions/0255-wardrobe.md) for the choices and the
measured results.

## Dress a combat directory

```sh
python3 -B scenes/combat/make.py OUT --fragment --impact     # or the standalone drill, without --fragment
python3 -B -m authoring.wardrobe dress OUT --jobs 6          # choose 1 to 8 workers
python3 -B -m authoring.wardrobe dress OUT --draft           # 512 px maps, about 10 s
python3 -B -m authoring.wardrobe dress OUT --outfit 200=none # leave one actor as it was
python3 -B -m authoring.wardrobe dress OUT --sway            # cloth trails the body, see below
python3 -B -m authoring.wardrobe dress OUT --copy 300=100    # after creating a third fighter
python3 -B -m authoring.wardrobe undress OUT                 # the exact bytes from before
python3 -B -m authoring.wardrobe list
```

Use one dress command per clean directory. The same operations work from Python.

```python
from authoring import wardrobe
reports = wardrobe.dress(out)        # outfits={100: "warden", 200: "none"}, draft=False, occlusion=True, jobs=6
wardrobe.undress(out)
```

Place each fighter with `roster.place` and add copies with `roster.instance`
**before** calling `dress`. Sway starts at the parent's actual position on
tick zero. To dress an instance of fighter 100 at base 300, call
`wardrobe.dress(out, copies={300: 100})`. It uses
the same files and gets lines and hanging pivots of its own. A copy cannot
wear a different design, because its hand equipment and contact volumes
are those of its source.

`dress` reads `combat.fragment` or `scene.world` and the sparring roster in
`OUT/rules`. The two-handed actor wears the warden and the shield bearer the
reeve unless `--outfit ID=NAME` says otherwise. It

* removes the `deform`, `model` and `mount` lines of IDs `base` to
  `base+79` for each dressed actor and writes its own before
  `world.complete`, or at the end of a fragment. No other line changes.
* writes `OUT/wardrobe/` from source: 32 meshes with their recipes and 45
  maps for the two outfits at full size, about 130 MB.
* writes `OUT/wardrobe.json` with the original text, the lines added, a
  report for each outfit and a SHA-256 of every generated file.

Weighted meshes keep the owners of the upstream suit: `base+1` for the
bodice and `base` for the legs. The head, weapon and guard models stay on
`base+3`, `base+16` and `base+17`. Every other piece is a mount on
`base+20+slot`. Keep `base+18` to `base+79` free in a host scene. `dress`
refuses a directory that uses them or that is already dressed.

The file names and the lines written do not depend on the art. A later
build of the same designs is a drop-in replacement for `OUT/wardrobe/`.
Either generate a fresh directory, or `undress` and `dress` again.
The fitting runs in a temporary directory until all actors succeed.
`undress` checks the fitted world or fragment, rule and art against
the recorded hashes before restoring anything. If you have local edits,
keep them and regenerate in a fresh directory.

## Sway

`--sway`, or `dress(out, sway=True)`, hangs the mantle, cape and skirt from
pivots of their own at `base+70` to `base+79`. It adds those bodies, ten
values each named `ws<ID>_*` and `rules/wardrobe_sway.ts`, a rule that needs
no call from the host. The state hashes then differ from the undressed
scene. Values, sounds and contacts of the fight do not, and the check holds
it to that. See [0268](../../docs/decisions/0268-wardrobe-sway.md). In a
design, `outfit.swing(part, parent, anchor, length, keep=...)` returns a
slot to weight cloth to, or `None` when sway is off.

## The two designs

| Name | Actor | Identity |
| --- | --- | --- |
| [warden](warden.py) | Two-handed, 100 series | An inherited white harness kept by a chapter of grave wardens. Refitted keeled plackart, a blackened replacement pauldron, lead name tags of earlier keepers, a pale pleated base. A woad half mantle under a dagged yoke carries the charnel door and its key couched in gold and copper, torn at the hem down to a pale lining and strapped at the hip. The sallet has two tail lames, an engraved latten circlet and comb with cresting, a twisted torse and two tie tails. |
| [reeve](reeve.py) | Shield and short sword, 200 series | An officer of a sluice company. Deep kettle hat of worn bare steel with sight slits, madder muffler and padded coif, oxblood brigandine shut with straps, tarred cape with its hood let down, wading boots with half greaves, gate keys and a throwing line. The hand pavise is three boards: the company's gate over water painted across all three, the crest of the middle ridge shod, iron cross straps, and the paint dragged off to the gesso and the wood. |

Both are drawn for this repository. Nothing is traced from an existing
character, game or collection piece.

## How it is made

| File | Part |
| --- | --- |
| [mesh.py](mesh.py) | Vectors, charted grids, atlases with one texel density, glTF and recipe writer |
| [kit.py](kit.py) | Materials and shapes: plate with thickness and rolled edges, sheets with lining, straps, tubes, domes, joint balls, caps, seams, studs, couched embroidery |
| [figure.py](figure.py) | The body under the clothes from the canonical bind: trunk and limb sections, seat, fists that close on the grip, lasted shoes |
| [plates.py](plates.py) | Armour on a limb: cannons, cops, wings, hinges, sleeves, the ball that fills a bent joint |
| [outfit.py](outfit.py) | One figure: parts, atlases, layer shading, export and world lines |
| [bake.mjs](bake.mjs) | Paints colour, normal and occlusion-roughness-metal maps from the charts with Node. Metal, leather, cloth, quilt, mail, wood and paint, each with its own wear, plus marks: rivet, line, shade, dent, cut, hole, blot, poly, stitch, scrape |
| [warden.py](warden.py), [reeve.py](reeve.py) | The designs |
| [fit.py](fit.py), [fit.mjs](fit.mjs) | Measurements: daylight at the joints on recorded poses, hand equipment against contact volumes and closed fists, tone of the maps |
| [png.py](png.py) | Reads and writes PNG for split and paired comparisons |

Every surface is a grid with its own chart. Relief that the silhouette
needs is geometry: rolled edges, plate thickness, rivet domes, buckles,
lames, cresting, straps, torn hems. Finer relief is in the normal map
at the same place, written by the same call, so a rivet cannot be painted
where no rivet stands. Layer shading is traced once in a spread pose with
a bias, so plates do not blacken the cloth they lie on.

Two meshes per outfit bend with the body. Everything hard is rigid on one
pivot. Linear blending thins a tube at a bent hinge, so elbows, knees,
shoulders and hips carry a ball that does not change with the pose, and
the trunk and seat are closed solids. A raised arm or a deep lean then
shows mail or padding in the opening and never the far side of the suit.

## Add a design

Write a module with `NAME`, `TITLE` and `build(outfit)`, and name it in
`designs()` in [__init__.py](__init__.py). Work in bind space at the
reference height of 1.84 m. `outfit.bodice()` and `outfit.legs()` are the
weighted meshes. `outfit.on(slot)` is rigid on one of the 18 pivots.
`outfit.weapon` gives the working metres of the hand equipment: `edge`,
`tip`, `radius`, `grip` and the `guard` volumes. Draw to those and the
checks below hold the result to them.

The engine accepts one indexed primitive of at most 20,000 triangles per
mesh, a body in at most one weighted mesh, and winding that agrees with
the vertex normals. A grid that closes to a point needs a pole row, not a
zero-length edge.

## Checks

```sh
python3 -B -m unittest authoring.wardrobe.test_wardrobe -v          # no engine, about 45 s
python3 -B scenes/wardrobe/check.py OUT --full --pictures --package  # pinned engine, about 8 min
```

| Check | Pass |
| --- | --- |
| Second build | Every generated file and the dressed text are byte-identical |
| Text | Only `deform`, `model` and `mount` lines differ from the undressed take |
| Simulation | All 621 state hashes, values, sounds and contacts equal the undressed drill, also from the relocated native package |
| Triangles | At most 120,000 per outfit and 20,000 per mesh |
| Joints | 400 directions at each of 15 joints on every fifth tick, every contact tick and tick 567. No ray may reach a 18 to 70 mm ball at the joint without meeting the front of a surface |
| Weapon | Drawn tip within 4 mm of the working tip. Blade no wider than the contact radius plus 3 mm. Guard below the working edge |
| Grip | Five sections through each closed hand: 12 mm at least, the finger channel of 22.5 mm at most |
| Shield | At least 95% of the contact volumes covered. Nothing more than 12 mm outside them, which admits only the 10.5 mm iron rim |
| Maps | At most 8% near-black texels and a tone spread of at least 9 of 255 in every colour map |
| Opt-out | `undress` restores the bytes of the standalone drill and of a fragment. One actor can stay undressed |

A machine without a graphics adapter can run everything except
`--pictures`, which then stops with `SKIPPED`.

## Limits

* The outfits fit the proportions of the canonical humanoid. Another
  height scales the whole figure. Hand equipment keeps its metres.
* Without `--sway` the mantle, cape and skirts follow the bones with
  authored lag. With it they swing as one pendulum each. Neither reacts
  to wind or to a blow.
* Maps are 2048 px. Below about 0.5 m from the lens the weave softens.
* The engine draws a mesh one-sided. Cloth edges that can be seen from
  both sides carry a lining of their own.
