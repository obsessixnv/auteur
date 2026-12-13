# 0073. Keep the end of a highlight inside the recording

**provisional, chosen unattended**

The [round 5 critic’s cases](../milestones/night-4-highlights.py)
could stretch a 1,799-tick recording into a 30-second highlight by
adding `--ticks 1800`. A 291-tick recording of a win could supply
60 more simulated frames with `--ticks 351`. A real restart during
that second could erase the tally as soon as it appeared.

Read the recording once in [the selector](../../crates/cli/src/highlight.rs).
Parse the declared length and actions from those same bytes. An
explicit shorter prefix remains useful, but a longer one fails. A
malformed or second duration fails. Older and hand-written logs
still require `--ticks`. This checks internal consistency. An editable
recording alone cannot attest to its origin.

When the cut must show the result, require that the outcome and
score remain unchanged for all 60 frames after the first result.
The next frame may start a new round. This tests the state of the
game. Use the actual film to assess whether the tally can be read.

A silent cut in a previously audible folder used to leave a WAV.
[The mixer](../../crates/cli/src/highlight/soundtrack.rs) now checks
the prior highlight description, frame count and exact PCM header
before retiring that file. Refuse an unidentified file. Use a fresh
output folder to keep unrelated pictures from older cuts separate.

Undo the selection changes by restoring the duration and first outcome
logic at `2c609fa`. Undo the audio behaviour by returning no track
without checking for a prior WAV. Keep the regression tests.
