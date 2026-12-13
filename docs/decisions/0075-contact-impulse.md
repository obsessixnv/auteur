# 0075. Measure the weight borne by each carrier

**provisional, chosen unattended**

A contact bit cannot distinguish a hand resting against a box from a
hand holding it up. A kernel may opt into the [meter](../../crates/kernel/src/contact_meter.rs)
with `watch_contacts()`. The test can then ask for the last tick's
world impulse on one body from another, in N·s. The rule cannot read
or set this measurement. A cold kernel starts without the observer.

Avian 0.8's contact normal solver adds the whole accumulated impulse
to `total_impulse` every time it relaxes a constraint. For a sustained
load the same support would be counted repeatedly. With the pinned
warm start coefficient of 1, each substep's final accumulator equals
the warm start plus every correction. Sum this once per substep for
the normal and both friction directions. Read the last substep after
restitution. Count a sleeping pair with no solver work as zero.
Carry the diagnostic across internal epoch changes.

A [drop test](../../crates/kernel/tests/contact_meter.rs) checks the linear
momentum on every tick, both orders of body IDs, with and without the
observer for identical states. A small known horizontal force keeps
the solver working for all 90 ticks. A second drop checks four ticks of
sleep and the first tick of a downward load.

The unloaded drop exposed a separate error on waking. The pinned
integrator adds gravity to all dynamic bodies but clears the increments
only on those with a solver index. After sleep the 5 kg box received
0.01386 N·s of extra downward impulse at one substep. Clear the
[inactive increments](../../crates/kernel/src/sleep.rs) at the same time
as the solver clears the active ones. Resetting the body's velocity
would destroy the residual velocity which sleep preserves.

[0079](0079-wake-replays.md) limits the wake correction to bodies with
an explicit mass or load to preserve the recorded traces of older worlds.

Undo the diagnostic by removing the opt-in module, epoch transfer and
its calls. Undo the wake correction independently by removing
`sleep::install` and its module. Expect the wake regression to fail
again. Neither change needs a dependency or a file format change.
