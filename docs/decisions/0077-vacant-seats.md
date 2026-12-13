# 0077. Refill an empty seat on a local socket

**provisional, chosen unattended**

A new link used to get a new player number. A replacement could join
the session yet have no body. A second problem was waiting for input
`world tick + 1` from a client whose first sample is numbered one.

A [host](../../crates/net/src/host/seats.rs) can now opt into
`ready_with_vacancies` on loopback. Keep waiting for the next exact
input of every *occupied* seat. A match with nobody connected returns
false. A normal leave frees the seat. The socket owner can also report
a broken connection with `disconnect_local`. The match can then accept
a fresh local stream for that player via `rejoin_local`. Keep the body
in the same running world. Reset all queues, held actions and delta
history. Debug records number the player's inputs cumulatively across
occupants. Old connections cannot feed the new stream.

The window lobby still uses `local_ready` and treats early departure as
an error. A seat cannot be taken from a connected player. The simulated
link and platform rooms retain their own membership conventions.

The [TCP regression](../../crates/net/tests/rejoin.rs) leaves two queued
inputs behind, advances while a player is missing, replaces the player
twice and checks the actual body, exact ticks, hashes and replay.

Undo by selecting the fixed lobby and removing the optional seat module,
the cumulative debug offset and its callers. No protocol change.
