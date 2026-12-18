# 0251 · Separate gameplay intervals from synchronous image reads

Provisional, chosen unattended on 18 December 2026.

The [high-detail programme](../action-engine.md) needs the median, 95th and 99th percentiles and a tick to revisit. Preserve the existing reports and append one line to each measured path. Use nearest rank, in duration order, with no interpolation. The first occurrence wins a tie for slowest. Nothing sampled enters the game.

- `eng play … --pacing summary` emits `pacing gameplay` for the gameplay intervals among the most recent 3,600 active intervals. Each interval starts at the submission of the indicated pose. Omit held startup poses and never bridge a pause, even if the tick remains fixed. Keep repeated poses and skipped poses during play. The existing whole-run worst figure retains an earlier stall after the window rolls over. Omit the distribution entirely until one interval qualifies.
- `eng profile … --frames N` emits `readback` for the actual N draws after warmup. The tick identifies the requested picture. This path includes pose extraction, submission, synchronous transfer and unpacking. The play submissions instead include the game's work and waiting for the window. Neither reports scanout or GPU execution in isolation. Encoding a video is a separate operation.

## Early court trial

One run per setting at 1920 × 1080 on the development RTX 3060, driver 610.57.04, Vulkan. The original 620-tick study includes both armoured actors, moving weapons, lamps, a light grid and screen reflections. The isolated virtual display was 60 Hz with audio and controller polling disabled. The control was one stationary floor and a camera under the same display. Times in milliseconds.

| Path | Samples | p50 | p95 | p99 | Worst | Slow tick |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Court, PBR window | 624 | 16.811 | 19.697 | 21.387 | 39.752 | 0 |
| Court, balanced window | 623 | 16.667 | 18.918 | 20.565 | 26.902 | 0 |
| Floor, PBR window | 622 | 16.714 | 18.412 | 18.956 | 19.770 | 28 |
| Floor, balanced window | 623 | 16.650 | 18.467 | 19.088 | 19.593 | 171 |
| Court, PBR draw and read | 620 | 14.498 | 20.531 | 25.316 | 40.834 | 195 |
| Court, balanced draw and read | 620 | 10.790 | 13.599 | 14.524 | 18.709 | 558 |

The PBR window took 11.93 seconds through first submission after preparation. Balanced took 4.28 seconds. Peak process RSS was 895,184 and 891,824 KiB respectively. Once-per-second process framebuffer samples in `nvidia-smi pmon -s m` peaked at 653 and 651 MiB. Short memory spikes can escape this sampling. Shader caches and concurrent work can affect these figures. Both window runs arrived at state `c2deed50e7728164`. Both exceeded the 16.7 ms p95 target, as did the floor control. Do not subtract one percentile from another. Inspect display scheduling and scene cost separately. These short trials do not cover the planned minute on the connected route.

```sh
cargo test --locked --release -p cli --bin eng --test profile
eng play scene.world --levels game.levels --rules rules --keys play.keys --inputs drill.log --for 620 --pacing summary --size 1920x1080 --render pbr
eng profile scene.world --rules rules --inputs drill.log --ticks 620 --frames 620 --size 1920x1080 --render pbr
```

Unit checks use a synthetic 100-sample distribution, exact ties, a pause interleaved with startup, repeats, a skipped pose and a full rollover. The earlier summary assertions remain in place.
