# Pier Post

Click the port matching the dots on the parcel in the gold gate. Cove has one dot, Reef two and Isle three. Keys 1, 2 and 3 are shortcuts. Wait for the next parcel to enter the gate during the 26-tick delivery animation. The first parcel waits for you. After that the timer shortens from 180 to 100 ticks. Finish 12 parcels with fewer than two wrong or late deliveries.

## Cold replays

Run these from this room. Each command launches a fresh `../server` inside `game/` and uses stdio MCP. Both logs contain only pointer input.

```sh
python3 -B replay.py win.log 1111 status
python3 -B replay.py lose.log 289 status
python3 -B replay.py win.log 54 film=1 1055 film=1
python3 -B replay.py lose.log 288 film=1
```

- Win at tick 1111 returned `outcome won 12` and hash `5791cfdae5e3cae5`. The belt emptied and the ticket showed SHIFT WON with a green check and score 12.
- Loss at tick 289 returned `outcome lost 1` and hash `8a8ed4ea6cf319e4`. Two wrong clicks around a correct one lit both red lamps. The ticket showed SHIFT LOST with a red X and score 1.
- Extra pointer tests confirmed one mistake still wins with 11 and two consecutive timeouts after one correct dispatch lose with 1.

## Authoring notes

The guide leaves label occlusion and movement of static pieces implicit. Film confirmed that a nearer panel hides text and that rules can place static parts. This allowed shutters to reveal the score at shift end. Single-frame film previews exceeded the 40 ms draw budget during warmup. I checked the PNGs and MCP outcomes. The desktop keyboard and sound playback were outside this test.
