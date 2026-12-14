# 0128 · Hear the contribution of one sound

Provisional, chosen unattended. A rule can request a warning while other sounds mask it. Give the developer the actual film mix and a second mix with one named sound muted. Use the same game, inputs, listener trajectory, timestamps and cue stream. The comparison answers which output samples changed. Whether a player notices the cue is a listening question.

## One simulation, two mixes

Campaign `eng run` accepts `--mix NEW_DIRECTORY` and optionally `--without SOUND`. The film mixer writes timeline.wav and optionally without/timeline.wav, with a ceiling of 36,000 pictures per mix. Keep the second bank's clip length, channels and sample rate. Silence just the chosen name, including all its occurrences and tails. A different name pointing at the same file stays audible. Muting a new music loop still replaces the previous one. Include sound tails before the cut and compute the listener position at each selected picture. Leave the simulation and its hashes alone.

## A bounded question

The [project tool](../../authoring/AGENT.md#listen-to-one-sound-in-context) checks every selected state against the recorded trace. A picture covers 800 stereo frames at 48 kHz. Report absolute zero-based PCM frame numbers for the first and last differing stereo pair. Count a pair once if either channel differs. Report peaks and RMS in signed PCM units per channel. Count samples at the rails, including legitimate extremes. Saturation is nonlinear, so the difference measures the effect on this mix. It cannot recover an isolated stem.

Return numbers by default. A caller can explicitly request one WAV for a short segment. A developer can keep WAVs and a self-contained HTML comparison locally. This command never contacts a provider. The attached MCP client may transmit what it receives.

Run `cargo test --release -p cli --test audio_mix` and `python3 -B -m unittest -v authoring.test_soundcheck`. The separate `authoring.test_media` suite compares against two real film soundtracks and needs a working graphics environment and FFmpeg.
