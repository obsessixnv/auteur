## Yard PBR at 1280x720

Each run times 600 consecutive frames. Setup includes settled tick zero. Every state matched the headless replay and film. All 601 RGBA digests per run matched the decoded PNGs.

Step averages input lookup, timeline actions, rules and physics. Draw averages camera placement, rendering and synchronous readback. Checks include both hashes and buffer recycling. Whole-frame times include all three stages. Times are in milliseconds. Tick identifies the slowest frame. Late frames took over 1/60 s. PNG and movie encoding happen separately.

| Run | Setup | Step | Draw | Checks | Mean | p95 | Max | Tick | FPS | Late |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [stylised-1](stylised-1.txt) | 6915.128 | 4.344 | 10.271 | 0.991 | 15.606 | 21.060 | 37.359 | 1 | 64.08 | 215 |
| [stylised-2](stylised-2.txt) | 6796.789 | 4.512 | 10.895 | 1.004 | 16.411 | 22.323 | 42.257 | 9 | 60.93 | 256 |
| [stylised-3](stylised-3.txt) | 6954.532 | 4.423 | 10.596 | 1.000 | 16.019 | 21.232 | 37.667 | 1 | 62.43 | 243 |
| [semi-realistic-1](semi-realistic-1.txt) | 6371.115 | 3.710 | 8.759 | 0.816 | 13.285 | 19.808 | 43.887 | 8 | 75.27 | 46 |
| [semi-realistic-2](semi-realistic-2.txt) | 6369.122 | 3.741 | 8.667 | 0.835 | 13.243 | 20.198 | 37.589 | 46 | 75.51 | 72 |
| [semi-realistic-3](semi-realistic-3.txt) | 6219.801 | 3.598 | 8.585 | 0.822 | 13.005 | 19.987 | 27.549 | 1 | 76.89 | 58 |
| [realistic-1](realistic-1.txt) | 8769.840 | 4.238 | 9.991 | 0.944 | 15.173 | 24.387 | 48.516 | 1 | 65.91 | 58 |
| [realistic-2](realistic-2.txt) | 8911.660 | 4.598 | 10.618 | 1.032 | 16.248 | 24.231 | 50.083 | 10 | 61.55 | 124 |
| [realistic-3](realistic-3.txt) | 8844.871 | 4.134 | 8.769 | 0.943 | 13.846 | 16.098 | 19.755 | 1 | 72.22 | 14 |

Headless state traces · [stylised](stylised-headless.hashes) · [semi-realistic](semi-realistic-headless.hashes) · [realistic](realistic-headless.hashes)
