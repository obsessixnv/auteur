# 0085. Refresh contact geometry for loaded mechanisms

**provisional, chosen unattended**

Two [deliveries failed review](../milestones/night-4-rack-review.md).
The right carrier struck one shoe against the other for 41 and 35
ticks. Steering the swing outwards helped some starts and upset
others. Before those collisions a *planted* shoe sank into the floor.
Compute height independently from the centre, quaternion and the
three half extents, taking the lowest corner at each tick. The two
failures reached 43.0 and 47.4 mm below the plane on shorter lanes.

## Controlled comparison

The [probe](../../crates/cli/examples/haul.rs) measures contact
impulses and corner heights with `SHOES=1`. Re-run the same
[20 approaches](../milestones/night-4-contacts/approaches.txt) to
tick 1780. These are 32-step lanes. They cannot pass the full test.

| Contacts | Dropped before the end | Shoe impacts in carrier ticks | Deepest corner |
| --- | ---: | ---: | ---: |
| [Existing](../milestones/night-4-contacts/cached.txt) | 3 | 164 | 52.33 mm |
| [Refresh a massed cuboid on a static body](../milestones/night-4-contacts/boxes.txt) | 0 | 0 | 4.52 mm |
| [Refresh all pairs](../milestones/night-4-contacts/fresh.txt) | 0 | 0 | 4.37 mm |

Avian 0.8 normally reuses a manifold if the change of relative
pose stays within a distance and angle limit. The default distance
is 5 cm. The test in `collision/narrow_phase/system_param.rs`
uses translation in the first body's rotating frame. A floor centre
near the shoe can let a small rotation and translation pass that
test where the same move farther away would require new points.
This is a limit on reusing geometry. It gives no bound on how
deep a corner can go under load.

Use Avian's existing `NarrowPhaseConfig.recycle_distance = 0` for
a world that requests `world.contacts fresh`. Leave point matching,
impulse warm starting, contact tolerances, substeps and torque limits
alone. Keep `cached` as the default. Changing all existing replays
would make earlier films and measurements ambiguous. The opt-in
avoids any special case for shoes, body numbers, shapes, load,
floor position, step count or game. Lock the choice in the two
delivery director files. No change to gait, route or rack.

## Checks to run before accepting the change

- Round-trip both modes through text, live edits and exact snapshots.
  Reject unknown or duplicate settings. Confirm a fixed setting is
  protected. Show the difference in measured motion.
- Keep the original 96 trials. Add all missing combinations of both
  loads at half-millimetre positions from −22 to +22 mm and floors
  at −1, 0 and +1 mm. That is 534 distinct starts and the two
  repeated centres. Retain the disabled-arm controls and every
  [physical check](0076-carry.md).
- On every tick of every delivery require the lowest corner to stay
  within 10 mm of the floor or above it. Fail if the two shoes of
  one carrier exchange more than 0.0001 N s in a tick. Use the
  full 2,910 ticks including release and retreat.
- Independently replay the same starts from text, using one new
  engine per world. Keep the old 96-run record independently
  reproducible in its original mode. Compare pictures of both
  counterexamples from cold runs.

Undo by selecting the default in the two loaded worlds and undoing
the accompanying fixed-field addition. The old motion will return.
Keep the counterexamples, measurements and stricter tests.
