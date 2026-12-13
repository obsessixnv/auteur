# Pine Junction

Send two engines across one bridge to their own platforms. A toggles the gold train’s detour and S toggles blue’s. Each locks as its train passes the yellow blade. Space starts or pauses both trains. At each automatic stop, D selects a platform and Space sends the waiting train. R resets. The bottom buttons work with the mouse.

## Replay

Run from the room. Each client invocation starts a fresh `../server` over stdio in `game/`. The logs use only the mapped keyboard actions. Each film advances one tick.

```sh
cd game
python3 -B ../client.py win.log step=547 step=1 step=51 film=1 status
python3 -B ../client.py lose.log step=162 step=1 step=7 film=1 status step=429 status
```

- Win takes the gold detour and sends blue first, then gold. Tick 548 reports `won 2`. At tick 600 both trains are at matching platforms under “BOTH HOME! 2/2 DELIVERED.”
- Loss leaves both routes short. Tick 163 reports `lost 0`. At tick 171 the engines have collided at the merge, with sparks and a retry message. The loss persists to tick 600.

I also checked the opposite detour, a wrong-platform loss, reset and mouse controls. Static trains need explicit collision tests, so the rule checks oriented chassis at each step. The single-frame films exceeded the 40 ms budget on startup, as the guide anticipates. No blocking guide omissions. The banner reflects the previous tick, so advance one extra tick after a decision to see its new caption.
