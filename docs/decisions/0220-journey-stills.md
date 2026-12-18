# 0220. Inspect individual pictures across a campaign

A first-time player lost sight of the boss in The Last Sounding. The
instrumented routes never backed into the same corner. Replaying a full
film just to inspect the moment costs thousands of unnecessary draws.
An early attempt at piping raw output into a decoder also included cue
lines in the pixels.

## Decision

Use [journey-stills](../../authoring/AGENT.md#export-campaign-stills) for
one to 64 lossless pictures from a single campaign replay. Name a project
case or pass the original recording. Run every tick through the declared
duration, even if the last requested picture is earlier. Draw only the
chosen pictures. Use the same length-delimited RGBA reader and campaign
timeline as the film exporter.

The command writes a fresh folder of PNGs and a report. Every picture has
its campaign tick, level, local clock, camera, state hash and checksums for
the raw pixels and encoded file. Compare the raw pixels across encoders.
Pass `--hashes` to check the original states, including the unpictured tail.
Without a reference `matched_states` is zero. For a changed camera, retain
each revision's own report and inspect the same inputs on each. A new
camera can change the state hash itself.

The PNG writer consumes a single RGBA frame at a time and uses the Python
standard library. It preserves alpha and odd dimensions. The regular film
export still checks an independent sound and state pass. Stills omit the
movie encoder and keep no soundtrack. Both commands publish only after
the data, source and engine checks succeed.

## Checks

* On Switchback, sample nine pictures across three levels. The named case
  and separate recording gave the same images. Four pictures matched
  direct native readback. The existing six-frame film, audio, timeline
  and report remained byte-identical.
* On an empty project, select 64 pictures across 216,000 ticks without
  FFmpeg. At 321 × 181 in judge mode, all 216,001 reference states matched.
* In the second assembly of The Last Sounding, compare 64 PNGs against
  the original pictures shown to a new agent. The original observation
  size was 960 × 540 PBR. Independently decoding each PNG reproduced all
  four channels at all 64 pictures. All 37,216 states matched the complete
  recording. The same inputs had already reproduced the ending in the
  separate Linux package.
* In a later castle revision, use the named Open case at 1280 × 720 PBR.
  All 30,825 states and 64 decoded PNGs matched a separate native replay.
  This run took 60.6 seconds and generated about 119 MiB. The simulation
  through the end still costs time even for one picture.

See [failure and PNG tests](../../authoring/test_journey_stills.py) and
[rendered comparisons](../../authoring/test_screens.py). A state match
cannot establish that a viewpoint is readable. Pixel identity on this
machine does not establish pixel identity on different graphics drivers.

Undo by removing the still command and the PNG sink. Keep the existing
two-pass campaign film checks.
