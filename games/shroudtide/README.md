# Shroudtide

An original game and a [fixed test for starting a game from scratch](BRIEF.md). A wreck diver is trying to reach a woman trapped in a flooded fortress. The same chain pulls a shield out of line, carries the diver across a gap and catches a ring in the woman's armour.

[Watch the gameplay film](../../docs/showcase/shroudtide.mp4) · [Harbour Watch test results](HARBOUR.md) · [The first blind visit](VISIT.md)

## Play the game

Start at the repository root with the [local toolchain](../../BUILD.md#quick-start). Choose an unused destination. The builder starts with Auteur's empty template, then generates the fortress, characters, music, sounds and rules. The first command prepares a new copy. Run the last command again to resume from a save.

```sh
python3 games/shroudtide/make.py target/shroudtide --mode game --jobs 4
cd target/shroudtide
./game play --render pbr --size 1280x720 --pacing
```

Press **Enter** to start, **P** to see the controls and **G** to show the way. **Esc** closes the game. For a lighter renderer use `--render balanced`. [Full controls](PLAY.md) · [Art and sound sources](ART.md) · [First blind visit](VISIT.md)

## Test and package a change

From the generated game directory, try a recorded battle or make a Linux build and an editable archive. The release check compares every state in all five recordings. It also starts a new process at each intermediate save on both winning routes. Allow time for the restarts. The player verifies the entire input history when loading a save.

```sh
./game demo --case sever --render balanced --pacing
./game release ../shroudtide-release --size 1280x720 --guide PLAY.md \
  --jobs 2 --resume-all --resume-cases sever,bind
```

For a quicker check, run the following from the repository root. The control test uses the native player. The Node scripts exercise the generated rules, including a gunner firing down a slope, a chain sliding over a crate, hand contact with a crank, the diver's footwork and the pike counterattack. Use Node 24 or newer with a trusted local project.

```sh
python3 games/shroudtide/controls.py target/shroudtide
node games/shroudtide/rifle.cjs target/shroudtide
node games/shroudtide/capstan.cjs target/shroudtide
node games/shroudtide/gait.cjs target/shroudtide
node games/shroudtide/pike.cjs target/shroudtide
```

## Reproduce the first run

The [fixed brief](BRIEF.md) records the starting conditions. To check just the simulation on your current revision, use a second empty directory.

```sh
python3 games/shroudtide/make.py target/shroudtide-rules --mode logic
./auteur check target/shroudtide-rules --case shore
```

This skips visual assets and sound. The [first rules test](FIRST.md) records what failed before the complete build.

## Experiment log

* 17 December 2026 at 13:25 UTC. Starting commit [72f5261](https://github.com/obsessixnv/auteur/commit/72f5261b39d3d4847e89852b2d745568dde0126a), template `empty`, smoke case tick 60 hash `94baef0c4b35738e`. The two template files that define behaviour have SHA-256 `cf70a9a25998e82061c1e9471d428c68fd8e5349323a048ec55538b9356aa44b` (rules) and `8179008ca46f9c3e05f28eddc79f39257c64c8d6c141babe0ab07f6ead53f5cb` (scene).
* The frozen Linux engine binary has SHA-256 `ec6634f1ade6f4d9eba195f84b5c6bd83610b89c0fcb47f3c2b5569ffe257cbb`. The brief is commit `0a4351a`. One agent owns simulation, playtesting and integration. Three contributors are building new castle, diver and boss assets in parallel.
* 13:50 UTC. The first run failed strict checking on a missing field in the level type. The next failed the rule guard on a top-level expression for π. After correcting both, the shore input produced three hits on the diver by tick 560. The title test held its initial state for 90 ticks. Neither test establishes a playable build.

* 18 December 2026. The [first playable build and blind visit](VISIT.md) include both endings, verified packaged restarts and the first complete input recording from an agent that only saw the screen. The short session and repeated combat tactics leave the first-visit target open.

The [prompt](BRIEF.md) is the source of the acceptance criteria. Separate runs of the generator reproduce this game's files. Only an independent implementation from an empty project counts as another attempt at the prompt.
