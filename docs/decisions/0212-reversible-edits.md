# 0212. Stage pose and value edits without copying the scene

Provisional, chosen unattended.

A long campaign restore spends thousands of ticks reapplying body poses,
numeric changes and camera edits. Two whole-scene copies per transaction
can cost more than looking up and changing the affected fields. This
narrows the intermediate-scene rule in [0180](0180-edit-lookup.md). It
keeps the handle lookup, edit order, solver schedule and wakeups.

The [staging code](../../crates/kernel/src/batch.rs) can write in place
when all the following hold.

* Bodies, joints and views are already in the order used by validation.
* Every body patch changes only position, rotation or both.
* Value and camera changes replace existing slots. A missing value is
  still an error. A new camera needs the general transaction path.
* Effects are appended. No other edit kinds are present.

Each setter records the overwritten fields during its usual lookup. Run
the same time checks and scene validation as before. On failure truncate
appended effects and unwind the saved slots in reverse order, including
repeated writes. No change reaches physics or either history before the
whole batch passes. A scene that needs sorting or a transaction with any
other kind of edit still stages on a copy.

In the commit pass each pure pose takes its own fields from the individual
patch. Only the body lookup needs the scene. Named values, views, declared
values, controls, effects and outcomes have no intermediate physics
dependency. An edit that can change membership, velocity, constraints or
other body properties retains the intermediate scene for the entire batch.
Keep the conservative fallback for new edit kinds. A future validator
that normalises other data in place would need to extend rollback or use
the copy path.

## Checks

Run `cargo test --release --locked -p kernel`. The [edit cases](../../crates/kernel/tests/edit.rs)
check the final and intermediate body order, rejected mixed batches,
contacts, solver wakeups, repeated writes, ordered effects and replay.
The private staging tests cover failures after individual edits and final
validation. Compare value and pose bits including signed zero.

A separate deterministic comparison with clone-and-validate produced
the same scene or rejection across 20,000 generated transactions. A
prototype that looked up slots a second time lost much of the gain at
high write counts. With 1,000 named values, 768 pose changes and 128
writes, the median standalone staging cost fell from 172 to 76 microseconds
when setters kept the old slots themselves. With 1,024 poses and no
values both paths were around 83 microseconds. These are isolated costs
on the development machine. Whole-game loading also includes scripting,
validation, physics, content and input replay.
