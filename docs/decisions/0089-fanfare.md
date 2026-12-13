# 0089. A separate two-bell course for Fanfare

**provisional, chosen unattended**

The [fourth author trial](../milestones/night-4-authors/strict/README.md)
demonstrated two seats. Its [critic](../milestones/night-4-authors/strict/review.txt)
won the flight after only one short press from player two.
The submission and the failed first-run result stay in the archive.
Try a separate version, built entirely with the author API. Carry
the original route, five obstacles, key table, speed, controls,
balloon and basket dimensions, two input logs and score weights
over unchanged. Use the same rule for contact with a bell.

**Change one objective.** Ring both bells on the way to the finish.
Move the bells down together so that the basket cannot reach either
with the line short enough for any roof, even with the best possible
piloting. Keep the first view and miss message explicit. This should
force a real choice at each obstacle. Never award progress for a
specific key, a minimum input count or a particular tick.

Before accepting the version, require all of the following.

- Prove that the range of line lengths that can clear each roof
  is separate from the range for a bell. Check the actual positions
  of both moving parts against all five obstacles and the two
  visible bells all the way through the flight. Require a visible contact for each pickup.
- The untouched winning recording earns 600 at tick 1160 and the
  original loss still scores 250 at 599. The one-press, two-press
  and bridge shortcuts must lose. Remove each of the ten pilot or
  winch actions separately. Each removal must prevent a win. Shift
  the two players' later actions independently by −12, −6, 0, 6
  and 12 ticks. Require all 25 routes to win.
- Recheck both endings and a shortcut through separate host and
  guest windows. Compare input at every tick and replay the
  recording. Capture the route, the miss and a second identical
  set of pictures on this machine.

Use [a local builder](../milestones/night-4-fanfare/build.py)
to derive the edition from the archived text. Undo by omitting the
builder and playing the original. The experiment changes no existing
game, engine rule, author trial score or director judgement.

## Review

Using the operating system's native separator in an archive key
broke the Windows builder. Preserve forward slashes in the
[archive reader](../milestones/night-4-authors/studio.py) and use
the platform executable name. [Check all 40 revisions](../milestones/night-4-fanfare/test_build.py)
before running the three recorded outcomes in CI. Undo by restoring
the file reader from `f602495`. The Windows path test will fail.

The [critic's inputs](../milestones/night-4-fanfare/review.py)
rejected two wider claims. Both seats can follow one rhythm, and
the upper cap extends outside the collision circle. Keep this
edition to reproduce the measurements and the failed review.
