# Slipstream

An alpine road race played with four face-up cards and a three-card queue. Let the blue car pass to catch its slipstream, save an Apex for a bend or risk another Rev before the engine overheats. The last slot you use before the pit stop receives a permanent upgrade. Blue wins ties.

## Drive

After [building Auteur](../../BUILD.md), run these commands from the repository root with a new project directory.

```sh
python3 -B starters/deck/make.py projects/slipstream
cd projects/slipstream
./game play --fresh
```

[Controls](PLAY.md) · Click a card or press A, S, D or F. Use R before the finish to restart. The road moves while you think. Each decision advances the race by one leg.

The number under a card shows its move on the current leg. Subtract Blue’s move to get the change in your lead. At six heat or more, the engine stalls, you move one and your heat resets to two. The pit offers a permanent upgrade. Fitting Nitro costs no heat until you play it.

After a play, the first card in the draw queue fills the empty slot. Look for NEW and the slot letter. The card you played goes to the back of the queue.

## Try changing one card

The photo finish wins by one point. Reduce Nitro's distance by one and look for the earliest **visible** consequence. Use the same input timings and preserve the original expectation.

```sh
./game source function:forecast
./game experiment ../slower
cd ../slower
```

In `extensions/motor/motor.ts`, change `const NITRO = 8;` to `const NITRO = 7;`. Then run the following commands. The first returns a failing verdict.

```sh
./game batch --baseline base --cases photo,cool,record
./game align --case photo --baseline base --event value:decision --values lead,speed,sector,heat,played
./game review base ../pit --case photo --at 326 --radius 30
```

The preview changes at picture 326. Neither car gains or loses ground until decision eight at picture 645. Photo drops to 100 and loses the tie. Cool installs Ice and keeps 104. Record still wins, with 107 instead of 109. Try the same edit through [source rehearsal](../../authoring/AGENT.md#try-a-repair-on-a-copy) with checks `motor.photo,motor.heat,motor.readable`.

## How it works

The [creator](make.py) starts from the empty template. The [motor extension](race.ts) shares a single forecast between card previews and the actual race. [Presentation](main.ts) drives the road, cars, effects and controls from world values. [Artwork](poster.py) and [sound](sound.py) are generated locally. No remote service or model is required.

Run `python3 -B -m unittest -v games.deck.test_game` from the repository root. Eight cases include a tie, overheating, pointer play, a restart and fast input. Aligning the fast and ordinary recordings by decision compares play even when their clocks disagree.

## Check the sound of a pass

Run `./game tool motor.sounds`. Each increase in Red's Tow bonus count should coincide with the wind. Every increase in Red's pass count should coincide with a chime. Use `--case retry` for one overtake before the restart and three afterwards. The [extension guide](../../docs/extension-tools.md#match-an-event-to-a-value-increase) explains how to check the timing even when a score stays the same.

## Find a rule change the existing races miss

From a fresh Slipstream project run `./game experiment ../wider`. In the new project's `extensions/motor/motor.ts`, change `lead>=-3` to `lead>=-4`. Let Red draft even when four behind. Leave the recordings alone.

```sh
cd ../wider
./game batch --baseline base
./game challenge 1:slot0,1:slot1,1:slot2,1:slot3 --baseline base --case photo --budget 30 --jobs 3 --out ../choices --keep 9
```

The eight original races give the same states. Of 30 individual substitutions on `photo`, trial 9 changes the result between versions. It presses F instead of D at 244. Both versions fall four behind at 565. At 566 the new preview offers an extra point for Nitro. Playing it ties Blue, which removes the next Tow bonus. At 725 the sound and lead change. Both races lose, with scores of 99 and 97 respectively. The original route normally wins, so both altered runs fail its win check.

Inspect `../choices/trial-9.json` for the compared controls. The original project and its recordings stay intact. The game guide still says one to three behind. If the wider draft becomes a design choice, update the player instructions and record a route that exercises the new boundary.


To inspect both revisions with the new recording, use the generated project in `../choices/game`. This short review includes the card preview and both plays.

```sh
cd ../choices/game
./game compare earlier --case choice-9
./game review earlier ../../turn --case choice-9 --at 645 --radius 100 --size 960x540
```

Open `../../turn/index.html`. Step from picture 565 to 566 to see the revised previews. Jump to 725 and switch audio tracks to hear what happened to Tow.
