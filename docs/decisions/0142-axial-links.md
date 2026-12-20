# 0142 · Stop a slender link turning a pull into twist

Provisional. Existing games keep the standard solver.

An axial pull on a chain exposed an instability in [Breakwater](0141-breakwater.md). The [reduced test](../../crates/kernel/tests/joint_inertia.rs) hangs three links and a load from a fixed point. Give the load a 13 m/s horizontal launch. No rules, motor or further input supply energy. With 84 mm links the standard solver accelerated a link past 500,000 m/s in ten seconds on Linux.

## Which impulse changes

Avian 0.8 computes the world inertia using the tick orientation. Its distance solver turns each anchor arm with the current rotation delta. For a slender link the moment about the long axis can be orders of magnitude smaller than the transverse moments. Even a small mismatch can produce an enormous spin. Recomputing the tensor once per substep still failed five of nine early drives. One constraint can turn a link again before the next constraint runs.

A capsule has equal transverse moments. An impulse at an anchor on its local Y axis produces torque perpendicular to that axis. The exact inverse inertia on this plane is a scalar, independent of the current pose. In `world.joint_inertia axial` the solver uses that scalar during joint projection. It restores the prepared tensor before the contact relaxation pass. Gravity, integration, contacts, collisions and free spin retain the body's ordinary mass properties. There is no velocity cap.

The kernel derives eligibility from the current structure on load and after structural edits. A single off-axis anchor or non-distance joint excludes the whole capsule. Only awake bodies participating in joint projection need temporary solver data. A snapshot stores the mode and replays edits. Omitting the setting has the same effect as `standard` and keeps the old serialization.

## Evidence and limits

- Three radii from 15 to 84 mm passed 600 ticks each with peak body speed below 15 m/s, pivot distance below 8 m, more than 4 m horizontal travel and identical continuation after snapshot restore at tick 300. A separate test attaches and removes incompatible constraints.
- In the early nine-drive yard all peaks stayed below 9 m/s. The same change on the current yard at six substeps still exceeded the 120 mm stretch budget on two reversals.
- On a copy of the current yard at twelve substeps, standard failed the 135-tick reversal at 568 m/s. Axial passed all 30 drives of 1,080 ticks each with maximum speed 11.59 m/s rounded up, stretch under 60 mm, height under 8.80 m and carriage drift under 3.6 mm. It also turned the expected relay trip in the separate `overrun` recording into a win. Preserve the existing release and its recordings.

To repeat the comparison, generate two fresh projects with the [yard builder](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/breakwater/README.md), replace `world.substeps 18` with `world.substeps 12` in each scene.world and add `world.joint_inertia axial` to just one. Run both `games/breakwater/stress.py` and `./auteur batch` on each. Check the mission and the measured bounds independently. The launch, radii and drive set bound these results. They give no guarantee for arbitrary constraints.
