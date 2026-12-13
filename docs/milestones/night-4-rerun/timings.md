# Night 3 timing observations

Each cell reports the lowest of three simulation rates, median rate, mean frame time and frame p95. Rates use ticks/s and times use ms. A dash means no value was published or the matching fixture belongs to a different revision. Each profile includes three simulation runs, one instrumented run and one with 60 frame samples at 640×360. Clocks, scheduling and first draws can vary. State hashes and tolerances are checked independently.

## Item 9 uses the original keyboard menu

| Case | Night 3 | Rebuilt 4657f2a | Rebuilt f06d633 with old fixtures | Final hash |
| --- | --- | --- | --- | --- |
| chaos | 2229.9 / 2250.8 / 2.400 / 2.594 | 2119.5 / 2155.6 / 2.412 / 2.625 | 877.9 / 956.6 / 4.038 / 4.563 | bde7fe51b1c2f508 |
| sway | 1563.7 / 1582.9 / 2.449 / 2.639 | 1495.3 / 1592.2 / 2.453 / 2.606 | 586.1 / 607.3 / 4.263 / 4.779 | 04748f2a358604e1 |
| handle | 15462.9 / 16215.0 / 2.195 / 2.286 | 17741.1 / 17814.3 / 2.215 / 2.331 | 8198.1 / 8580.4 / 5.317 / 10.133 | c3b6cbe851fc5ec9 |
| reach | 13095.5 / 18195.0 / 2.189 / 2.310 | 16303.8 / 18311.4 / 2.316 / 2.863 | 5174.7 / 7295.4 / 5.221 / 8.090 | 2a248c84bdf64cdc |
| peers | 12245.2 / 12674.2 / 2.271 / 2.402 | 10477.5 / 11872.7 / 2.217 / 2.362 | 6458.7 / 6555.4 / 6.607 / 14.624 | a4c71165544ff884 |
| local | 5985.1 / 6364.5 / 2.334 / 2.464 | 5950.3 / 8161.8 / 2.369 / 2.512 | 3373.8 / 4593.5 / 4.313 / 5.077 | eacaa3baea4d22c1 |
| models | 19034.0 / 19406.8 / 2.159 / 2.268 | 18120.6 / 18641.2 / 2.250 / 2.331 | 7133.1 / 7348.5 / 5.312 / 6.438 | 788ed4584b361072 |
| chimes | 7181.0 / 7231.6 / 2.244 / 2.357 | 8183.6 / 9871.6 / 2.293 / 2.400 | 2252.3 / 4212.3 / 4.247 / 4.883 | 8a24d43852a547b9 |
| chase | 5206.9 / 5554.7 / 2.311 / 2.411 | 4365.7 / 4632.3 / 2.368 / 2.564 | 2105.0 / 2684.9 / 4.486 / 4.911 | b5bc6f291a08ced5 |
| grid | 5409.8 / 6272.1 / 2.399 / 2.668 | 5187.5 / 6309.5 / 2.331 / 2.569 | 2863.4 / 4284.4 / 4.184 / 5.045 | e0a439fd765f2370 |
| topple | 4227.6 / 5133.8 / 2.293 / 2.384 | 4193.2 / 4281.8 / 2.320 / 2.483 | 1259.3 / 1826.3 / 3.668 / 4.115 | 108ea1b9793880f0 |
| menu | 4421.2 / 4445.9 / 2.290 / 2.471 | 4368.2 / 4864.8 / 2.289 / 2.421 | 2763.8 / 3895.9 / 4.265 / 4.813 | 9f9999b5891bf942 |
| skywire | 2879.4 / 3308.4 / 2.514 / 2.751 | 2857.9 / 3180.3 / 2.510 / 2.739 | 1328.7 / 1460.8 / 3.552 / 4.160 | d6cbbff39755427d |

- Recorded averaged the following over 7,700 ticks. rules 59.495 us/tick, relax_velocities 18.830 us/tick, solve_constraints 9.272 us/tick.
- Rebuilt historical engine averaged the following over 7,700 ticks. rules 63.773 us/tick, relax_velocities 19.708 us/tick, solve_constraints 9.642 us/tick.
- Rebuilt final engine averaged the following over 7,700 ticks. rules 187.592 us/tick, relax_velocities 35.130 us/tick, update_contacts 26.928 us/tick.

## Items 10, 14, 15, 17 and 18, using final assets

| Item | Case | Night 3 | Rebuilt f06d633 | Final hash |
| --- | --- | --- | --- | --- |
| 10 | stand | — / 4598.0 / 2.218 / 2.278 | 3657.7 / 3799.1 / 2.973 / 3.330 | 563c927f1f21bc6a |
| 14 | menu | 3721.3 / 5276.3 / 7.075 / 2.741 | 3579.1 / 3907.3 / 9.890 / 3.958 | 9d4b4939f74fe262 |
| 15 | hoist | 3895.8 / 4917.3 / 6.844 / 2.475 | 2539.7 / 2982.4 / 14.751 / 4.643 | 82e10191212dfc3e |
| 15 | crossfade | 3351.9 / 4343.0 / 7.068 / 2.639 | 2259.7 / 2435.9 / 15.268 / 4.905 | 1f24839d93c3bc6a |
| 15 | echo | 5246.6 / 5266.7 / 6.895 / 2.547 | 3243.9 / 3946.0 / 12.392 / 4.691 | 7ef0d59db15419fc |
| 15 | sift | 1475.5 / 1535.2 / 7.237 / 3.172 | 586.2 / 776.0 / 12.224 / 6.282 | 14f55939cf3453de |
| 17 | walk | 2786.0 / 2931.2 / 2.335 / 2.455 | 1244.3 / 1366.6 / 3.858 / 4.408 | 3cd9f7a8a6f7cda9 |
| 18 | recipes | — / 18130.2 / 2.299 / 2.415 | 14677.9 / 14997.9 / 3.098 / 3.762 | 5f22ba21db9abcc1 |

Across 1,460 ticks the four games kept the same three slowest systems. The measured values were rules 280.824 us/tick, integrate_velocities 61.531 us/tick, update 43.988 us/tick.

## Item 12, 600 ticks per size

| Bodies | Night 3 | Concurrent builds | Builds paused | Serial cost in ms with builds paused |
| --- | --- | --- | --- | --- |
| 500 | 1019.7 / 1057.0 / 2.828 / 2.911 | 582.5 / 667.3 / 5.059 / 5.952 | 959.5 / 980.3 / 2.835 / 2.941 | 3.855 |
| 2000 | 270.7 / 272.9 / 4.811 / 5.019 | 125.6 / 125.8 / 7.223 / 8.913 | 261.0 / 262.0 / 4.836 / 5.207 | 8.653 |
| 5000 | 106.1 / 106.4 / 13.119 / 16.338 | 51.5 / 57.6 / 23.852 / 27.004 | 103.3 / 103.5 / 13.771 / 16.645 | 23.433 |

Serial cost is one tick at the median rate plus mean frame time. At 5,000 bodies the concurrent run missed 60 ticks/s. All three sizes sustained 60 ticks/s in the quiet run. At 5,000 the serial cost still exceeds 16.67 ms.

## Item 6 historical MCP film responses

These values are means per frame in ms. The two one-frame previews already exceeded the 40 ms mean budget in the recorded engine responses. For the last three sessions the loaded replay crossed that threshold while keeping the recorded image bytes.

| Session | Frames | Night 3 | Historical under load | Historical repeat | Final revision |
| --- | --- | --- | --- | --- | --- |
| 2 | 1 | 710.8 | 2239.3 | 1132.8 | 1320.9 |
| 3 | 1 | 685.5 | 1876.0 | 1217.6 | 1262.9 |
| 5 | 72 | 16.9 | 34.8 | 23.7 | 25.2 |
| 30 | 60 | 30.6 | 53.0 | 28.0 | 26.4 |
| 31 | 60 | 19.8 | 65.7 | 32.8 | 25.8 |
| 32 | 60 | 19.5 | 46.1 | 26.2 | 28.5 |

## Full films and sound

| Item | View | Frames | Night 3 mean | Mean | Worst | 40 ms mean budget |
| --- | --- | --- | --- | --- | --- | --- |
| 7 | models | 61 | 22.4 | 41.2 | 1832.4 | OVER BUDGET |
| 8 | sound | 91 | — | 26.0 | 1450.6 | within budget |
| 10 | stand | 601 | 9.7 | 17.5 | 1309.0 | within budget |
| 14 | menu | 151 | — | 22.9 | 1130.8 | within budget |
| 16 | topple | 300 | 9.7 | 19.7 | 1688.2 | within budget |
| 18 | recipes | 181 | — | 18.2 | 1489.1 | within budget |
| 15 | hoist | 301 | — | 17.7 | 1241.6 | within budget |
| 15 | crossfade | 233 | — | 23.7 | 1863.9 | within budget |
| 15 | sift | 481 | — | 18.9 | 1300.9 | within budget |
| 17 | walk | 1261 | — | 16.0 | 1263.1 | within budget |
| 17 | feet | 1261 | — | 11.6 | 993.7 | within budget |
| 7 | models repeat | 61 | 22.4 | 33.3 | 1380.0 | within budget |

The 421-frame Echo demo mixes 16 cues outside the engine and suppresses per-frame timing. [The movie](logs/compare-films.log) matched the original bytes. The two Hoist windows used distinct arrival times, and [the recordings](logs/play-replays.log) replayed to their own scores and hashes.

## Builds and rule changes

At c294030 the worst of four M2 measurements was 12.112 ms and M3 took 301.441 ms. Their recorded worst times were 7.314 and 201.468 ms. At f06d633 the two values were 9.966 and 307.323 ms. Each stayed under one second. The explicit 250 ms rule timeout fired and rolled back.

At 2a90592 the cached Linux release took 1m 17s against the report’s 5m 21s. The 36 test executables took 5m 09s against 57.48s and Clippy took 9.96s against 8.98s. A final-revision store check took 1.92s against the original 29.67s. Those commands reused different amounts of the local cache.

The [profile logs](logs/) retain the full system times and distributions. [The film runs](logs/films.log) retain each command and frame count. [The unchanged model repeat](logs/models-repeat.log) came in under budget.
