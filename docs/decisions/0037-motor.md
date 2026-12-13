# 0037. Bounded hinge drives and measured loads

**provisional, chosen unattended**

The figure is a 70 kg, 1.80 m adult-sized character. All thirteen moving
parts have explicit masses. The only static geometry is the floor.
[The generator](../../scenes/body/rig.py) sets its initial geometry.
After that, rules can request a hinge angle and relative angular speed.
The hinge remains free to miss both. No command in the controller writes a
body pose or velocity. The [test](../../crates/cli/tests/brace.rs) checks
the actual edits and measures the joint reactions on every tick.

| Joint | Torque cap in N·m |
| --- | ---: |
| Neck | 15 |
| Elbow | 32 |
| Shoulder | 45 |
| Waist | 78 |
| Ankle | 95 |
| Knee | 125 |
| Hip | 140 |

These are game design limits for a short effort by an adult, with smaller
limits on lighter limbs. They are assumptions for the prototype. There is
no claim about a particular person's strength, fatigue or endurance.
The shoulder limit corresponds to 75 N at 0.60 m, the ankle limit to a
single 70 kg body's weight at about 14 cm.

[The motor module](../../crates/kernel/src/motor.rs) adapts SI gains to
Avian 0.8's force-based XPBD revolute motor. It scales the proportional and
derivative terms by the substep duration. The solver bounds the per-substep
multiplier by torque times duration squared. Leave 1% in reserve for the
previous step's warm start. Zero caps are invalid because the solver would
interpret zero as unlimited. The diagnostic is the magnitude of the net
motor torque averaged across that tick. A separate [free-space test](../../crates/cli/tests/motor.rs)
checks the angular impulse independently via the inertia of two cubes.

Worlds with joints and explicit masses get six additional iterations of
Avian's own friction and normal impulse relaxation after the joint velocity
projection, using the existing accumulated impulses and friction cones.
At high substep counts the contact frequency scales up to 180 Hz, doubled
against a static surface. This reduces sole creep under a large mass ratio.
The unpowered control uses the same contact solver. Existing worlds using
density alone keep the default settings.

A load is an ordinary input in newtons applied at the centre of mass after
the solver has computed the mass, even at tick zero. The director can fix
the stream, masses and actuator settings. A motor command cannot change
the cap, erase a judge sample or set a body transform. Replay stores every
goal along with the load inputs.

Undo by omitting the new mass, load and motor fields and selecting the
original standing scene. To remove the implementation, revert this change
and its consumers together.
