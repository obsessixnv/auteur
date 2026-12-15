# Line Twelve

A short branching mystery with two locations, four endings and a concert train. Pick up two conflicting calls at the switchboard, inspect the night ledger and bring the choir to the right platform. Sound cues also have written equivalents. The [controls](PLAY.md) work by keyboard or mouse.

## Make the game

From the repository root with the release engine built, choose an unused project directory.

```sh
python3 -B games/twelve/make.py projects/twelve
cd projects/twelve
./game play --fresh
```

The generator starts with an empty project and enables a dispatch extension. It draws its own signs, city, train and signal cabin with the printing code shared with Moonwell. It synthesises a mechanical pulse, two signal sounds and four musical endings. No remote services or model credentials are needed.

## Check the writing

```sh
./game branches --cases midnight
./game branches --limit 100
./game trace --case midnight --event answer --values checked,checked_load,line,station,mix
./game dependencies reply:points:signal:blue
./game tool dispatch.duet
./game tool dispatch.arrival
./game batch
```

The first command deliberately fails. The winning route leaves untested replies. All six recordings together exercise every answer, including a return to the first location. A player can win by guessing. The duet check also expects the clues and the musical payoff. The arrival check watches the train travel 15 world units to the station on the 100-point stairs ending. The empty platform should fail that check. Checkpoint tests use the published package from the project folder.

```sh
./game build ../night-release
./game verify-build ../night-release/linux/game --resume
```

The scripts, text and endings are editable in the generated project. The entry points are `wire.dialogue`, `wire.strings`, `points.dialogue`, `points.strings`, `rules/main.ts` and `extensions/dispatch/dispatch.ts`. Preserve the old recordings when changing reply order. An input picks a row on screen, so moving a reply can change its outcome.
