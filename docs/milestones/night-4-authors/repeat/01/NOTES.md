# Wicklight

Fly with arrows or WASD. The first movement starts a nine-second flame. Glide above the first peak, dive under the hanging rock and ride the updraft to the last firefly. Cyan arrows show the gusts. The copper frame must clear every coral rim. Press R or Enter to restart, or click the end banner.

## Cold runs

From this room, each Python command starts a separate `../server LOG` in `game/` and sends MCP tool calls over stdio. Counts are ticks at 60 Hz.

```sh
cd game
python3 -B ../probe.py win.log step:229 step:1 status step:70
python3 -B ../probe.py lose.log step:28 step:1 status step:271
python3 -B ../probe.py cycle.log step:539 step:1 status step:10 step:260 step:6 status
```

- Tick 230 gave `won 3`. All three fireflies disappeared in sparks. The counter showed 3/3 with 6S left and the banner read “3 SAFE! PLAY AGAIN”.
- Tick 29 gave `lost 0`. Holding Right hit the first slope, snuffed the lantern and showed “ROCK HIT! TRY AGAIN”.
- A short tap of Up gave `lost 0` and “FLAME OUT! TRY AGAIN” at tick 540. The same run tested a keyboard restart, a win and a click to reset to 0/3 and 9S.

To inspect the route use `python3 -B ../probe.py win.log film:1 step:50 film:1 step:100 film:1 step:100 film:1`. I enlarged the wind arrows after checking the frames. One-frame films reported warmup over budget as described in the guide. The guide covered the APIs I needed. The MCP session tested recorded actions and rendered frames, without a keyboard window.
