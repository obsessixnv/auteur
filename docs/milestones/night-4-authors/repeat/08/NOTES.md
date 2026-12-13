# Petal Pipes

Connect the tank to the flower through the brass elbows. Mint leaves block three cells. The first turn starts a 30-second flood. Water advances one connected bend every six ticks. Disconnecting an elbow drains the downstream section. Water must reach the pot before the gauge hits 100%.

Click an elbow to turn it clockwise. Use arrows or WASD to move the orange cursor, Space or E to turn clockwise, Q to turn back and R to reset. The D-pad, south, east and start buttons offer the same controls. Click the result banner to replay.

## Cold runs

From this room, run these commands. Each invocation starts a fresh `../server` over stdio in `game/` and calls the MCP tools named in its arguments.

```sh
cd game
python3 -B ../preview.py win.log step:306 status
python3 -B ../preview.py lose.log step:1830 status
python3 -B ../preview.py win.log step:180 film:126 status
python3 -B ../preview.py pointer.log step:221 status step:13 status
```

- Win at tick 306 gave `outcome won 1524` (remaining ticks). Nine turns filled twelve elbows. The blue route reaches the pot, the bed drains, and the flower opens with sparks. The banner reads IN BLOOM!
- Loss at tick 1830 gave `outcome lost 0`. Five turns left a broken route. Warning notes precede the flower disappearing under bubbling water and the GARDEN FLOODED! banner.
- The 126-frame film reached the same winning hash, `2e95d1475864884e`. The pointer recording also won and the replay click restored 30 seconds, zero turns and the original board.

## Authoring notes

The rising water originally hid the outlet. Moving its collar and channel in front kept the goal visible. Short film previews incurred a large first-frame cost. The 60-frame sample averaged 40.1 ms, and the 126-frame gameplay sample averaged 34.5 ms.

A worked world-to-pointer example would help the guide. For this front-facing camera, the screen scale is 360 divided by twice the camera distance times the tangent of half the vertical field of view. A recorded `pointer_click` must be released the next tick to avoid a second turn. MCP exercised the mapped actions and mouse coordinates. Physical keyboard and controller hardware were outside this test.
