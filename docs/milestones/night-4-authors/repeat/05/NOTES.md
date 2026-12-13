# Star Choir

Press Space or Enter, or click the start strip. Watch the four stones. When REPEAT lights up, tap A S D F from left to right, use 1–4, or click the stones or keycaps. Play at your own pace. Release a key between repeated notes. The starting tick selects the tune. Each of five rounds adds a note, from two to six. One miss replays the round. The second ends the game. Use Space to play again.

## Reproduce

From this room, each Python command starts a fresh `../server` over stdio MCP. Both recordings begin on tick 60. The score counts completed rounds.

```sh
cd game
python3 -B ../probe.py win.log step:1971 status
python3 -B ../probe.py lose.log step:893 status
```

- `won 5` at 1971 ticks. The last echo is A F S D D S. Four stars shine above YOU WON!
- `lost 1` at 893 ticks. A red MISS! appears after tick 522. Round two plays A F S again. The second miss at tick 833 leaves MISS 2/2 and YOU LOST!
- For visible checkpoints, run `python3 -B ../probe.py lose.log step:545 film:1 step:66 film:1 step:279 film:1` for the miss, replay and ending. Each film advances one tick.

## Build notes

The stones use brighter shells and raised stars because materials cannot emit light. Shadows crossed the key labels in early previews, so the keycaps sit closer to the camera. The guide covers depth but gives no shadow clearance for lettering. I checked the 640 × 360 frames and found no other guide gaps. Single-frame films exceeded the 40 ms budget with warmup. I verified sound requests through MCP, which produces silent films.
