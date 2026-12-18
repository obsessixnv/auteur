# 0265 · Finish a turn when the camera runs out of space

Provisional, chosen unattended on 18 December 2026.

The first descent into the crypt exposed a control problem. At a T junction
the lens stayed on the long axis of the passage while the player held the
right stick toward an opponent around the corner. The [full-length
view](0252-follow-camera.md) favoured keeping the player in frame, even
when that prevented the next lock.

Set `framing: "shoulder"` on the [follow
camera](../../authoring/followcam/README.md) to favour the requested
heading as the stick turns or the heading falls behind. In a confined
space the minimum preferred boom shortens from 1.71 to 1.18 m. Trade some
of the view of the legs for space beside the shoulder. Apply the same
compensation to the orbit and aim. Reduce the incentive to climb above
the player and to extend immediately after the stick is released. The
existing framing remains the default. No extra memory, input bindings or
physics bodies are needed.

## Check

Run `python3 -B -m unittest authoring.followcam.test_corner authoring.followcam.test_followcam`
with `AUTEUR_ENGINE` set to the current launcher.

In the 160-tick [junction test](../../authoring/followcam/test_corner.py)
the two modes faced 79.9° and 7.4° away from the passage in plan at tick
80 under the same controls. The default missed the requested acquisition.
In shoulder mode all 80 subsequent views held the lock, kept both chest
points in the inner 93% of the image and separated them by more than
0.082 in normalised coordinates. Check each eye path, near-plane probe
and pivot ray against the four boxes. Enforce steps below 0.275 m, turns
below 4.5° and field changes below 2° per tick.

An exploratory 3,600-tick controller run through the district measured
maxima of 0.207 m, 3.43° and 1.921° respectively, rounded up. All 3,601
simulation hashes matched the replay. The recorded picture still showed
a decorative arch crossing a close combat view. Physical rays and centre
projections cannot prove that the rendered subject is visible.
