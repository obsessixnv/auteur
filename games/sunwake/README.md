# Sunwake

Two tugboats tow the sunrise through three fishing villages. Sound the horn inside the gold ring, then bring the sun to rest by the lighthouse. Steer both boats with a friend or let the blue tug follow. Press **C** to move between the chart and the crew.

[![The two tugs beside the floating sun](../../docs/showcase/sunwake.png)](../../docs/showcase/sunwake.mp4)

[Watch 29 seconds of gameplay](../../docs/showcase/sunwake.mp4) · [Controls](PLAY.md) · [Asset list](design/assets.csv)

From the repository root with the release engine built, choose an unused project directory.

```sh
python3 -B games/sunwake/make.py projects/sunwake
cd projects/sunwake
./game play --fresh
./game demo --case deck
./game demo --case duo
./game batch
./game tool tow.crossing
./game trace --case rescue --event value:linked --values breaks --body 3
./game build ../../dist/Sunwake
```

The generated project is editable and self-contained apart from the authoring runtime. The shipped game needs only the native executable and its adjacent data directory. Start a fresh standalone run with `./game --from 0` in the package folder. Keep the existing save for later by using that flag.

## Inspect a shot

Run these in the generated project. The first command finds the closest approach to a screen edge and the largest movement on screen for the blue tug. The second cuts a film and records which input produced every picture.

```sh
./game motion --case deck --body 2 --start 180 --end 520
./game reel ../../games/sunwake/design/film.json ../../dist/Sunwake-film --size 1280x720 --controls
```

## How it works

The generator calls the public empty template and extension commands. It writes the game's own worlds, materials, meshes, WAVs, controls and recordings. It reuses the repository's glTF writer. No game-specific engine changes or network calls are required. The source recipes are deterministic for the local toolchain. Generate into a new directory after editing the recipes.

The three dynamic hulls share a horizontal plane. The steering rule applies velocity changes, line tension, drag, wind and a reaction to each tug. Physics resolves the contacts. Returning to the cargo restores a broken line. The navigation rings and rope markers have submerged anchors clear of the hulls. The second player can join or leave. Checkpoints, course changes and the score use the normal campaign format.

| Recording | What to look for |
| --- | --- |
| crossing | One player and a following tug cross all three harbors. |
| deck | The same crossing with a tap of C. The camera follows the crew and pulls out if the boats separate. |
| duo | Two separate players steer and share horn duties. |
| [newcomer](newcomer.log) | A screen-only agent works out steering, lights three gates and wins with 432 points. |
| rescue | A line breaks and reconnects. A win still fails the clean crossing check. |
| retry | A failed attempt restarts the harbor, then succeeds. |
| timeout | The tide runs out after a minute of incomplete travel. |

The newcomer recording came from a fresh Claude session with an objective, a game screen and keyboard controls. It saw 19 pictures. Independent replay checked all 1,516 states before the input changes were copied here. Try `./game demo --case newcomer` in a newly generated project. The initial arrow key steers the second seat while the game is still in solo mode. Watch the change to D at tick 270 and the first horn at 406.

Run `python3 -B games/sunwake/test_game.py` from the repository root to regenerate a fresh project and test these recordings. The recorded winning route takes roughly 25 seconds. Real player handling, difficulty and enjoyment are open questions.
