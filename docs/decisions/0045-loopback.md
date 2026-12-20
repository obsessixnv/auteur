# 0045. Local seats and final frame acknowledgements

**provisional, chosen unattended**

Keep the loopback transport from [night 3](../milestones/night-3-report.md).
`eng host --players N` counts the host and one to three guests in
connection order. Two players remains the default. The port is the only
network option. Every connection goes to 127.0.0.1.

The host grants each guest a window of three numbered inputs. A fast
guest cannot run ahead of that window. A slow guest cannot lose the
first press. The host steps only when it has each player's next input.
The kernel still reads no wall clock. An eight-second stall after
admission or missing acknowledgement ends with an error. This choice
favours complete input over speed if another window stalls. The lossy
simulator retains its own input queue.

The host records a named `session_players` control for player one on
tick zero so a replay can reproduce the linked menu. The prototypes
lock the crew size and disable shared keyboard aliases in that mode.
Each guest sends local player-one inputs and the host assigns the seat.
Guest controllers default to distinct devices 0 through 2 by seat.

After the final state arrives each guest hashes its own displayed poses,
velocities, named values, controls and outcome. It sends its tick and
hash after handing that frame to its window. The host succeeds only
after every guest agrees. The end marker supplies no hash to echo.
Only the host plays audio on the shared machine.

[The window test](../../fixtures/local_party.py) compares host recordings
with the four source streams and reruns the recording headlessly. It also
hands the full shared keyboard to the host with three silent guests.
[The socket test](../../crates/net/tests/local.rs) runs in CI with no
display, delaying one seat and trying a false player number.

Undo by restoring the two-window adapter and loopback admission from
`8053156` and dropping the linked menu branch.
