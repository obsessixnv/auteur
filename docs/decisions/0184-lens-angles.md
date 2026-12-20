# 0184. Measure what a camera points at as it moves

Provisional, chosen unattended.

On a [recorded run](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/takes/corner.log) a character ran up against a stone coffin and later passed a tall carriage. For 209 pictures the camera pitched beyond 35 degrees. At its worst it looked down at 72.12 degrees. The traveller was on screen and the line of sight to the chest stayed clear throughout. A [visibility check](0177-framing.md) alone passed the entire sequence.

## The two angles

Report the steepest signed pitch and the largest change of direction of a view in the existing framing report. Compute pitch from the height difference between eye and target and their horizontal distance. Negative means down. The turn is twice the arcsine of half the distance between two unit sight vectors. This gives the shorter rotation, including at the yaw boundary. It ignores roll and changes to the field of view.

Use the actual view target even when testing visibility of a separate body. Aiming to the side of a moving subject is common for an over-the-shoulder view. A vertical view is valid. An eye coincident with its target gives no direction and fails. Round angles to nine decimal places so a quarter turn gives exactly 90 degrees at the inclusive boundary.

CLI and MCP callers can require an absolute pitch of at most `max_pitch_deg` and an angular change between pictures of at most `max_turn_deg`. Both are optional. A different level, view ID or skipped frame breaks adjacency. Checking a turn requires at least one adjacent pair. The report names the first breach, counts excessive angles and gives the worst picture for each metric even when the caller supplied no limits. The additional work uses the existing camera data and a single previous view.

## Checks

```sh
python3 -B -m unittest authoring.test_framing
```

A fixed eye turns straight down then straight up with all rays clear. Require a zero translation, signed pitch of −90 degrees, a 180 degree turn at picture 3 and a 90 degree maximum when the cut is excluded. Empty coverage, mismatched hashes, stale camera data, invalid limits and a one-picture turn check still fail.

For the 1,843-tick Vesper Keep recording use a 35 degree pitch budget and 9 degree turn budget. The first experiment narrowed the margin near the shoulder. It still left seven pictures past the pitch limit. A second adjustment starts the soft clearance test for a lamp post just beyond the shoulder while retaining the solid wall test along the whole arm. The two versions of the camera agreed on all 1,844 simulation hashes. On the adjusted pass, 1,719 views qualified, with no centre obstruction, target outside the picture, pitch beyond the budget or excessive turn. Maximum pitch magnitude was 25.33 degrees, maximum turn 7.28 degrees and maximum travel 569 mm in a tick. The budgets here describe this particular input and camera. A deliberate vertical look or a cut needs separate handling.
