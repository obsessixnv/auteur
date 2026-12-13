# 0041. Timing the first input

**provisional, chosen unattended**

A host consumes a sample in the tick it starts. To withstand a sudden
50 ms increase in delay it needs three *more* at 60 ticks per second.
[The jitter test](../../crates/net/tests/jitter.rs) holds an action only
on the fourth tick of input. The original host stretches it to two
ticks when the fifth packet and everything following it arrive three
frames later. Four samples at startup keep it at one tick. Loss can
still empty that queue.

The client used to wait for the seat number to accept input. Tapping
during a join could disappear. It now stores local player 1's actions,
and it flushes a change during the handshake. The host already has
the peer's number. It accepts the packet after the join request and
always assigns its own number. Only the local prediction needs to
remap the queued samples after the seat assignment arrives.

Send before pumping the line to save a frame. Clamp the shown time to
the same one-interval extrapolation limit as the positions. Decay small
prediction corrections as before, but carry at most five frames of visual
offset at 3 m/s into the next picture. The client never sends a predicted
pose. The [scenario](../../crates/net/tests/m5.rs), seed, link, collision
finder, sample counts and limits are unchanged.

Keep only the most recent unchanged sample until the first assignment.
Sending all loading-screen motion, or a full packet when first admitted,
caused play before the player could see the world or larger corrections
at the other end. Four samples at admission also broke the 200 ms test.
[The five experiments](../milestones/night-4-join.txt) include the
remaining failed 100 ms contact coverage check. It needs a fourth
real collision. A retransmitted event would still be the same collision.

Undo by restoring the input queue, client and host admission logic from
`cbea235`. The two new regression tests would then expose lost taps
and held input that lasts a tick too long.
