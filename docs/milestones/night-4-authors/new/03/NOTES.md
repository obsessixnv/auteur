# Reef Roll Call

Unscramble the three sea animals in any order. Click the field for each name, type, edit with Backspace, then press Enter or click Guess. Click the clue bar for a free hint. Every nonblank guess counts, including repeats. Solve the last name on or before guess five to win. Click Play Again or press Space after either ending.

## Reproduce

From `game/`, launch each command as a fresh stdio MCP session. After the guide's initialization handshake, call `step` with `{"ticks":480}`, then `status` with `{}`. Close stdin between runs.

| Command | First result | Visible at tick 480 |
| --- | --- | --- |
| `../server win.log` | Tick 351, `won 3` | Crab, turtle and octopus revealed, 1 guess left, YOU WON! |
| `../server lose.log` | Tick 441, `lost 1` | Crab revealed, two question marks, 0 guesses left, YOU LOST! |

I checked both endings with `film` and also tested blank and duplicate entries, clues, a fifth-guess win and replay. The one-frame previews exceeded the 40 ms budget during startup. No captions clipped in these checks.

## Authoring notes

The guide describes field removal but gives no clear-and-refocus example. Each submission gets a fresh field by changing its name. Enter also drops focus, so the prompt reminds players to click before typing again.
