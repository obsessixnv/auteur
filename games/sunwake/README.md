# Sunwake

A short, original co-op game built from the empty Auteur project. Two tugboats tow a small sun between island lighthouses. Play on a shared keyboard or let the second boat follow. [Controls](PLAY.md)

From the repository root with the release engine built, choose an unused project directory.

```sh
python3 -B games/sunwake/make.py projects/sunwake
cd projects/sunwake
./game play --fresh
./game demo --case duo
./game batch
./game tool tow.crossing
./game trace --case rescue --event value:linked --values breaks --body 3
./game build ../../dist/Sunwake
```

The generated project is editable and self-contained apart from the authoring runtime. The shipped game needs only the native executable and its adjacent data directory. Start a fresh standalone run with `./game --from 0` in the package folder. Keep the existing save for later by using that flag.

## How it works

The generator calls the public empty template and extension commands. It writes the game's own worlds, materials, meshes, WAVs, controls and recordings. It reuses the repository's glTF writer. No game-specific engine changes or network calls are required. The source recipes are deterministic for the local toolchain. Generate into a new directory after editing the recipes.

The three dynamic hulls share a horizontal plane. The steering rule applies velocity changes, line tension, drag, wind and a reaction to each tug. Physics resolves the contacts. Returning to the cargo restores a broken line. The navigation rings and rope markers have submerged anchors clear of the hulls. The second player can join or leave. Checkpoints, course changes and the score use the normal campaign format.

| Recording | What to look for |
| --- | --- |
| crossing | One player and a following tug cross all three harbors. |
| duo | Two separate players steer and share horn duties. |
| [newcomer](newcomer.log) | A screen-only agent works out steering, lights three gates and wins with 432 points. |
| rescue | A line breaks and reconnects. A win still fails the clean crossing check. |
| retry | A failed attempt restarts the harbor, then succeeds. |
| timeout | The tide runs out after a minute of incomplete travel. |

The newcomer recording came from a fresh Claude session with an objective, a game screen and keyboard controls. It saw 19 pictures. Independent replay checked all 1,516 states before the input changes were copied here. Try `./game demo --case newcomer` in a newly generated project. The initial arrow key steers the second seat while the game is still in solo mode. Watch the change to D at tick 270 and the first horn at 406.

Run `python3 -B games/sunwake/test_game.py` from the repository root to regenerate a fresh project and test these recordings. The recorded winning route takes roughly 25 seconds. Real player handling, difficulty and enjoyment are open questions.
