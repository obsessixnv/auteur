# Star Echo

Press Space or click Start. Watch the stones flash, then tap A, S, D, F from left to right or click the stones when REPEAT appears. Release a key before repeating it. Five rounds grow from two to six notes. The first mistake replays that round. A second mistake anywhere ends the game. Your score is the number of completed rounds. Start timing selects one of eight melodies.

From this room, each command starts a fresh stdio MCP session in `game/` through the included Python client.

```sh
cd game
python3 -B ../check.py win.log step:1920 status
python3 -B ../check.py lose.log step:420 status
```

- `../server win.log` reported `outcome won 5` at 1,920 ticks, hash `5f2613aee09b07be`. All four stones shine, six gold diamonds fill the row and YOU WON! 5/5 appears.
- `../server lose.log` reported `outcome lost 0` at 420 ticks, hash `defb302639bd1b5d`. MISS 2/2 and YOU LOST! 0/5 remain visible.

For a picture of the first flash, use `python3 -B ../check.py win.log step:60 film:1`. I checked the watch, repeat, retry and end screens, and also tested recovery from one miss with mouse inputs.

The guide lists no emissive material or rule to change surface colour. The flash swaps in a brighter cut of the same gem with a gold halo and four glints. The guide leaves static body movement implicit. MCP confirmed that `place` moves these decorations. One-frame previews include the documented renderer warmup. No blocking errors.
