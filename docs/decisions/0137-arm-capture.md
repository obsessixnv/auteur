# 0137 · Retarget a marked side view to an arm

Provisional, chosen unattended. A joint observation can mean a button press, or describe a performance. Keep the two paths separate. Use the existing [local tracking page](0125-gestures.md) for either. For the performance, keep the physical character controller and feed its shoulder and elbow new angles. Do not prescribe world positions for the bones. The motor can lag behind the target and the actor can still lose balance. [Measure the actual result](../milestones/arm-capture/measurements.md).

## Collect three points

Run `./game annotate --arm --for 162 --out ../wave-page` for a 2.7-second clip. This page needs only the game title and duration. Export an empty controls object. Keep exact milliseconds for manual corrections and skip already marked times when adding a scan. Two different observations can occupy the same input tick. The digital page retains its tick stepping and collision warnings.

Count complete, partial and empty results separately. An occluded wrist can leave the other markers visible throughout a shot. After adding a scan, show the first excessive gap and offer its midpoint for inspection. Pass the fitter’s maximum gap into the page. A marker hidden at both 30 Hz samples may be visible on a video frame in between. Allow one-millisecond adjustments and leave the observation to the artist.

## Fit a clip

From a Lantern Run project, run this with actual source dimensions and a new export folder. Omit the output option to check the fit alone.

```sh
./game arm-clip ../tracked.json --stage platform --joints 63,64 \
    --size 720x960 --facing right --for 162 --out ../arm
```

Use the format 1 pose export with shoulder, elbow and wrist points. Digital mappings play no role in the fit. Use an upright side view and set facing to the actor's forward direction in the image. Scale x and y independently by width and height. Measure the upper arm from down and the forearm relative to the upper arm. Wrap the elbow angle through the ±π boundary. For a character facing forward along +Z, rotation about +X lifts the arm forward at negative angles.

This prototype supports connected, motorized +X hinges with a downward rest axis. Check the line between the upper-arm pivots and the vector from the elbow to the centred forearm origin. Each must point along local −Y within one part per million laterally. Two otherwise compatible rigs in a test differed by 90 degrees at rest. Sending identical targets made one wrist miss by 93.4 cm. A single side view cannot recover depth or a twisting wrist. The fitter assumes an upright trunk and the supplied rest convention. Check those assumptions before reusing the result on another rig. Require a confident first observation, two or more usable samples, confidence at least 0.70 at all three points and no gap longer than 100 ms. Reject an arm link under one pixel and angles outside the authored limits. An unobservable pose should prompt a correction to the take.

Interpolate angles offline at 60 Hz. Hold the final sample through the remaining short tail. Ease from and back into the existing controller over six ticks each way. Accept 13 to 3,600 ticks. Keep the pose and world digests and the per-tick table in arm.json. The generated arm.ts defines `armTarget(joint, age, original)`. Call it while performing the clip, passing an integer age from zero and the ordinary motor angle. The result is a target in radians. Other joints retain their original angles. Keep the function and table names unique when integrating multiple clips. A game built with this rule has no runtime dependency on video, tracking software or an AI service.

## Rehearse the opening

[The rehearsal script](../../starters/clocktower/act.py) reads the duration from the opening timeline, saves the old project as base and changes the greeting in an isolated copy. It requires the stock greeting so a custom performance cannot be silently discarded. The game consumes the generated helper. The observation table remains outside the game for review. The [example](../milestones/arm-capture/README.md) includes an editable synthetic arm and an original tracker export. A reconstructed marker path tests conversion and physics. The director still judges the acting.
