# 0079. Keep recorded sleep behaviour on density-only bodies

**provisional, chosen unattended**

The first version of [0075](0075-contact-impulse.md) cleared gravity left
on every inactive body. It changed the M1 trace at tick 277, M3 at 272,
three M2 checks at 300, two rule traces and Topple's score from 3 to 4.
Linux, macOS and Windows all [disagreed with the old trace](https://github.com/obsessixnv/auteur/actions/runs/49086392684)
in exactly the same way. The saved world, inputs, tests and expected
traces stay unchanged.

Use the same boundary as the [explicit mass solver](0037-motor.md)
and include bodies taking an external load in newtons. Only bodies
with `mass` or `load` get the [extra cleanup](../../crates/kernel/src/sleep.rs).
A sleeping body can acquire either field in an edit. Clear the old
increment then too, before it takes its first step under measurement.
The contact observer remains optional. Turning it on cannot change
the physical behaviour.

The [wake test](../../crates/kernel/tests/contact_meter.rs) drops the
floor away after sleep. With each field set at creation or at wake,
the first step changes the vertical velocity by −0.1635000 m/s in
all four cases. Each snapshot replays exactly. A body with neither
field can still receive Avian's old residual increment. Older worlds
keep their replay behaviour at the cost of this small acceleration error.
Use a mass in kilograms on bodies that need measured forces.

Undo by applying the cleanup to all inactive bodies again and dropping
the transition hook. That would change recorded replays.
