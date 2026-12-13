# Sunset Slalom

Tip the board with arrows or WASD. Hold Space to level it and brake. Enter restarts the run. The result banner also accepts a click. Aim through amber 1 and cyan 2 from left to right. Green lights and rising chimes mark each pass. The second pass retracts the X cover over the cup. Every edge is open.

## Reproduce

From `game/`, each command starts a separate cold `../server` with that input log. The helper uses the guide's MCP handshake, then calls step, status and film. Film adds one tick after the status check.

```sh
python3 -B ../play.py win.log step:330 status body:10 film:1
python3 -B ../play.py lose.log step:150 status body:10 film:1
```

- Win by holding Right from tick 0 through 279 and adding Up from 84 through 186. Gate sounds occur at 107 and 232. The ball settles in the cup, with `outcome won 280` and a visible 4.7-second result. The score counts elapsed ticks.
- Lose by holding Left for 90 ticks. The marble rolls off the left edge, the drop sounds at 96 and the banner reads FELL OFF. Status shows `outcome lost 0`, with the number of gates cleared.
- A separate retry check went from loss to win to loss using Enter. Keyboard actions were tested through logs and the images through MCP film.

## Authoring notes

The first route braked just short of gate 2. Carrying speed and tilting up a little longer solved it. The guide leaves button text widths and repeat reports unspecified. The first banner clipped, so I shortened its text and checked both final frames. Reporting `playing` after a result allows another round. Static parts accept place and turn, so the deck, posts and cup can tip together while gravity rolls the ball.

`build.py` recreates the board and four WAV cues from the room root. The game files are ready to use.
