# The first complete blind visit

One agent crossed the fortress and finished on its first life. The end card appeared after about **six minutes of game time**. The intended first visit is 15–30 minutes. We need a continuous human playtest to assess that target.

## What the player knew

The player saw the game in 960 × 540 PBR frames. It could press keys, move the mouse and wait, then inspect the new picture. It had no access to the project, simulation values, route planner or developer hints. The game clock stopped between requests. The session took about 38 minutes including deliberation, image delivery and input. This exercise cannot judge audio, continuous camera movement or live reaction difficulty.

The [input log](visits/first.log) is from the [first playable revision](https://github.com/obsessixnv/auteur/commit/bdbac973d5b7b8257728d84f308c0cff0f044fa6). Each row is an ordinary input change. The final change is followed by 883 ticks with no further input. We replayed the recording in a second process without the window and compared every state hash, including tick zero. All **21,929** matched.

| Tick | Observation |
| ---: | --- |
| 4,516 | Entered the Close |
| 7,549 | Opening the lower stair made the layout click |
| 10,412 | The diver appeared to turn a wheel without touching it |
| 10,568 | Reached the docks |
| 11,140 | The two pale lines mentioned on screen were hard to find |
| 17,321 | Entered the Crown and recognized the opening wreck from above |
| 18,749 | The player tried to lock on to the boss and inadvertently released the automatic lock |
| 20,000 | The breastplate feedback appeared to contradict the glowing heart |
| 21,044 | Chose to share the chain |
| 21,499 | Won with score 1,672 |
| 21,928 | Stopped on the end card with three vials left |

The player killed 37 enemies, took 14 hits, made one clean escape, pulled 13 shields aside and interrupted the boss twice. The blue ring taught the player to recognize a vulnerable point on both a shield and a giant. A repeated heavy strike or hook combination solved most fights. Groups with different weapons gave the player more to think about.

## Replay the original inputs

Save a copy of [first.log](visits/first.log) before checking out the earlier game. Use a separate checkout at `bdbac973` with the [local toolchain](../../BUILD.md#quick-start). These commands assume that the log is in the parent directory of the checkout and the engine is in the usual Cargo target directory.

```sh
python3 games/shroudtide/make.py target/first-visit --mode game --jobs 4
cd target/first-visit
../release/eng run scene.world --levels game.levels --rules rules \
  --ticks 21928 --inputs ../../../first.log --hashes ../visitor.states
sha256sum ../visitor.states
```

The recorded final state was `74bda2949405c4c8`. The SHA-256 of the entire Linux hash stream was `0897222975ce1e4e0656f0a26325aa50c22b5bc17ce4dafb05c111daee56e82e`. The [first run](README.md#experiment-log) identifies the frozen executable. Newer combat, presentation and controls change the game. Keep this visit separate from the current victory recordings.

## What the build checked

The extracted Linux game and the editable project agreed on **55,557** states across five recordings. A second check reopened each of the nine intermediate saves or district transitions on each winning route. All 18 continuations matched.

| Recording | States including the opening | Result |
| --- | ---: | --- |
| Title | 91 | Waiting for input |
| Shore | 561 | Opening combat |
| Fall | 2,078 | Death and recovery |
| Sever | 24,367 | Won |
| Bind | 28,460 | Won |

The live window still had visible stalls on first contact and on entering a district. See the [shader timings](../../docs/decisions/0209-window-shaders.md) for a comparison using the same game and input.
