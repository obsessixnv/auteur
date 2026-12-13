# Pearl Run

Hold Down or S to leave the boat. Use arrows or WASD to swim, including diagonals. Touch any pearl to take the whole cluster. Bring at least six back between the yellow floats before the 18-second air supply runs out. Each pearl scores one aboard and slows the ascent. Press R to retry.

HOME estimates the fastest return with the current bag. It turns orange at two seconds of slack. The bag turns green at six. New pickups on the way up increase the estimate.

## Reproduce from this room

The client opens a fresh stdio MCP session in `game/` with `../server` and the selected log. Each number is a step count. Film advances one tick.

```sh
python3 -B check.py - film:1 status
python3 -B check.py win.log 932 status
python3 -B check.py lose.log 1080 status
```

For the first ending frames, replace `932 status` with `931 film:1 status` or `1080 status` with `1079 film:1 status`.

Both routes reach the bottom with nine pearls at tick 350. The direct return shows **WON! 9 ABOARD** with 2.5 seconds displayed and reports `won 9`. The detour collects five more and shows **OUT OF AIR!** with 0.7 seconds still needed. It reports `lost 0`. Both captions persist on the following tick. I also checked R restores the full tank and all pearls, then won with just six.

## Rendering notes

The panel shadow initially crossed HOME. Reducing the air meter's distance from the panel cleared it. A useful addition to the guide would be to size hidden signs at their visible depth, since moving a box forward also enlarges it on screen. One-frame previews flagged the documented warmup cost. All inspected frames rendered successfully.
