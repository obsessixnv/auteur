# Hedge Bets

Both neighbours start with nine seeds. Poppy (P1) taps **A S D F** for 0, 1, 2, 3. Iris (P2) taps **H J K L** for the same bids, on the shared keyboard or the second player stream. Cover your keys on a shared keyboard. The screen shows only SEALED until both commit. Both pay, the high bidder plants the gold plot, and a tie leaves wild leaves. Unaffordable bids disappear. Empty trays automatically bid zero.

Only shared edges join flowers. The centre opens last. P1 must finish with a strictly larger patch. Press **R** or click **AGAIN** for a rematch.

## Reproduce from this room

The helper starts a separate `../server` stdio MCP session per command from `game/`. It initializes, calls the tools in order, and closes stdin.

```sh
cd game
python3 -B ../trial.py win.log step:480 status
python3 -B ../trial.py lose.log step:480 status
```

- **Win** at tick 438. Three red poppies join around the centre against four isolated blue corners. Best patches 3–1, `outcome won 3`.
- **Loss** at tick 421. Iris joins a blue cross while Poppy holds only corners. Best patches 1–5, `outcome lost 1`.

To see those first result frames replace `step:480` with `step:437 film:1` or `step:420 film:1` respectively. I also checked the opening, sealed bids, spending limits, an all-wild loss and rematch.

## Authoring notes

I shortened the tie caption to clear a leaf and adjusted the key masks to keep shadows off the instructions. Single-frame films reported warmup over budget. The guide covered the APIs I needed. One useful caveat for hidden bids is that operator status and input logs expose them. Secrecy applies to the play screen.
