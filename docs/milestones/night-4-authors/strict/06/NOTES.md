# Clockwork Quartet

Try **D** (drum), **F** (wood blocks), **J** (bell) and **K** (pipes) before starting. Space or a click on the bottom strip starts, pauses, resumes or replays. After two counting beats, tap the matching key as the slot in each note crosses the gold line. Finish 16 notes at 100 BPM and 16 at 150 BPM with fewer than four misses. Each hit scores one. The timing windows are ±10 and ±7 ticks.

## Reproduce

From this room, each command starts a fresh stdio MCP session through `../server`. The numbers select absolute ticks for pictures. The client steps over gaps.

```sh
cd game
python3 -B ../verify.py win.log 1 193 775 843 1201 1202
python3 -B ../verify.py lose.log 1 849 855 921 922
python3 -B ../verify.py practice.log 10-129 193 225 1232 1242 1432
```

- **Win** at tick 1201, `won 32`, hash `f2bc0ddffd58c937`. Four green pads flash with sparks. The banner counts 27 perfect strikes.
- **Loss** at tick 921, `lost 17`, hash `abe7715e743e9e72`. The player stays at the old tempo and trails off. The four lamps and pads turn red and the conductor drops the baton.
- **Practice** exercises all four hammers, pointer start, a wrong key, pause, a 31-hit win, replay, then an unattended loss. All three processes exited cleanly.

## Checks and obstacles

Film exposed a reversed mallet shaft and a late tap that charged an expired note twice. Both are fixed. The red flash now absorbs a late tap in the same lane. One-frame captures exceeded the budget during warmup. The 120-frame clip averaged 29.8 ms per picture. The guide covered the required interfaces. A worked example of judging overlapping timing windows would help. MCP confirmed the sound calls and recorded actions. Physical keyboard and speaker playback were outside this test.
