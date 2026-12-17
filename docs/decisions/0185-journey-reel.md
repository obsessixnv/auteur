# 0185. Film selected intervals of a campaign recording

Provisional, chosen unattended.

A one-hour input recording may contain 216,001 pictures. An editor often needs only a few seconds in each chapter. Replaying a long prefix for every shot is slow. Saving 216,001 uncompressed 1080p pictures would need about 1.63 TiB before audio or the movie.

## Selection

[The native campaign runner](../../crates/cli/src/levels/cuts.rs) accepts 1–64 ascending, non-overlapping pairs of inclusive picture numbers in `--cuts`. Picture zero precedes the first input. The limit of 36,000 selected pictures includes that first picture if selected. This mode starts at zero and consumes the entire recording, even after the last requested picture. It cannot load or change a save.

Each pass advances the simulation, checkpoint events, cues and voice start times across every gap. The mixer samples only the selected blocks, using the current listener and original source phase. It writes one 800-frame stereo block at 48 kHz per picture. A cut is a hard edit, including the audio. The standalone WAV preserves the exact samples. Use an audio editor for fades.

## Verification

[The authoring command](../../authoring/journey_reel.py) snapshots the project and strips machine paths from the recording before replay. A first pass needs no renderer. When supplied, the original state file must agree at every tick before rendering starts. A second pass draws only the requested pictures with the player's camera, local animation time, dialogue and interface. The engine writes a length-prefixed RGBA record per picture to a pipe. The reader validates the tick, frame byte count and stream length while feeding FFmpeg. It preserves the other lines for comparison. No uncompressed frame sequence is kept on disk.

Both passes must agree on every state, cue and event, selected view, level clock and sample. The command checks the source, recording, optional hashes and engine again before publishing the directory. Each row of `frames.tsv` links a picture to its absolute and local tick, view, state, and hashes of raw RGBA and PCM. The MP4 uses lossy H.264 and AAC. A raw pixel digest describes the render before compression, on the adapter that produced the frame. Only one pass draws the film.

For a new edit across unrelated takes, retained PNGs or a director note, use [reel](../../authoring/reel.py). The campaign command deliberately keeps a single chronology. No new dependencies are linked into a game.

## Checks

Run `python3 -B -m unittest authoring.test_journey_reel` and the [rendered test](../../authoring/test_media.py) `RenderedEvidence.test_journey_reel_keeps_exact_pixels_across_a_gap`. The first compares a cut through an already ringing bell to the same samples in the uncut performance. The second compares isolated pictures with the stream and rejects a divergence after the last selected shot.
