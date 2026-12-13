# Glasshouse

Deliver the Pear (2 neck marks, 6 belly) and the Tulip (6 neck, 3 belly) before the second crack.

Hold **A** to heat, then **S** to blow the neck or **D** to blow the belly. Use one tool at a time. Each mark takes 24 ticks of blowing above 30% heat. Reheat as needed. Stop at the gold markers and hold **Space** to cool to zero. Reaching 100% heat or blowing a whole extra mark breaks the piece. **Enter** or the bottom strip shows tips, continues after a delivery or crack, and restarts after either ending.

## Reproduce

From this room, each client starts a fresh `../server` inside `game/` and sends MCP requests over stdio. The two recordings use the same files.

```sh
cd game
python3 -B ../check.py win.log 1321 status 1 status
python3 -B ../check.py lose.log 595 status 1 status
```

- The Pear sells at tick 582. Tick 1321 shows both cooled vases, 2/2 orders and “YOU WON!” with `outcome won 2`.
- Overblowing cracks the neck at tick 252. Overheating the replacement at tick 595 sends shards onto the bench and shows “LOST!” with `outcome lost 0`.
- Both reports persisted on the next tick. To see the finish, use `python3 -B ../check.py win.log 1241 f120 status`. The client prints the server's PNG paths.

## Authoring notes

I moved the blowpipe down and reduced the depth between gauge layers after shadows crossed the numbers. A 54-frame preview averaged 44.8 ms including renderer startup. A 120-frame film averaged 25.4 ms within the 40 ms budget. The guide covered the required operations. A small inline mesh example would help with custom profiles. The included `make.py` generates the world, turned glass models and sound cues from standard Python.
