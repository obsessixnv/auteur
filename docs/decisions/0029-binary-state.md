# 0029. Confirmed binary state changes

**provisional, chosen unattended**

Both the Lightyear message and the game channel of a loopback socket
carry bytes. Reliable setup, edits, events, outcomes and input history
keep their text formats. The client includes the tick of its most recent
successfully decoded state with its input number. An acknowledgement
can only select an actual state sent to that peer. The server remains
the authority for everything in that state.

`net::state` writes a versioned 30-byte header with tick, input used,
reference tick and record count. Tick zero as a reference means a
self-contained sample. Each record gives a stable ID (unsigned LEB128),
a 16-bit field mask and only the changed 32-bit float words, little endian.
A new body carries all thirteen words. A removed body carries only its ID
and removal bit. Each patch is relative to the last confirmed sample.
An unchanged, confirmed world costs one header. No rounding, threshold
or compression library. A one-field edit to a small ID costs seven bytes
after the header, even with 500 unchanged neighbours.

The host retains up to 64 ticks of sent samples, sharing body arrays
among peers. A missing or expired acknowledgement causes a self-contained
refresh. The client keeps 96 ticks behind the displayed tick. A packet
that references a missing state is discarded in full. Malformed counts,
IDs, masks, truncated and nonfinite fields fail before committing any
change. Only reconstructed host samples may be acknowledged.

State normally goes out every second tick. A join, a new contact, an
explicit change of velocity or position, and the final loopback tick
also send immediately. The tick rate, inputs, outcome, reliable events
and five-tick display buffer are unchanged. During an underrun the
renderer may carry a received position forward at its velocity for up
to two ticks. The estimate never enters the authoritative timeline.
A first trial at a plain 30 Hz plus edits missed the 5 cm limit. The
additional contact samples and short extrapolation passed the 40 and
200 ms tests. See [measurements](../milestones/night-3-network.txt).

Regression budgets are under 40 state messages per second in both tests,
under 20,000 B/s per peer in the M5 scenario and under 650,000 B/s at
500 bodies. These include the join and protocol framing. A heavily edited
game may send more often. Feedback alone adds some upstream bytes.

Undo the pacing change by setting `state::INTERVAL` to 1 and removing
the short extrapolation. To revert the protocol, use the paired text
sender and receiver from `713b060` together. The two versions do not
interoperate. This leaves the same error checks in force.
