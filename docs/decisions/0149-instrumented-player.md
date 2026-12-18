# 0149 · Let a test driver react to measurements between moves

Provisional, chosen unattended.

On a winding road the next steering correction depends on what the last one did. Starting a new replay at each correction repeatedly simulates the approach. Reading a rendered picture at every short step also requires a graphics adapter and leaves an image per move. The existing player can now return selected readouts instead.

## Two ways to test

Keep the ordinary `player-mcp` session for a test of what someone can perceive on screen. For an instrumented drive use a separate recording folder and specify the fields the controller needs.

```sh
./auteur player-mcp projects/breakwater /tmp/drive --keyboard --ticks 750 --watch elapsed,hits,body:3
```

The agent calls `observe` once before moving. `hold`, `tap`, `wait` and `click` use the normal controls. `finish` verifies the take and closes it. A response gives the global picture, level, local clock, replay hash, outcome, event, ticks advanced and remaining, and up to 24 selected readings. A dynamic body gives its world position and quaternion. A missing value or body gives null, which can happen when the level changes. One value can describe the previous decision while body positions already include its physics step. The game decides when to write values.

The native player uses `--render state` without a renderer or a window. Both modes use the same keyboard mapping, input recording, campaign, seat takeover, optional audio and pause at level exits. State sampling includes picture zero or the handoff picture and each move boundary. The instrumented mode permits up to one move per tick through the existing 36,000-tick ceiling. Visual trials [default to 120 picture replies](0127-playtest.md#choose-how-often-a-visual-player-can-look).

## What survives

The calling agent receives only its selection plus timing and result information. The local `samples.tsv` contains complete trace rows at the requested pictures, including unselected values. The output also keeps the raw inputs, all state hashes, optional WAV clips, a report marked `instrumented` and a table in `index.html`. Do not treat this as a blind playtest. On `finish` the project tool independently replays the inputs and checks every hash, sampled row, reading and requested sound clip. On `import-playtest` it checks them again and marks the import report. No image observations are added to that case.

## Verify

Run `python3 -B -m unittest authoring.test_telemetry` after building the release engine. With display and Vulkan discovery disabled, a driver held forward, requested eight ticks of reset and stopped at a self exit after one. The final readings were at global pictures 0, 10, 11 and 13 with local pictures 0, 10, 0 and 2. Editing both a reading and its matching row, then recomputing the table digest, still failed on import at picture 10. A handoff at picture 7 with audio reproduced every state through 132 after 125 single-tick controls. The original picture and audio tests remain independent.
