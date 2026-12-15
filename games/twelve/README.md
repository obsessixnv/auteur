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

## Find a change with one different key

From the repository root, use the unedited project above. Write two independent proposals outside the game. Choose new output folders.

```sh
python3 -B games/twelve/choices.py projects/twelve projects/proposals
./auteur challenge projects/twelve 1:ok,1:down,1:up --case empty \
  --proposal projects/proposals/words.json --start 110 --end 110 \
  --out projects/word-test --keep 1
./auteur compare projects/word-test/game earlier --case choice-1
```

The original route calls Copper. Trial 1 replaces Enter with Down at input tick 110. The next Enter calls Blue. Look under `first_presentation.dialogue_text` for the new clue at picture 221. Every state hash stays identical.

The second proposal lets the choir at Glass Hall sing with yesterday's recorded pianist if the player checked the baggage slip and chose a duet. All six existing recordings miss this combination.

```sh
./auteur challenge projects/twelve 1:down,1:up,1:ok --case midnight \
  --proposal projects/proposals/ending.json --start 1678 --end 1678 \
  --out projects/ending-test --keep 2
./auteur compare projects/ending-test/game earlier --case choice-2
```

At tick 1678, trial 2 replaces Down with Enter to accept Glass Hall early. The next Enter chooses the duet. At picture 1701 the 100-point loss becomes a 225-point win, and the footsteps give way to a chorus.

Each `--keep` creates a separate editable game with a saved version named `earlier`. Both versions replay the same changed input. The new cases inherit the original requirements. The first stops mid-story and the second misses the original 300-point goal, so both new cases deliberately fail their checks. The original game stays intact.
