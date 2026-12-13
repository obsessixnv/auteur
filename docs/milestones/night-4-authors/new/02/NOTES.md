# Last Stone

Get one gold stone closer to the centre than blue after three throws. The dotted line previews the start of the curve. Stones can bump each other and rebound off the rails. Distances display in rounded centimetres. The game compares exact distances after all four stones stop. Blue keeps a tie.

W/S or Up/Down aim. A/D or Left/Right adjust power. Tap for one step or hold to repeat. C reverses curl. Space or Enter throws when ready. Press R or click Play Again after a match.

## Reproduce

Run these commands from this room. Each opens a fresh stdio MCP session with `../server` in `game/`. The two film frames show the first result and its next frame.

```sh
python3 -B probe.py win.log step:512 status film:2 status step:186 status
python3 -B probe.py lose.log step:632 status film:2 status step:66 status
```

- At tick 513, two impacts have moved blue away. YOU WIN! Gold 54 cm, blue 113 cm. The report is `won 59`.
- At tick 633, the last stone has stopped wide. RIVAL WINS. Gold 205 cm, blue 66 cm. The report is `lost -139`.

Both outcomes persisted through tick 700. A separate replay test used R after the win and reproduced the loss. MCP exercised the recorded actions. The live keyboard window was outside this test.

## Authoring

The guide covered the required interfaces. The main obstacle was keeping four stones moving and stopping together. The rule integrates planar disc motion twice per tick and moves each stone's visible parts together. Short films exceeded the 40 ms budget during renderer startup. A 90-frame opening film averaged 26.2 ms per frame.

The original mesh, recipe and WAV files under `game/` are required for play. `art.py` is their source and also writes the world.
