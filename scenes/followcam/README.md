# Follow camera study

The [camera extension](../../authoring/followcam/README.md) runs alongside
the [combat study](../combat/README.md). Two armoured opponents step into
a pincer. The player approaches, cuts, evades, switches subjects three times
and releases. A second take follows a runner into the underground passage,
around the rosette and onto a higher landing. Both use the public rule API.

## Courtyard

From the repository root, set `AUTEUR_ENGINE` to an absolute release binary.
Choose new output directories. With a built [district](../../authoring/architecture/README.md)
you can reuse its output in `--district`. Omit that flag for an empty stage.
The `--draft` flag on the camera generator reduces the suit texture resolution.

```sh
python3 -B -m authoring.architecture build scenes/architecture/district.json target/district
python3 -B scenes/followcam/make.py target/court --district target/district
(
  cd target/court
  "$AUTEUR_ENGINE" run scene.world --levels game.levels --rules rules --ticks 660 \
    --trace court.tsv --hashes court.hashes \
    --pictures 1,62,132,220,239,366 --render pbr --size 1280x720 --out pictures
)
python3 -B scenes/followcam/check.py target/court/court.tsv
```

## Descent

```sh
python3 -B scenes/followcam/make.py target/walk --district target/district --route ossuary
(
  cd target/walk
  "$AUTEUR_ENGINE" run scene.world --levels game.levels --rules rules --ticks 1320 \
    --trace walk.tsv --hashes walk.hashes \
    --pictures 1,172,278,382,522,740 --render pbr --size 1280x720 --out pictures
)
python3 -B scenes/followcam/check.py target/walk/walk.tsv --ossuary
```

For headless measurements omit `--pictures`, `--render`, `--size` and `--out`.
The checker projects standing head, upper body and feet independently from
the native view. It checks full subject height, direct chest visibility,
selection order, maximum camera travel, optical rotation and field of view
change. The route also has to reach the lower chamber and final landing.

For continuous motion try the following inside either generated directory.

```sh
"$AUTEUR_ENGINE" film scene.world --levels game.levels --rules rules \
  --ticks 279 --size 1152x648 --render pbr --out motion
```

## Drive it

Generate a fresh study with `--live` for manual control. Add `--mouse` for
relative mouse look. `--route ossuary` starts the player at the sally stair
approach without opponents. Run this from the new output directory.

```sh
"$AUTEUR_ENGINE" play scene.world --levels game.levels --rules rules \
  --keys play.keys --render pbr --size 1280x720
```

Use WASD or the left stick for movement. Q/E orbit, R/F change elevation,
and C recenters. The right stick or optional mouse controls both axes.
T or right-stick click toggles lock. Z/X or the shoulder buttons cycle
through visible subjects. J cuts, K chops, U guards and Space evades.
