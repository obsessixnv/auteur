# 0095. Seek an authored sequence by replay

**provisional, chosen unattended**

A text timeline can direct the camera, give a character a destination,
attention target or gesture, play a named sound and show a subtitle by
key. These character instructions are requests to a game rule. They
have no access to body poses or velocities. They are separate from the
director's criteria for a successful physical interaction.

Use absolute ticks. An interval includes its start and excludes its
end. A camera move stays at the destination until another cue. An
authored sound at picture T starts there. A rule running step T can
first change picture T+1, so that is where we mix its sound. Keep
the original rule clock for ordinary headless runs. Keep camera,
captions and sound outside the simulation hash and include them
in a separate trace. The same timeline runs in a window, film
and windowless run.

Seek by replaying from zero with the recorded input and rules, no
drawing, printing or sound playback until the requested tick.
Retain playing tails. Do not construct a fresh solver from poses at
the seek point. This costs linear time but keeps contact history
and works even if a rule reads an action edge. Measure that cost.
Keep absolute ticks on pictures and recordings after a seek.
The duration argument counts steps after the requested instant.

## Pass tests set before the first full run

- Reject an incomplete timeline, conflicting camera or actor cues,
  missing views, invalid moves, unknown sounds and unresolved strings.
- Vary the sequences and seek points with at least 20 seeds. Demand
  exact agreement on every state, camera, applied input, subtitle and
  sound onset in the replayed intervals. Include boundaries, a move
  already in progress, an active subtitle and cuts through an audible
  note. Compare every selected PNG and the matching PCM sample range.
- Check 20 different walking and looking targets and gesture times
  with the free character. Require the pelvis to come within 25 cm of
  the target, measurable head rotation towards high and low targets,
  the wrist to rise at least 35 cm relative to the chest and return
  within 10 cm of its resting height. Require an upright chest above
  1 m and vertical component above 0.8 throughout. Keep the existing
  human motor limits. The words of the timeline alone prove nothing.
- Show a film and compare a window recording with an independent replay.
  No comparison may discard a mismatched tick, picture or sample.
  Use a 90 second process deadline for each short automated trial.

Undo by omitting `--timeline` and using the original game inputs,
view and rules. No new dependency or service is required.

## Respond to the actual point

The round 1 critic found a false pass. A head can meet the pitch
test while looking past the target. For every sample in the gaze
interval also require the angle between the visor's forward axis
and the actual three-dimensional direction to the target to be
below 0.10 radians. Keep the original pitch and gesture checks.

At the mark, let the walker pivot its feet towards the point.
Within the first half of a step's preview only, a new gaze cue
can change the heading of that unplanted foot. The same limited
leg and neck drives still do the work. Direct steering takes
precedence over a gaze cue. This is provisional, chosen unattended.
To undo, remove the stationary turn in `post/rules/greet.ts`
and leave the stricter check in place.
