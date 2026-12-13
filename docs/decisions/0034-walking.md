# 0034. Five steps on the standing rig

**provisional, chosen unattended**

Keep the original rigid legs and ±0.03 rad hip stops. A conventional
long stride would require different joints. Rock over one outer sole edge,
swing the clear foot forward and reverse the lean. Each cycle takes
252 ticks. Spend longer in the first few degrees of roll because the
sliding judge includes vertical motion within 1 cm of the floor.
The maximum lean is 0.16 rad. The stride uses 90% of the hip range.

`scenes/walk/fixture.rs` loads the standing world, checks that the
walking physics scene is identical, and derives the limb offsets and
stride from it. The rule uses the current position and rotation errors
to command linear and angular velocities at 60 Hz. Gravity, collisions
and joint constraints run in every substep. No motor acts on the handle.
Only the floor is static and no joint joins it. The motors have no force
limit. This is a prescribed, actively stabilised gait on a flat surface.
It says nothing about recovering balance after a shove or climbing stairs.

The standing test still requires both feet down for all 600 ticks.
The walking director retains the physical grip, the surface check at
the grip and both continuous sliding checks. The walking integration
test also reads the two standing ground gap measurements every tick
and compares them with the planned height of each foot. Both use the
original 0.01 m tolerance. The target is zero for a supporting foot and
the geometric arc of the opposite hip for a swinging foot. Every support
tick also requires an active floor contact. Independently count lift-offs,
landings, peak clearance, stance drift, forward progress and uprightness.
Reject any pose edit, whole tick without support or gap in judge coverage.

Undo by omitting the walking rules and running the original standing
world. The new fixture and tests have no effect on existing scenes.
