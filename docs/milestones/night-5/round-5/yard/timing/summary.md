## Yard PBR at 1280x720

Each run times 600 consecutive frames. Setup includes settled tick zero. Every state matched the headless replay and film. All 601 RGBA digests per run matched the decoded PNGs.

Step averages input lookup, timeline actions, rules and physics. Draw averages camera placement, rendering and synchronous readback. Checks include both hashes and buffer recycling. Whole-frame times include all three stages. Times are in milliseconds. Tick identifies the slowest frame. Late frames took over 1/60 s. PNG and movie encoding happen separately.

| Run | Setup | Step | Draw | Checks | Mean | p95 | Max | Tick | FPS | Late |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [stylised-1](stylised-1.txt) | 5950.024 | 3.628 | 8.679 | 0.834 | 13.142 | 19.190 | 34.456 | 1 | 76.09 | 77 |
| [semi-realistic-1](semi-realistic-1.txt) | 6355.303 | 3.750 | 8.849 | 0.844 | 13.443 | 20.228 | 45.724 | 6 | 74.39 | 70 |
| [realistic-1](realistic-1.txt) | 7965.620 | 3.501 | 7.344 | 0.811 | 11.655 | 12.731 | 18.648 | 1 | 85.80 | 1 |

Headless state traces · [stylised](stylised-headless.hashes) · [semi-realistic](semi-realistic-headless.hashes) · [realistic](realistic-headless.hashes)
