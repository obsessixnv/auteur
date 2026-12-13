# 0087. Put the authors' sounds in the review copies

**provisional, chosen unattended**

A silent film of a rhythm game omits the player's most useful cue.
The frozen build's `eng film` draws tick zero and logs the sounds
asked for by the rules. Its ordinary MP4 contains only video.
The [highlight soundtrack](../../crates/cli/src/highlight/soundtrack.rs)
already associates a cue requested during tick *t* with picture *t+1*.

For the [strict experiment](0086-first-launches.md) keep the original
output under `target`. [The review script](../milestones/night-4-authors/review_audio.py)
checks the cues and ending hash against a separate run. It reads the
authors' own 16-bit mono WAVs, interpolates to 48 kHz, sums overlapping
samples and limits the sum. Each picture spans 800 samples. Copy the
H.264 stream as it stands and add the resulting audio as mono AAC.
Leave a game with no cues silent.

Require identical encoded video, equal start and duration within 1 ms,
and correlation above 0.97 with the expected waveform both for the
whole track and from the last cue. The tests for [the pictures](../milestones/night-4-authors/pictures.py)
independently render both endings twice from both revisions. A contact
sheet contains four unscaled pictures from a single revision. Check the
captions and visible play separately.

This prepares a review copy. It does not test a speaker, the visitor's
audio device or the timing of a live performance. No game code or
engine behaviour changes.

Undo by running `films.py strict` again and omitting the soundtrack
step. The original silent films are reproducible from the recordings.

## Connect the video to the recording

The round 9 critic fed the sound check 380 frames of Last Light and
the real Bell Tower sound log. Comparing the video before and after
adding sound proved only that the supplied video survived. Another
game's clip could pass.

The [review script](../milestones/night-4-authors/review_audio.py)
now renders a new film in a temporary directory, from the archived
rules, game and winning input. Check the game revision, recording
digest, recorded state at the proof tick, state at the end of the
reading pause and the requested sounds. Match **every encoded video
packet** in the supplied clip against the fresh H.264 stream before
adding sound. Repeat the check on the result. It applies to silent
games too. When checking a published film, also compare its opening,
middle and ending PNGs from the fresh film with their unscaled
positions on the sheet.

Use `review_audio.py --verify` to check the published films in place.
This is a reproduction on the same machine with the same encoder.
It makes no claim that other graphics cards or versions of FFmpeg
give the same byte stream. [The substitution test](../milestones/night-4-authors/test_review_audio.py)
uses different games cut to the right lengths with genuine cue logs.
