# Building Saltwake

Run these commands from the source bundle root with Python 3, NumPy and Pillow. Use a separate output directory for each build. Python generates the mesh buffers and texture channels locally. The builder also prunes obsolete geometry from its own `models/stone` output.

```sh
export PYTHONPATH="$PWD/src"
out="$PWD/scratch/saltwake"
python3 -B src/castle/build.py "$out"
python3 -B tests/castle/scene.py "$out"
python3 -B tests/castle/routes.py "$out"
python3 -B tests/castle/width.py
python3 -B tests/castle/clearance.py "$out" --margin .37
```

The `--draft` switch reduces the resolution of the large surface maps. The `--proxy` switch makes a set of simple solids for walking the map. The scene audit expects a full or draft build.

## Assembly

Insert `castle.world` into the game world before its completion line. Include `models/stone` with its relative paths intact. The game supplies its own camera, characters, rules and interface. The environment uses body IDs 10000 through 49999.

`route.json` contains 31 decks, walls, interaction positions, named local features, gate obstructions and motion offsets. Coordinates are in metres with Y up, north along negative Z and east along positive X. Each floor has its X and Z bounds followed by heights for the southwest, southeast, northwest and northeast corners. Walk the plane beneath each visible flight of steps. A wall is an axis-aligned box given by its minimum X and Z, maximum X and Z, bottom Y and top Y.

Copy the generated `saltwind.ts` into the game rules and call `saltwind(w)` once per simulation tick. The generator inserts the pivot data above the source of `wind.ts`. Hinged strips move from the mast or yardarm toward the hem. Delta motion on other bodies comes from the game. Gate leaves, bells, the reliquary, flood surface and sluice shutters have their own root bodies with mounted detail parts. Quenching reverses the flood. Breaking the lock lifts the final leaf and reveals a torrent.

## Editing the world

- Start in `plan.py` for changes to a walk, end elevation, gate or landmark. The deck order is shared with the game. `fabric.py` cuts the shell at the shared edges. `stone_batches.json` maps each exported static batch back to its source sections.
- The opening spans `coast.py`, `wreck.py` and `rigging.py`. The shortcut meets `yard.py` underneath the high walk. `skyline.py` places the distant keeps, piers and flying buttresses.
- The western works in `foundry.py` and `pourhouse.py` have three stairs divided by two casting bays. The eastern walk in `cloister.py` and `ambulatory.py` curves around the raised font.
- The optional crypt and the upper sanctuary are in `chapels.py`. The exposed walk in `ramparts.py` leads past the lookout and duel dais. `gatehouse.py` builds the paired spillways, memorials and gate machinery. `heart.py` builds the final nave. Moving fixtures belong to `instruments.py`.
- `stonework.py` writes glTF geometry with normals, UVs and local material references. `gothic.py` and `ornament.py` supply recurring details. `pigments.py`, `glass.py` and `facing.py` make the material maps used by `finishes.py` and the room builders. `sky.py`, `weathering.py` and `squall.py` handle light, deposits and exterior rain.

## Inspecting a build

Set `AUTEUR_ENGINE` to an absolute path to the native engine executable. The surveys add test cameras and rules in the chosen output directory.

```sh
python3 -B tests/castle/look.py "$out" capture/survey wreck yard forge cloister guard tower chapel arena --size 1280x720
python3 -B tests/castle/wind.py "$out" capture/rig --mode sail
python3 -B tests/castle/wind.py "$out" capture/bay --mode bay
python3 -B tests/castle/flood.py "$out" capture/flood
python3 -B tests/castle/budget.py "$out" guard chapel --frames 60
```

The clearance test checks the seams with a 37 cm radius and prints a visual inspection list. Small candle groups, rigging, spray and overhead ornament can extend into that list. Check any new hits against their actual height and the travel path. The route and width tests use independent grids with 25 cm and 5 cm spacing respectively.

The budget test measures isolated architecture with a fixed camera and includes frame readback. Measure the complete game separately with its actor poses, camera, effects and rules enabled.

## The eastern harbour

The cottages, church and rising sea are in `harbour.py`. The two boats, hoist, wharf, lanterns and broken reflections are in `quay.py`. The village sits east of the wreck in the same scene. You can see it from the lookout. It lies beyond the walkable decks.

The two levers in `instruments.py` turn around their local X axes. The pivot for `blue_handle` is 1.07 m above `quench`. The pivot for `gold_handle` is 1.07 m above `break`. In each case the centre of the grip starts at (0, 0.62, 0.27) relative to its pivot. The grip has a diameter of 35 mm. A positive angle brings the bar toward the glove.

Both endings share a 53 degree camera move over 180 ticks. Keep the six `hearth_0` to `hearth_5` values at 1 for The Watch. For Open Sea, advance all three `surge` parts linearly along the offsets in `route.json` from tick 20 to tick 158. The faster rising water overtakes the crest before the shot ends. Ease each hearth value from 1 to 0 over 0.024 of that interval, starting at fractions 0.263, 0.345, 0.446, 0.534, 0.646 and 0.819 respectively. The belfry goes dark last. The survey below includes both complete shots and a second set of camera positions.

```sh
python3 -B tests/castle/undertide.py "$out" capture/harbour --mode sites
python3 -B tests/castle/undertide.py "$out" capture/watch --mode watch
python3 -B tests/castle/undertide.py "$out" capture/open --mode open
```
