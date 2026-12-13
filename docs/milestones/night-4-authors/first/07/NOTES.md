# Chimney Chase

The mint scarf is yours. Reach the flagged chimney at 24 before the red scarf. The rival gains three each turn and wins ties. Waiting costs nothing.

Tap **D** or **Right** to sprint for the displayed distance, spending one energy. **Next** previews the following turn's sprint. Tap **A** or **Left** to move one and recover one energy, up to two. You can also click the buttons. A sprint at zero energy leaves the turn open.

## Reproduce

From this room each command opens a fresh stdio MCP session with `../server <log>` in `game/`. The logs tap one key every 30 ticks. Allow 15 ticks for the final jump to land.

```sh
python3 -B preview.py win.log step=195 status
python3 -B preview.py lose.log step=225 status
```

- **D A D D A D A** wins 24–21 on turn 7. The mint cat lands on the upper chimney and the banner reads “WON! THE LAST CHIMNEY IS YOURS”. MCP reports `outcome won 24`.
- **D D A D A A D D** loses 23–24 on turn 8. The rival perches on the lower chimney and the banner reads “LOST! RIVAL TOOK THE CHIMNEY”. MCP reports `outcome lost 23`.

Append `film=1` to see the next frame. Both outcomes stayed fixed for another 90 ticks. I also checked mouse clicks, held keys, a blocked sprint, idle turns and a tied finish.

## Authoring notes

The original recovery text clipped. The guide specifies button bounds but gives no font width or clipping rule. I shortened the text and checked the 640 × 360 pictures. Single-frame films exceeded the 40 ms budget during warmup as the guide warns.
