# 0076. Carry a loose box on the forearms

**provisional, chosen unattended**

A5 does not specify the pickup height, a grip mechanism or the walking
speed. Use a freestanding box on two end supports at 1.075 m. A 70 kg
adult squats and threads both forearms underneath before standing up.
For the 20 kg version two adults walk side by side under one wider box.
At the other end are waist-high pedestal tables with room for the arms
to pass on either side. Require both versions to set down, let go, step
back and remain standing. This tests picking up from a rack. Floor
pickup and grasping with fingers remain outside this trial.

There is no joint, attachment, lift input, gravity change or rule on the
box. The [arm controller](../../scenes/body/haul/carry.ts) estimates
the load from height and the known weight per carrier. It compensates
for gravity and measures upper body pitch to keep the forearms level.
The [balance controller](../../scenes/body/footwork.ts) from
[0049](0049-trail.md) includes the estimated load and the observed
velocity of each carrier's end of the box. It uses the same bounded
hip, knee and ankle drives. The unloaded trail uses the same equations
as before. The [generator](../../scenes/body/carry.py) sets starting
geometry and targets only.

## Acceptance checks set before the full trial

- Use the original gravity, segment masses, geometry, joint topology,
  torque caps and 0.01 rad judge tolerance. Accept only motor commands
  and camera movement. Check every motor, anchor and joint on every
  tick. Keep anchor gaps within 1 cm. The carriers can touch the
  ground only with their shoes and cannot brace against the furniture.
- Start at rest with the box on its two supports, clear of the arms.
  Lift by at least 10 cm. For the entire walk keep its centre at least
  5 cm above the starting height, away from all furniture and supported
  only by the arms. Require a net advance of at least 10 m during this
  interval by the box and each pelvis. Finish within a minute.
- Measure contact impulses by carrier using [0075](0075-contact-impulse.md).
  In every rolling half second each person must support at least
  60% of their equal share of the weight. Require the forearms to
  account for at least 80% of the weight overall, plus force on both
  sides of each carrier. Independently check the box's momentum.
  Neutralising either person's arm commands must defeat the team lift.
- Require at least 15 lifted steps by each foot, each at least 14 cm
  long with 2.5 cm clearance. Each foot must travel at least 8.5 m
  through the air with at most 1.50 m accumulated support slip.
  Allow at most 12 unsupported ticks per carrier, never three in a row.
  Keep both torsos upright, including during pickup and release.
- The box must reach the table gently, rest level with its centre over
  the work surface and remain there without help through the last
  second. Verify support by the table and a gap to each character.
  Repeat both tasks after changing the ground position.

The [probe](../../crates/cli/examples/haul.rs) uses a shorter lane for
calibration, or stops before 8 m on the full course. A high box alone
cannot pass. The independent [trial](../../crates/cli/tests/haul.rs)
owns the full walk.

Undo by selecting the unloaded trail and removing the two delivery
worlds, generator and arm controller. The shared footwork accepts an
unloaded walker without any of the new settings.

Use the work surface 32 cm wide by 48 cm deep. A 40 cm top brushed
a forearm during the short approach. Reducing the width gives each
arm 4 cm more clearance and demands a more accurate landing. Lock
the geometry and reject furniture within the usual 1 cm touching
limit or transmitting a supporting impulse.

Measure transit on ticks 300 through 2340, before the squat at the
delivery table. Check at least 28 alternations. At first contact with
the table require speed no greater than 0.35 m/s. Require at least
10 cm body clearance in the last second of 2910 ticks. In addition
to the authored start, repeat with the floor shifted by ±1 mm along
the route. None of these checks read a rule's declared result.
