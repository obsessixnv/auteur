# Chimney Dash

Race the orange cat along the lower row to chimney 18. The purple rival moves only when you do and wins ties. Its badge previews the next move.

- **S** or **Space** sprints three roofs for one energy. On turns 3 and 6 a gust carries you five roofs.
- **R** recovers two energy up to three while advancing one roof. At zero energy, sprinting spends no turn.
- **Enter** races again after either ending. The two buttons and the result banner also accept clicks. Gamepad South, West and Start correspond to sprint, recover and replay.

## Replay checks

From this room run these commands separately. Each starts a cold `../server` process inside `game/`, initializes MCP and calls `step` for 360 ticks followed by `status`.

```sh
python3 -B check.py win.log step:360 status
python3 -B check.py lose.log step:360 status
```

- **S R S S R S** gives `outcome won 18` on turn 6. The orange cat lands on the gold chimney and the banner reads YOU WON! 18 TO 16.
- **S S R S S R S** gives `outcome lost 17` on turn 7. The purple cat reaches the flag first and the banner reads YOU LOST! 17 TO 18.

Append `film:1` to see tick 361. Both endings and a midair gust were checked at 640 × 360. Mouse input, rapid presses, ties and replay were also checked.

## Preview issue

The guide explains first-frame cost. It does not cover the occasional renderer error about failing to settle in 200 frames. A fresh process produced a picture with the same files and inputs. Single-frame previews exceeded the 40 ms budget.
