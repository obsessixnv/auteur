# 0080. Replay the first three changes of driver

**provisional, chosen unattended**

Capture a snapshot of the first minute in the separate
[reference run](../../crates/net/examples/soak.rs) on request. Leave the
real-time process and its memory measurements alone. Compare the
hash at both ends of this interval with the live log and check the
sequence numbers and missing inputs against the six actual transitions.
Use the same [61 checkpoint hashes and full digest](../milestones/night-4-soak/reference.txt)
for the reference with and without the snapshot.

The [camera](../../crates/cli/examples/handover.rs) looks down into the
yard. Only the drawing omits the ceiling. The coloured key beside the yard
shows the actual stick values from the replay. The cut runs from two
seconds of input up to and including the departing guest's last tick
through four seconds after. Label a seat as replaced starting with its
first new input. A change of driver never moves the ball itself. The
[frame list](../milestones/night-4-soak/frames.txt) maps frames to
simulation ticks and state hashes, including the roof.

The [evidence checker](../milestones/night-4-soak/check.py) pins the
reference trace measured before the networking trial finished. It checks
the entire log in order and recomputes when a seat was meant to be empty
from the seed. The time and RSS readings come from the running processes.
The files alone cannot prove which program ran on a particular machine.

Undo by dropping the optional snapshot argument, the handover example,
film and offline evidence checker. The timed session and host are independent.
