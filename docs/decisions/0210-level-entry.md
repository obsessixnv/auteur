# 0210. Bound the work on a live change of level

Provisional, chosen unattended. Extends [live uploads](0201-live-uploads.md), [panel reuse](0202-panel-reuse.md) and [window preparation](0209-window-shaders.md).

## Observation

The first full window run of [Shroudtide](https://github.com/obsessixnv/auteur/tree/bdbac97/games/shroudtide) showed three different costs when the diver changed districts. Releasing a long visit occupied the simulation thread. A replacement screen atlas entered the foreground upload path. Entering a dry district after two reflective scenes requested eight more pipelines. Some requests waited for the first attack in that district.

## Decision

* On leaving a level in a live window, [move its recorded history](../../crates/kernel/src/sim.rs) into a snapshot without cloning it. Destroy the simulation app on its owner thread. The [campaign](../../crates/cli/src/levels.rs) can release one history with at least 16,384 edits on a worker. Fall back to synchronous release for a short history, a busy worker or a failed spawn. Join before shutdown. The worker receives no world or progress handle.
* Include large upcoming interface sheets in the [existing upload queue](../../crates/render/src/surfaces/prefilter/stream.rs). Keep the 256 job, 128 MiB staged data and 512 KiB per frame limits. Panel textures have one sRGB level with linear sampling. Reuse requires the same role, dimensions and pixels. A missing or partially uploaded sheet takes the foreground path immediately.
* When the loaded campaign includes both dry and reflective views, [request](../../crates/render/src/play/warmup.rs) both camera variants for the opening rigid mesh layouts. Include blended surfaces for this case. Reflections also require depth when ambient occlusion is off. Reuse the view-independent shadow passes. Leave a uniform campaign and the comparison renderer on their existing paths. A later scene can still introduce different layouts, lights or effects.
* Keep frame observations bounded. The window can report both intervals around the first submission of each new level. The tick on screen may be later than the entry tick. Break the series on a pause and keep the latest 32 visible changes.

## Reproduction

Use the original generated game and its unmodified Sever input on each binary. Use a release build, PBR at 1280 × 720, a 120 Hz private display and audio disabled. From that generated project run the following command with the path to the engine in `AUTEUR_ENGINE`.

```sh
"$AUTEUR_ENGINE" play scene.world --levels game.levels --rules rules \
  --keys play.keys --render pbr --size 1280x720 --audio off --pacing summary \
  --inputs takes/sever.log --for 24366 --hashes ../sever.states
```

The first pair used a private phase probe on the engine with the opening fix, then on the three changes together. The table gives milliseconds between submissions immediately **after** the first pose in each district. The numbers cover work on the new frame and the next call into the game. They cannot establish the contribution of any one change.

| Entry tick | Previous | Revised |
| ---: | ---: | ---: |
| 5,732 | 119.926 | 57.169 |
| 12,626 | 1,293.939 | 75.152 |
| 19,750 | 124.041 | 53.741 |

Both runs matched the original 24,367 states and ended at `4859c98b1aa36220`. The revised opening held for 13.42 s on that first run. A second probe confirmed all three sheets were ready before entry. It measured 10–21 ms to construct rigid models and 11–16 ms to write mesh data on those three changes. All transitions still exceed the 16.67 ms frame budget.

The private probe wrote a timestamp on every phase of every frame. On a busy SSD this blocked the game thread in filesystem writeback for long periods, including intervals over a second. Avoid using those whole-run outliers as a benchmark. The public pacing summary keeps its counters in memory and prints after play.

Repeating the revised run with the diagnostic log on a memory filesystem gave **64.837, 71.921 and 65.353 ms** after the three entries. The second was the worst interval of the run. Of 44,013 gameplay intervals, 196 exceeded 16.67 ms and 15 poses were skipped. The opening took 2.903 s with a warm driver cache. All 24,367 states matched again. These measurements cover the window's submissions on one Linux machine. Display scanout, sound and a cold driver cache all need separate checks.

Run `cargo test --release --locked --workspace --lib --test capture --bin eng -- --nocapture` for the kernel, campaign, upload queue, camera keys and bounded observations.
