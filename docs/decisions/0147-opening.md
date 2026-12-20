# 0147 · Start local play after the window can draw the scene

Provisional, chosen unattended.

On Breakwater’s clean drive the 60 Hz simulation reproduced every state. The window still missed the opening swing and the first burst of dust. [The previous clock](0144-window-pacing.md) waited one update. On this scene Bevy still had work queued after three draws.

## What changed

The render app checks its pipeline queue after drawing. Two successive clear draws within 1.5 simulation ticks release the local clock. The extra settling wait ends at the next pair of clear draws after 400 ms. A separate cap releases the clock after 16 window updates even if the render pass never reports back. Later shader requests cannot pause the game. The socket host continues to run its own clock.

On the first hit at picture 168 the renderer requested the transparent particle pipeline for the first time. While the window prepares a scene with soft particles, it submits a triangle with three coincident vertices and zero alpha through that material. The triangle covers no pixels, casts no shadow and disappears when preparation ends. An existing burst takes precedence. The simulation, recorded effects and offscreen films never receive a dummy burst.

The local clock shows the first step once before counting normal elapsed time. This keeps first-step work from causing an immediate catch-up. At display rates near 60 Hz, a small variation in update time can turn two single steps into a double step and a repeat. When exactly two ticks are owed, the second is less than a quarter tick late and the last update was less than 1.5 ticks ago, the window presents the first pose and carries the second tick forward. This can add a frame of delay. The clock never grants a tick early. Slower updates retain the five-tick catch-up cap. Pausing for a note still resets the time origin.

## Inspect a run

Generate [Breakwater](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/README.md#play), then run the same take with both presets.

```sh
./auteur demo projects/breakwater --case clean --size 1920x1080 --render pbr --audio off --pacing
./auteur demo projects/breakwater --case clean --size 1920x1080 --render balanced --audio off --pacing
```

The rolling line still includes setup. The second line sums the measured opening intervals and retains the worst gameplay interval over the entire run. The two tick numbers are global even across a level change. The [agent guide](../../authoring/AGENT.md#measure-the-window) describes pauses, repeated ticks and the difference between window updates and display timing.

## What the experiment isolated

With the same five opening updates in each trial, compare the first impact with and without preparing the transparent material. The four pairs used 1920 × 1080, 60 and 120 Hz, balanced and full PBR, an RTX 3060 on Vulkan and headless Gamescope. Audio was off. We inspected every update ending at pictures 168 through 179. The worst interval per run fell from 95–104 ms to 17–19 ms. The four controls missed 5, 4, 6 and 4 intermediate poses in that range. The four prepared windows missed none. Each run reproduced all 331 recorded states.

## Release comparison

Linux release binaries with SHA-256 prefixes `38b8ad56520c` and `f196b2bab92f` ran the clean take for 750 ticks. The target was zero missing poses and all 751 state hashes equal to the packaged recording. The separate interval target was 16.67 ms at the 95th percentile. We used the same GPU, resolution, headless display and audio settings as above. Each binary got a separate rehearsal. We ran the earlier build first in round one, then reversed the order.

| Refresh rate | Mode | Earlier skipped | Revised skipped | Earlier p95 (ms) | Revised p95 (ms) |
| --- | --- | ---: | ---: | ---: | ---: |
| 60 Hz | Full PBR | 20, 19 | 0, 0 | 19.31, 19.20 | 18.78, 18.76 |
| 60 Hz | Balanced | 17, 18 | 0, 0 | 19.04, 19.30 | 18.53, 19.15 |
| 120 Hz | Full PBR | 18, 19 | 0, 0 | 14.79, 14.87 | 15.17, 15.24 |
| 120 Hz | Balanced | 17, 18 | 0, 0 | 14.53, 14.46 | 14.88, 14.39 |

Every hash matched. All eight revised runs met the pose target. Both versions missed the interval target at 60 Hz. At 120 Hz the window can submit a repeated pose between simulation steps. These timings do not establish monitor latency or a faster GPU. The revised opening took 1.14–1.21 s from the first observed pose on the warm cache. The worst gameplay interval ranged from 20.74 to 31.38 ms.

In a separate 120 Hz balanced trial with a new driver cache for each build, the earlier game missed 23 poses and the revision missed zero. The revised opening took 4.60 s. Earlier experiments with a fixed delay still missed poses on cold launches. The result can vary with driver and load. A 30 Hz display cannot present every 60 Hz pose.
