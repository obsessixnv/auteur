# 0047. Movement during a join

**provisional, chosen unattended**

A remote player who keeps the stick forward starts on the frame where
the client has both a world and a usable state. A seat alone does not
mean there is anything to see. For an earlier change of input, keep the
whole gesture and its release if both fit in one input packet. For a
change after an unknown length of time, send the last sample on either
side. This explicitly trades away the unknown part of a long hold.
The [client](../../crates/net/src/client.rs) makes this decision once.
The separate synchronised local start in [0045](0045-loopback.md) already
has all players in their seats at frame zero.

[0041](0041-input-admission.md) had reduced every press during admission
to a single tick. The [join tests](../../crates/net/tests/jitter.rs)
check the start tick, the lengths and a delay between channels. In the
[three-client run](../../crates/net/tests/m5.rs) every new contact
between two moving bodies must also appear in the collision log exactly
once. Keep the original error budgets, event count, lag, loss, seeds and
player inputs.

[Measurements](../milestones/night-4-join-r2.txt) include an experiment
limiting visual corrections to a single frame of travel at 3 m/s. This
left the 40 ms peak near other moving bodies unchanged. Keep the previous
smoothing to avoid a larger jump on the frame of a correction.

Undo by restoring just the first-packet logic in `crates/net/src/client.rs`
from `6bcde8f`. Keep the contact and short-press tests.
