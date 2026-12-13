# Wicklight

Steer with **WASD or the arrows**. Your first direction starts a 15-second flame. Follow the three green lights high, low, then high. The lantern coasts when released. The arrow and bars show the direction and strength of the gust. Keep the lamp's round glass clear of the pale rock edges.

## Reproduce

Run these from this room. Each invocation launches a fresh `../server` inside `game/` and sends MCP requests over stdio. The world and rules stay unchanged.

```sh
cd game
python3 -B ../probe.py win.log step=182 status
python3 -B ../probe.py lose.log step=35 status
python3 -B ../probe.py fade.log step=900 status
```

Append `film=1` for one PNG a tick later. The ending holds.

| Input | Verified result | What you see |
| --- | --- | --- |
| win.log | won 3 at 182 | All three disappear, 12 seconds remain, green LIGHT RESTORED banner |
| lose.log | lost 0 at 35 | Straight right clips the first peak, empty lantern, orange FLAME OUT banner |
| fade.log | lost 0 at 900 | A short tap leaves the lamp drifting until the timer runs out, same orange banner |

The final downdraft pulled the first test flight below the third firefly. Starting the last climb earlier fixed it. The guide leaves static body movement and the status body count unclear. In these runs `place` and `turn` worked on static pieces. The status count stayed at 208 after fireflies vanished, so I checked the score and pictures. I verified the recorded controls through MCP only.
