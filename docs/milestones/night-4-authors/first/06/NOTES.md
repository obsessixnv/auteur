# Tern / 06

Press Enter or click the drop button. Hold A/D or the arrows to lean. Release to level. Space, W or Up burns fuel for up to 175 ticks total. Follow the left marks by holding A, adding Space, then releasing A while continuing to brake.

Fit both skids on the green pad at no more than 13 dm/s down, 6 dm/s sideways and 8 degrees from vertical. The three lights turn green within limits. PAD shows signed displacement from center in decimeters. Press Enter after touchdown for a tip or fuel score. Each new flight starts in a fresh session.

## Replay from this room

Each command starts its own ../server with the recording and sends MCP step, status and film. Status is at tick 300. The picture is tick 301.

```sh
cd game
python3 -B ../probe.py win.log step=300 status film=1
python3 -B ../probe.py lose.log step=300 status film=1
```

- Win showed LANDED 40%, 9 down, 3 drift, 0 degrees and outcome won 40.
- Loss showed HARD HIT, 29 down, 10 drift, 0 degrees and outcome lost 0.
- Extra trials confirmed MISSED PAD, BAD ANGLE, SIDE SLIP and fuel exhaustion.

## Authoring notes

The solver can slow the shoe before a rule sees contact. The rule saves incoming speeds for the following tick. The guide explains contact timing but could mention this consequence for impact tests. Single-frame films warned about warmup as documented. No blocking errors.
