# 0005: How a changed value reaches the running world

Status: decided for M2 (no open design in section 8 covers it). Date: 2026-12-09.

## The rule

**Only the values that changed are written to the world.** The store compares the file with the file as it last applied it and turns each difference into an `Edit`. A body whose shape changed keeps the position it has reached. A body whose position changed is moved to the new position. Nothing else is touched, so no running state is lost.

## Edits are transactions

`Kernel::apply(&[Edit])` first applies the edits to a copy of the scene, which checks them (unknown ID, ID used twice, joint to a missing body, removing a body that a joint names). If any edit fails, the world is not touched. A file that does not parse never reaches the kernel. `eng live` answers `error ...` and does not step, so a broken file is seen at once and the world waits.

## Edits are part of the world's history

"A world plus an input log fully determines the future" stops being true if a value can change in between. So the kernel records each edit with the tick it was made at, next to the inputs, and a snapshot carries them (`edit 300 gravity 0 -1.62 0`). Restore applies each edit at its tick. Tested: a world restored from a snapshot taken after an edit equals the original, for every kind of edit, with and without epochs.

The kernel does not keep a second copy of the scene. What the world is made of now is worked out when needed from the scene at the start of the epoch plus the recorded edits.

## The file is read at command boundaries, not watched

`eng live` reads the world file before each `step` and on `sync`. It does not watch the file in the background.

- The world only moves when it is told to step, so a change can only matter at a step. Reading the file there loses nothing.
- It keeps the wall clock and threads out of the picture: the tick at which a change lands is decided by the commands, not by timing, so a session can be repeated exactly.
- A file watcher would need a dependency (`notify`) that is not in section 3.

Rejected: watching with a polling thread. It would make the tick of a change depend on timing.

M3 asks for a rule change to be "running within one second of saving", with the world presumably stepping in real time. That needs a driver that steps on a clock and syncs every tick; the store does not need to change for it.

## What had to be worked around in Avian

- **Contact recycling.** Avian keeps the contact points of two bodies that have not moved relative to each other, whatever their shapes are now. A resting box whose shape was changed in place kept resting at its old height. The kernel takes the collider off and puts the new one on, which drops the old contacts. Test: `an_edit_wakes_a_sleeping_body`.
- **Sleeping.** Avian wakes a body when its position, rotation or velocity is changed, and wakes everything when gravity changes. It does not wake a body for the other values, so the kernel marks the position of an edited body as changed.

## Known limits

- A shape that is grown deep into another body is pushed out slowly by Avian, and the body can fall asleep while still overlapping (seen with a ball of radius 2 put where a box of 1 rested: it rose 0.13 m and stopped). This is the solver's handling of deep overlap, not a store fault. If it matters, the fix is to disable sleeping on a body for some ticks after an edit.
- A stable ID that changes from a body to a joint (or back) in one change is rejected. Use a new ID.
- A changed joint is removed and made again, so it loses its solver warm-start for one tick.
- `eng live` holds the file as last applied in memory, to find what changed. It is a reading aid, not game state: deleting it would only mean every value is applied again.

## Added 2026-12-10: which edits wake the world

An edit used to wake only the body it named. A sleeping arm tied to a fixed bar stayed where it was when the bar was moved (found by the agent in M4 run 3). Now an edit that changes a body's kind, shape, position or rotation, any joint, gravity, or adds or removes something wakes every body. An edit of velocities alone wakes only its own body: rules make such edits every tick, and waking the world each time would mean nothing ever sleeps.
