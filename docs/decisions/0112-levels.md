# 0112. Move between worlds and replay to earned checkpoints

**provisional, chosen unattended**

A game sometimes needs a fresh physics world while keeping its score,
music and recorded player. A director also needs to resume a jump in
progress, or return to an earlier stamp after falling.

Use a [level list](../game-author.md#connecting-levels-and-saving-progress)
beside the first world. The [journey](../../crates/cli/src/levels.rs)
owns the overall clock. Each visit gets a fresh kernel. Only explicit
values cross a boundary. One rule program and one mixer last through
the trip. A positive edge on a declared value can mark a checkpoint
or take an exit. Ambiguous edges and a finish coinciding with an edge
are errors. A win saves, a loss preserves the previous checkpoint.
A status like `playing` leaves the flags active until the first win
or loss. From that tick on, ignore later flags and refuse changes to
the final result or score. Otherwise, a rule can report a loss, reset
its status and overwrite the last good save a few ticks later. The
[regression](../milestones/night-5/round-5/critique/terminal.py)
checks the old file byte for byte and earns the same stamp on a real
retry. This restriction belongs to the level runner. A single world
can still reset its outcome. To undo the restriction, restore the
previous terminal check in `Journey::step`.

An entry frame shows the new world at local tick zero, before its
first rule call.

The [save](../../crates/cli/src/levels/save.rs) records canonical player
input, the identity of the packaged files and program, one witness per
second, and the final event, tick, level and hash. On load, replay from
the beginning and require an exact match, including an earned event.
FNV catches accidental damage. Anyone with the game can record a new
legitimate playthrough. There is no signature or claim about the player.
Check the literal progress path just like the world and level list.
Taking a file name first would turn `trip.save/.` into `trip.save` and
could replace the wrong checkpoint. Leave directory options such as
`--out` independent. Keep a temporary file beside the old save.
Flush it before replacement
and check that the existing save still matches our starting point.
This assumes a local filesystem supporting hard links and replacement.
There is no cloud sync, rollback history or migration between revisions.

Loading from the start costs time proportional to the elapsed ticks.
A windowed game with a terminal on standard error reports a long save
check there. After one second, show at most ten updates at verified
points in the replay. The percentage counts saved ticks, so the time
between updates can vary. Report success only after the final record
matches. Short checks, redirected diagnostics and headless runs keep
their existing output. A desktop launch without a terminal has no
progress display before the window opens.

A later version could store a validated snapshot to bound that cost.
The current format lets a human inspect the entire play history. A
[corruption test](../milestones/night-5/round-5/levels/tamper.py)
recomputes the checksum and even supplies the genuine state one tick
before the stamp. The event check must still refuse it.

A previous runner accepted the game overlay but could not read the
level list. Require a second capability marker in a loaded region of
both native runners for this feature only. Keep the existing single
world format. Neither marker verifies the provenance of an executable.

Undo by omitting `--levels` and `--progress` and loading each world
on its own. Revert the levels module and second marker to remove the
feature. No dependency or service was added.

## Testing a revision

Provisional, chosen unattended. Rehearse a saved campaign recording in two temporary project copies under the same trusted executable. Let the native runner earn, validate and open the save. Editing its revision or proof fields would evade exactly the compatibility check we need to measure. Compare every resumed state, starting with the checkpoint itself. Require the same controls through the chosen picture and allow a revised route afterwards.

Record a native refusal as a failed compatibility check even when replaying the approach can earn a fresh checkpoint. Only test the latter continuation when the event, level, local clock and declared carried values agree. Preserve the first earlier state difference. A fresh continuation proves that one recording works on the revision. A player migration needs its own contract and must preserve the original save and executable.
