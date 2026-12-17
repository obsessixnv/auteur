# Shroudtide

An original game and a [fixed test for starting a game from scratch](BRIEF.md). A wreck diver is trying to reach a woman trapped in a flooded fortress. The same chain pulls a shield out of line, carries the diver across a gap and catches a ring in the woman's armour.

## Reproduce the first run

Start at the repository root with the [local engine and compiler](../../BUILD.md). Give the builder a new destination. Every build asks Auteur for an empty project before writing its own levels and rules. Generated worlds belong in a scratch directory.

```sh
python3 games/shroudtide/make.py target/shroudtide-rules --mode logic
./auteur check target/shroudtide-rules --case shore
```

This command exercises the simulation with the native runtime. It skips visual assets and sound. [Controls](PLAY.md) and [art sources](ART.md) live beside the generators.

## Experiment log

* 17 December 2026 at 13:25 UTC. Starting commit [72f5261](https://github.com/obsessixnv/auteur/commit/72f5261b39d3d4847e89852b2d745568dde0126a), template `empty`, smoke case tick 60 hash `94baef0c4b35738e`. The two template files that define behaviour have SHA-256 `cf70a9a25998e82061c1e9471d428c68fd8e5349323a048ec55538b9356aa44b` (rules) and `8179008ca46f9c3e05f28eddc79f39257c64c8d6c141babe0ab07f6ead53f5cb` (scene).
* The frozen Linux engine binary has SHA-256 `ec6634f1ade6f4d9eba195f84b5c6bd83610b89c0fcb47f3c2b5569ffe257cbb`. The brief is commit `0a4351a`. One agent owns simulation, playtesting and integration. Three contributors are building new castle, diver and boss assets in parallel.
* 13:50 UTC. The first run failed strict checking on a missing field in the level type. The next failed the rule guard on a top-level expression for π. After correcting both, the shore input produced three hits on the diver by tick 560. The title test held its initial state for 90 ticks. Neither test establishes a playable build.

[First rules test and timings](FIRST.md) record the first complete controller replays, the save test and what failed.

The [prompt](BRIEF.md) is the source of the acceptance criteria. Separate runs of the generator reproduce this game's files. Only an independent implementation from an empty project counts as another attempt at the prompt.
