# Reedlight

Click the visible part of a cardinal, kingfisher and goldfinch as they fly out of the reeds. Space also takes a photo at the pointer. The birds return, so you can wait. A miss, a repeat or a shot into the reeds spends one of five exposures. Click the result banner or press R or Enter to replay.

## Reproduce

From this room, each command starts a fresh stdio MCP session in `game/` with `../server` and the named recording.

```sh
python3 -B preview.py win.log step=290 film=1 status step=69 status
python3 -B preview.py lose.log step=290 film=1 status step=69 status
```

The film advances to tick 291. Both results persist through tick 360 with the same game files.

| Recording | Visible result at 291 | Status |
| --- | --- | --- |
| win.log | All three portraits, 2 exposures left, replay banner | `outcome won 3` |
| lose.log | Empty goldfinch slot, 0 exposures left, retry banner | `outcome lost 2` |

The losing route includes a duplicate cardinal, a blocked shot and an open-sky miss. Separate checks confirmed a fifth-exposure win and both replay controls.

## Authoring notes

The guide explains pointer projection but gives no example of matching an irregular foreground silhouette. The rule tests the same blade edges used to draw the bank, then the stalks and bird shapes. The artwork sources in `artwork/` generate those matching edges, local meshes, world and sounds. Narrow sky layers reduced unwanted cloud shadows. Single-frame previews exceeded the budget during warmup. A 90-frame film averaged 29 ms per frame.
