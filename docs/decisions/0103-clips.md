# 0103. Play glTF rotation clips through muscle goals

**provisional, chosen unattended**

A file-bound skin may have named animation clips. Target rotation
on a non-root joint in the upright skeleton. Include a time sampler
per track, in seconds, and normalised local XYZW quaternions. Use
STEP or shortest arc LINEAR. Reject translations, root motion,
scale, morphs and unbound tracks. The old static model gate still
refuses animations. Export preweighted faces as for [0101](0101-porter.md).

Write `clip START END PLAYER CHEST NAME` in the timeline. Time
stretches or shrinks from the first to the last sample, including
the two endpoints on START and END minus one. Intervals need
at least two ticks. A player can have one such instruction at a
time. Forbid scheduling the same skeleton twice at once. Map
tracks to the physical joint IDs between each part and its parent.
A hinge needs rotation about its own axis. A spherical motor
takes the local rotation. Keep the unmodified solver limits in
force. Never change root position, body transforms, gains or caps.

Only the timeline samples the asset. Publish each request in
`stage_motor_ID` as 1 for a hinge or 2 for a spherical joint and
its `_angle` or `_x`, `_y`, `_z`, `_w` components in millionths.
Keep a separate presence bit so zero degrees is a real instruction.
An author rule may blend balance or reach into the motor request.
This keeps playback, seek and recorded inputs on one clock and
leaves the choice of movement with the game. The renderer follows
the simulated links.

## What must hold

- 20 different seeded starts and cue timings. Match the replay
  and independent observer hashes. Audit every rule edit, every
  motor cap, joint tolerance and each anchor at every tick.
  Allow at most 5 mm of joint separation.
- At least two full strokes of a raised hand above the shoulder.
  For pointing, hold the glove over 50 cm forward of the shoulder,
  within 18 cm of shoulder height, with a nearly straight elbow for
  half a second. Avoid a collapse of the standing figure.
- Lower the pelvis by at least 25 cm with both thighs on an actual
  seat, knees bent, both feet on the floor, chest upright and speed
  below 0.15 m/s for at least one second.
- Remove the clips and remove the seat in separate runs. Require
  loss of the corresponding evidence. Put a solid obstacle in the
  pointing path. Demand contact, a shortfall and the same motor
  request. Inspect a film for intentional motion.

Undo by omitting the clip cues, restoring the plain porter glTF and
removing the clip reader and timeline binding. No new dependency.
