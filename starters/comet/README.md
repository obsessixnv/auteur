# Comet Café

A rooftop chef has 17½ seconds to catch six of eight falling stars. Dodge peppers to stay safe, or catch them on the lid for extra points. Two burns close the kitchen.

## Play

After [building Auteur](../../BUILD.md), run these commands from the repository root. Choose a new project folder.

```sh
python3 starters/comet/make.py projects/comet-cafe
cd projects/comet-cafe
./game play --fresh
```

Press **Enter** to open. Tap **A** or **D** to move. Hold **Space** to block a pepper and release it before the star lands. See [controls and scoring](PLAY.md) or watch a recorded shift with `./game demo --case limit`.

## Find the last safe press

Two recordings differ by one input tick. The chef earns 110 points in `limit` and loses after 20 in `late`. Start in the generated project.

```sh
./game batch --jobs 2
./game trace --case late --event sound:burn --values stars,burns,blocks
```

All seven cases should pass, including the deliberate losses. The trace shows burns on pictures 257 and 387. Picture 387 was drawn from input tick 386. The lid press appears under `next_input_edits` because it affects picture 388, after the kitchen closes.

Try adding a single tick of cover at three different times. Use a new output folder to keep each trial recording and the report.

```sh
./game sweep 1:lid --case late --start 385 --end 387 --duration 1 --goal won --jobs 1 --out ../lid-window
```

Only **386** saves the run. The winning trial reaches the same final state as `limit`. Its `result.passed` is false because the original `late` case still requires a loss. The sweep leaves the original recording alone.

## Change the game instead

Run `./game save day-one`. In `scene.world`, change `value.lead 44` to `value.lead 43`. This puts the pepper one tick closer to its star, giving the player an extra tick to block it.

```sh
./game compare day-one --case late
```

Look for the change in `first_values.lead`. The same recording now wins 110 points. Set the value back to 44 to restore the original challenge.

## Source

[make.py](make.py) starts with `auteur new --template empty` and adds a local extension. [kitchen.ts](kitchen.ts) moves the tray and schedules the food. [main.ts](main.ts) resolves each landing and updates the score, sounds and prompts. [paint.py](paint.py) and [sound.py](sound.py) generate the artwork and music offline with Python's standard library.

From the repository root, `python3 -B -m unittest games.comet.test_game` builds a disposable project and checks the seven recordings, a reset, the one-tick rescue and the closing receipts. It also tries a deliberately crowded layout.

## Keep falling food visible

A player could read every counter but still missed the first part of the drop. The centers of all eight stars and seven peppers crossed the top row of controls. Each crossing lasted a quarter of a second. The revised path enters below the counters and keeps each landing on its original tick.

```sh
./game layout --case perfect --body 20
./game layout --case perfect --body 21
./game screens 81,106,211,223 --case perfect --out ../drops
```

The first command follows the star, the second the pepper. Both should report zero matching pictures and a positive on-screen count. Look at the images for the actual edges of the ingredients.

## Check the closing receipt

The top counter switches from remaining orders to a receipt on the first picture of the verdict. In `perfect`, eight stars and seven blocks account for all 115 points. In `burn`, the kitchen closes early with two stars, no blocks and a star still in midair.

```sh
./game layout --case burn --query title --start 386
./game tool kitchen.screen --case burn
./game layout --case burn --body 20
```

Picture 386 shows `6 STARS LEFT  20 PTS`. Pictures 387–480 show `2 STARS   0 BLOCKS`. Every recording requires `kitchen.screen` to find zero pictures with overlapping controls and zero with a control covering the star's center. Each measurement needs samples. The route's cue checks also require every caption to fit.

Try moving the result card down in a disposable copy. In `rules/main.ts`, change `box(114, 60, 412)` to `box(114, 104, 412)`. Run `./game check --case burn` and repeat the last layout command. The score stays at 20, but the result card covers the star's center on all 94 closing pictures. The same edit passes on `perfect` because its last star reached the tray. Restore the original position before continuing.

## Compare two shifts

```sh
./game review-takes late limit ../pepper --at 387 --radius 75
./game panel kitchen.lead ../orders.html --jobs 2
./game release ../cafe-release --resume
```

Open `../pepper/index.html` to scrub through the block with either soundtrack. In the panel, choose 43 and 44 to compare the same press on two versions. The last command builds and tests the source and native archives across all seven shifts.
