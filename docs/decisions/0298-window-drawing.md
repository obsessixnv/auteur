# 0298 · Overlap native window drawing and input

20 December 2026. Extends [the pinned single-threaded kernel](0001-kernel-setup.md).

On native play windows the simulation, input, script runtime, audio control and
extraction stay with the window owner. A dedicated thread runs the extracted
Bevy render sub-app. Keep exactly one such app. The next extraction waits
for it to return. Waiting uses blocking channels. The simulation still advances
from the same clock, with the same opening hold and catch-up rules.

A window may have one submitted picture outstanding when the next input
is sampled. This can add a frame of display latency. We record submission
intervals and skipped poses. Neither measures input-to-photon latency.
Offline stills, movies, verification and the headless kernel have no such
worker. If thread creation fails or the app has no renderer, keep the normal
schedule. Leave a configured Bevy pipeline alone.

The plugin moves the renderer after plugin setup. Even on the last picture,
return it before destroying its resources on the owner. Join during shutdown.
A drawing panic reaches the owner on the next extraction or on shutdown.
Do not start a second unwind if the owner is already unwinding.

Bevy 0.20.1's usual pipeline calls a scoped task while awaiting the renderer.
With the pinned single-threaded task pool, a test window kept its owner at
99% of one core. An equivalent run using blocking channels measured 52%.
Keep the existing Bevy features and the kernel schedule.

## Evidence

Run `cargo test --release --locked -p render --lib` for ownership, shutdown,
failure propagation and the no-renderer path. Run
`cargo test --release --locked -p cli --test play` with a display. On Linux
all 159 library tests and all seven window cases ran, including level
transitions and two connected players.

A separate KWin display on a Linux RTX 3060 played the same 734-tick gate
recording at 1280 × 720 with sound and gamepads off. Each run reproduced all
735 state hashes. The table shows play intervals in milliseconds. Concurrent
builds and rendering varied across runs.

| Render schedule | Mean | p95 | Longest | Skipped poses |
| --- | ---: | ---: | ---: | ---: |
| Sequential | 21.154 | 28.220 | 51.432 | 153 |
| Sequential | 22.861 | 28.168 | 45.734 | 198 |
| Overlapped, busier run | 20.508 | 35.617 | 62.084 | 146 |
| Overlapped, quieter run | 16.714 | 19.101 | 85.936 | 1 |

The longest play interval in each run began at tick zero. In the last run,
launch to ready still took 21.6 seconds with local assets. First interaction,
cold startup, frame time under contention and latency on other drivers all
need separate measurement. The test makes no claim of sustained 60 fps.
