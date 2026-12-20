# 0296 · Prepare the hidden interface before play

20 December 2026. Extends the window's existing bounded warm-up.

A journey can start with an empty screen and reveal both health bars on the first lock. Until then the overlay camera and blend pipeline have had no work. First use can take several frames.

When a window has an atlas and panels but no visible tiles, submit one fully transparent logical pixel while the window holds its initial picture. Use the actual sheet and normal overlay path. Once the opening releases, remove the pixel on the next empty update and keep the sheet for first use. Worlds without panels, headless pictures, visible tiles and live input continue to take their usual paths. Keep the existing timeout and update limit.

The same window also has a large backlog of image levels to build. With at least 48 outstanding images allow up to eight workers, including the caller, capped by available parallelism. Smaller queues still use at most four. Worker counts affect scheduling only. The texture filters and largest-first queue are unchanged.

## Measurements

A local instrumented release build timed the interval between Bevy phase sorting and preparation when the Warden first becomes a target at tick 45. On the RTX 3060 at 1280 × 720, three baseline readings were 320.38, 59.08 and 70.56 ms. With prewarming they were 2.94 and 1.63 ms. These are CPU measurements of part of the render schedule. Building image levels at startup took 3.47–3.86 s with four workers and 2.71–2.99 s with eight in those runs.

Four alternating regular release playbacks under concurrent workloads all matched 735 recorded states. Baseline worst frames took 284 and 127 ms, both at tick 45. With prewarming the worst frames took 164 and 63 ms at ticks 679 and 70. Startup ranged from 25.75 to 36.71 s. Frame times still exceeded budget. Measure steady play under controlled load separately.

```sh
cargo test --release --locked -p render --lib --test panels
```

All 156 library and three GPU panel tests passed. A window lifecycle test checks the absence of an offscreen panel, repeated preparation without additional geometry and the removal and reuse of the sheet on first reveal. Revert the panel preparation and helper together to remove this policy. The worker cap is independent.
