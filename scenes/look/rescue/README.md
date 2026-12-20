# Watch 07

[Watch the 12-second costume and motion test](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/docs/showcase/watch-07.mp4) · [See the parent game](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md)

A storm rescue worker for an Auteur walker. The orange drysuit, balaclava, articulated sleeves, gloves and boots form one closed skin. A yellow helmet with a smoked visor follows the head. The chest carries a red flotation vest, grab handle, signal beacon and coiled radio lead. The belt and leg ties move with the hips.

The wardrobe generator uses Python and Node standard libraries, the named rig and mesh checks from [Porter](../../body/porter/loom.py) and the motor tracks from [Signal](../../body/signal/build.py). All garment and equipment shapes, colour maps, fabric grain, wear, inscriptions and fasteners are constructed offline from this directory. The optional coastal photography uses the existing generated Saltline world.

## Build the outfit

From the repository root, choose a directory reserved for the outfit. Regeneration replaces its sixteen files.

```sh
python3 -B scenes/look/rescue/build.py target/watch/models/crew
```

Copy the five `.gltf` files, five matching `.recipe` files and six PNGs together. The example build occupies 35,964,808 bytes. It has 47,582 triangles in five indexed primitives, including 18,240 in the closed skin and 29,342 in the equipment. The two sets of 2048 × 2048 colour, normal and finish textures each have a nine-pixel gutter. Static models share the second set of images. This is a close-up asset. There is no automatic low-detail version for crowds.

## Dress a game character

The world must already have a compatible file-bound [13-body walker](../../../docs/game-author.md). This small example creates a complete world using the built outfit.

```python
from pathlib import Path
from shutil import copyfile
from scenes.look.rescue.build import dress

src = Path("scenes/body/porter")
dst = Path("target/watch")
(dst / "game.world").write_text(dress((src / "game.world").read_text()))
copyfile(src / "game.director", dst / "game.director")
```

The main binding reads `10.skin models/crew/watch.gltf 11 12 20 21 22 23 24 30 31 32 33 34`. `dress` preserves the source order and takes the head, chest and pelvis IDs from that binding. `folder` is relative to the world. The defaults are `folder="models/crew"`, `chest=10` and `first=7301`. Pick four free, consecutive presentation IDs per worker. Existing gameplay IDs remain unchanged.

| Default ID | Parent | Asset | Lighting |
| --- | --- | --- | --- |
| 7301 | Head 11 | `helmet.gltf` | Emission mask on lamp |
| 7302 | Chest 10 | `pfd.gltf` | Material |
| 7303 | Pelvis 12 | `belt.gltf` | Material |
| 7304 | Chest 10 | `comms.gltf` | Emission mask on beacon |

Leave `10.colour` unset for the orange suit. See `proof.py` for an example of a second worker bound to chest 110 and equipment IDs 7401 through 7404. The skin uses `asset.extras.auteurTint` and the red channel of `cloth-finish.png` for a chest-colour override. Equipment uses that channel of `oilskin-finish.png` for luminous details. These lights are painted emission only. Real illumination needs a separate world light.

For an existing built-in `skin hiker` world, first adapt the bone shapes and anchor declarations with [Porter's fit function](../../body/porter/build.py) for its original IDs. Check any locked fields, remove inherited coat tint if appropriate, preserve the masses, joint axes, limits and motors, and rerun that game's movement trials. Conversion to a file rig can change stance and gameplay. A skin filename alone is insufficient. The bind pose faces +Z, uses +Y up, places the pelvis at 0.985 m and reaches 1.810 m at the helmet crown.

## Prove the fit

Use the repository's existing TypeScript compiler and a native engine selected with `AUTEUR_ENGINE`. The proof writes into a fresh directory, renders headlessly and opens no player. No package install is needed.

```sh
python3 -B scenes/look/rescue/proof.py target/watch-proof
```

For the optional coast take, prepare Saltline once. The outfit generator itself is independent of this scene.

```sh
python3 -B games/saltline/make.py target/watch-shore
python3 -B scenes/look/rescue/proof.py target/watch-shots --coast target/watch-shore --movie
```

The coast proof centres the first deck segment under the actor, parks the truck and keeps its wheels mounted. Two off-camera fill lights soften the original sunrise backlight. The worker waves and indicates the route through the ordinary Signal motor clips. A forward input then makes them walk along the deck. The van, towing rules, HUD and soundtrack are omitted. This is a staging test for a future on-foot scene. The playable Saltline game remains unchanged.

| Path in the proof directory | Check |
| --- | --- |
| `models/crew/` | Complete generated asset set |
| `checks.json` | SHA-256 digests of the repeat build, trace comparisons and measured extrema with ticks |
| `porter.tsv` and `walk.tsv` | Forward, turn, slow gait and reverse under the same inputs |
| `signal.tsv` and `act.tsv` | Wave, point, sit and sustained bench contact |
| `turn/tick_000000.png` through `000005` | Studio silhouette, rear lettering, profile, two head details and gloves |
| `pair/tick_000000.png` | A second worker bound to chest 110 with a blue coat and its own four mounts |
| `stage/tick_000150.png`, `000192`, `000311`, `000665` | Gesture, sleeve, reach and seat |
| `coast/tick_000002.png` and `000004` | Close portrait and game distance with truck |
| `patrol/tick_000151.png`, `000312`, `000566`, `000669` | Signalling, pointing, movement and rear view |
| `patrol-film/film.mp4` | 720 frames at 60 Hz with `--movie` and FFmpeg available |

To repeat just the 12-second coast take after creating the stage, run the following command into another unused directory.

```sh
p=target/watch-shots
"$AUTEUR_ENGINE" film "$p/patrol.world" --levels "$p/patrol.levels" \
  --rules scenes/body/signal/rules --inputs "$p/patrol.log" --ticks 719 \
  --size 1280x720 --render pbr --out "$p/replay" --hashes "$p/replay.hash"
cmp "$p/patrol.hash" "$p/replay.hash"
```

## Measured fit

On the reviewed native build, every hash and trace field matched the corresponding unmodified Porter or Signal control over 1,717 pictures, apart from the four added presentation transforms. Each mount's transform matched its dynamic parent at every observation. Repeated complete asset builds produced the same bytes under Python 3.14.7 and Node 26.8.2. The film and the sparse coast run had identical hashes for all 720 pictures.

| Maximum in millimetres | Walk | Signal | Patrol |
| --- | ---: | ---: | ---: |
| Shared pivot separation | 0.117 | 0.073 | 0.104 |
| Sole error on geometric support | 1.564 | 1.664 | 1.283 |
| Sole penetration below deck | 2.907 | 1.893 | 2.589 |
| Length gained by one weighted edge | 8.806 | 16.404 | 16.403 |

`fit.py` decodes the generated skin, welds UV cuts, checks their weights, reconstructs the bone transforms in the native trace and evaluates every edge with differing endpoint weights at each picture. This is a geometric estimate from reported poses. A render still needs visual inspection for occlusion, lighting, silhouette and cloth intersections.

For each sole, the test compares the lowest outsole vertex with the lowest corner of the rig's oriented foot box. The support row includes samples where that corner is within 3 mm of the horizontal floor. The graph of previous-step contacts can retain or report a pair while a foot is airborne. In the patrol at tick 483 the pair `1:32` accompanies a corner 57.11 mm above the deck and a sole 57.71 mm above it. For landing counts, use the additional 10 mm geometric cutoff in the [helm judge](../../../crates/cli/tests/support/helm_measure.rs). The patrol recorded four landings per foot and reached 1.56 m along +Z.

Signal lifted the glove to 1.916 m and reached 0.664 m in front of the chest. Both thighs registered on the bench in 237 pictures. Intersecting the skinned underside with the board's depth bounds gives a maximum 2.73 mm error from tick 575 onward. During the initial contact transition the largest gap was 16.38 mm at tick 520.

## Known limits

* The rig has two bones per arm and no wrist or finger joints. Each glove has a fixed, gently curled shape. The point clip indicates a direction with the whole hand.
* Linear weights preserve the welded seams. In the largest wave a 2.31 mm underarm edge still reaches 5.37 times its rest length. The material creases are authored shapes and texture relief. There is no runtime cloth simulation.
* The four rigid pieces have no extra mass or collision. The straps stay with the torso or pelvis. Expect occasional overlap with sleeves or shoulder padding in extreme poses. The helmet lamp, radio, vest and belt project beyond the original body shapes. Allow space for them in a vehicle, doorway or close follow camera.
* The deck proof uses a flat part of the road. It establishes local fit and contact only. Entering a truck, climbing, swimming, carrying someone or gripping a line require separate tests and gameplay rules.
* The coast proof follows the generated Saltline layout used for this review. A changed deck elevation, truck ID or wheel mount order calls for restaging `shore` in `proof.py`. The standalone models have no dependency on that layout.
