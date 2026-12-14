# Last Ferry

A harbour master gives the player six crossings to bring four neighbours home. The player chooses which road to take. Two of the roads disappear under the tide. A neighbour can be out of reach while both roads to their house still look dry.

This is the [coastal town scenario](../../docs/plan.md#b-a-game-that-develops-its-own-editor) in the engine plan. It uses the empty template, a local extension, fixed camera, native dialogue and keyboard and pointer input. The painted town uses [Sunwake’s](../sunwake/README.md) model tools, sea, music and ambience. The new village, sailors, bridges and ferry are built locally. The sailors follow authored paths. The challenge is planning ahead.

## Play

After [building the engine](../../BUILD.md), run these commands from the repository root. Choose a new directory when generating a game.

```sh
python3 -B games/ferry/make.py projects/last-ferry
cd projects/last-ferry
./game play --fresh
```

[Controls](PLAY.md) · Choose a first stop with the arrows and Enter or click a reply. Travel with A, S, D, F and Space. Only reachable **adjacent** stops have a key on their button. Use R after the opening choice to restart. Thinking costs no turns.

## How the map works

The same `openRoad` function governs movement and the look-ahead in `extensions/tides/tides.ts`. On each arrival the latter explores walks up to departure. It keeps a home if at least one walk can collect that resident and finish at the pier. Each resident may have a different successful walk. Reaching all of them on one walk is a separate win condition. A road being open now does not guarantee a way back.

The world records whether each home is reachable, cut off, following the captain or safely aboard. The extension manifest binds those fields and the individual road states to real landmark IDs. The [overlay](../../docs/extension-tools.md#draw-recorded-values-on-a-map), the agent's query and regression checks all read this record. The map shows state at the last arrival while the party is crossing.

```sh
./game tools
./game overlay tides.homes --case east --at 223 --out ../homes.html
./game dependencies overlay:tides.homes
./game tool tides.warning
./game tool tides.shortcut
./game panel tides.high ../tide-settings.html
```

## Reproduce the broken forecast

From the repository root, build the earlier schedule. Use a disposable project so the play copy and its save stay intact.

```sh
python3 -B games/ferry/make.py projects/evening --draft
cd projects/evening
./game save original
./game panel tides.high ../evening.html
```

In the exported panel choose crossing 2, export the edit and apply it with `./game apply PATH_TO_EDIT`. The only game value that changes is `tide`. The original eastward recording should still expect a win during this experiment.

```sh
./game overlay tides.homes --baseline original --case east --at 223 --out ../earlier.html
./game tool tides.warning
./game tool tides.shortcut
```

Both checks should now fail on the late warning. Inspect individual observations to see that the shortcut still works. At picture 18 the harbour master tells the player to go east. Following the advice leaves Ada behind at 223. The flats close at 335. The gong sounds at 447, a full crossing too late and from the submerged bridge.

The playable version keeps the earlier tide. It changes the opening advice and schedules the alarm one crossing before the flats flood. The east recording remains a loss. Play `./game demo --case west` for a five-crossing rescue or `./game demo --case stairs` for a six-crossing rescue using the old steps. Both work with the earlier tide.

Run `python3 -B -m unittest -v games.ferry.test_game` from the repository root to reproduce the experiment, including the corrected version, rejected moves, a trapped group, a retry and a pointer-only win.

## Test a proposed repair

After moving the draft tide to crossing 2, read `./game source sound:gong` and `./game source text:bay:warning`. Run the [two-edit rehearsal](../../authoring/AGENT.md#try-a-repair-on-a-copy) with the current source digest. Use this proposal as `../proposal.json`.

```json
{
  "source": "replace with current digest",
  "edits": [
    {"file":"extensions/tides/tides.ts","before":"if(turn===3) {","after":"if(turn===tide-1) {"},
    {"file":"bay.strings","before":"Go east first. Ada can wait.","after":"Go west to Ada first."}
  ]
}
```

```sh
./game rehearse ../proposal.json --checks tides.warning,tides.shortcut,tides.rescue --out ../rehearsal
```

The expected result is seven passing routes, three repaired checks and one persistent failure on east. Keeping that original failure lets the director judge whether losing the old route is an acceptable consequence. Compare the candidate against its own saved `base` to see the advice change at 18 and hear the gong at 223.
