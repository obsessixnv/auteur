# 0066. Keep the ending and its sound in a longer highlight

**provisional, chosen unattended**

A cut can have plenty of motion and still miss the joke. Give
[`eng highlight`](../../crates/cli/src/highlight.rs) two independent
options. `--seconds N` changes the window length in whole seconds.
`--include result` restricts the search to windows that contain the
first `won` or `lost` frame and at least sixty more recorded frames.
The games draw their tally on the next frame. The extra second gives
the viewer time to read it. If the result or the footage is missing,
fail. Do not duplicate the last frame to fill the gap.

Within the eligible windows, use the same equal weighting of contact
starts and motion, with the same earliest tie break as
[0032](0032-highlights.md). The unrestricted default is still five
seconds. Rebuild the world, repeat every input from tick zero and
check the state at every tick through the cut. Sound is outside the
state hash. Compare cue names, order and tick numbers separately.

## Sound

The [mixer](../../crates/cli/src/highlight/soundtrack.rs) puts the
sound called by a rule at tick `t` beside the frame showing its
effects at tick `t+1`. Include the tail of a sound that started before
the first picture. Cut at the end of the last frame. Use 800 stereo
samples per channel per tick, 48 kHz, integer linear interpolation and
a single clamp after adding simultaneous sounds. Save the original
mix as 16-bit PCM WAV. The same FFmpeg used for films encodes the audio
in the MP4. There is no sound device and no effect on simulation time.

[Check all three games](../../fixtures/check_finals.py) against the full
recordings. Independently mix the source notes, compare every WAV
sample and check the decoded video soundtrack, including the last
chord, against the reference. The audio in the video is lossy.
Compare every source hash, both cold renders and the duration of both
streams. Also check the first result tick and the next frame's board.

Undo by omitting both switches for the old selection. Call
`Film::video()` without the mixer for silent exports. No change to
game rules, recordings or simulation is needed.
