# Mooncrust Bakery

Move with the arrows or WASD. The mouse picks up the cheese and brings it home by touch. Press R or Space to restart, or click the end banner.

The bread counters and window frames block movement. Hug the inside edge of each counter and cross when the amber beam swings away. Wait on the centre stars between crossings. The mouse's round body counts for detection. Its tail and ears are decorative.

## Cold replays

Run these commands from this room. Each starts a fresh `../server` from `game/` and sends MCP requests over stdio. Both use the same world and rules.

```sh
python3 -B check.py win.log step=447 status step=483 status step=60 status
python3 -B check.py lose.log step=28 status step=61 status
```

- On tick 447 the wedge moves from the plate to the mouse. Tick 930 shows HOME SAFE! with sparks and reports `outcome won 1`. The result persists through tick 990.
- Leaving immediately clips the first beam. Tick 28 shows CAUGHT! and reports `outcome lost 0`. The result persists through tick 89. In another test, skipping the central wait exposed the mouse to the second lamp on tick 289.
- For pictures, run `python3 -B check.py win.log step=929 film=1` or `python3 -B check.py lose.log step=27 film=1`. I checked both endings at 640 × 360 and tested keyboard and click restarts.

## Authoring observations

The first route reached the second lamp too early. Waiting at the stars solved it. I moved the window frames clear of the beams after checking the widest swing. The guide covered the required API. As it warns, single-frame films exceeded the 40 ms budget during startup. I did not measure sustained rendering speed.
