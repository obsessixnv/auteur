# 0082. Losing a guest between its input and its receipt

**provisional, chosen unattended**

A timed test that requires no crash must fail if a guest dies.
The [soak](../milestones/night-4-soak/README.md) keeps this behaviour.
Its 90 planned cuts happened between steps. They do not prove the
host can recover during a step.

Give a lobby using [vacant seats](0077-vacant-seats.md) an optional
[read](../../crates/net/src/host/seats.rs) that recognises a stream
ending. Require the exact socket that owns the seat. A caller waits
for a step receipt before advancing. An empty list means keep waiting.
A closed stream, including EOF halfway through a frame, resets that
seat and returns `None`. Discard every unspent control. Reject malformed
frames and an old socket presented after replacement. Fixed lobbies
keep their existing strict read and write paths.

In the [regression](../../crates/net/tests/rejoin.rs) player 4 sends two
extra samples, then exits the process before the third step's receipt.
The host discovers this while reading, advances with three players and
admits a new driver for the same body. All four clients confirm the
host's hash. This exercises the read path. A failure writing a request
still has to be handled by the socket owner. The two-second timeout in
the measured soak still applies.

Undo by removing `poll_local_seat` and its transport helpers. A caller
can still use `disconnect_local` after detecting a broken link itself.

The original test opened the connection and immediately unwrapped the
nonblocking listener. [macOS CI](https://github.com/obsessixnv/auteur/actions/runs/49095564068/job/151021663878)
saw no pending guest yet. Check the empty listener explicitly before
connecting, then poll for readiness. Connection setup and all reads of
one packet now share the original two-second deadline. Keep every cut,
the complete receipt, EOF and all malformed packets in the check.
