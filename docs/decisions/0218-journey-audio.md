# 0218. Let the player hear the whole campaign

A half-hour visit to a castle can include a distant bell, a brief attack cue
or music crossing a gate. With the original ten-minute mix budget we had to
choose between hearing these cues and finishing a long visit in one session.

## Decision

Use `player-mcp --journey --stream-audio` for a picture session up to 216,000
ticks. Keep the existing standard `--audio`, telemetry, import, film and mix
budgets. The client receives the usual picture and per-move 48 kHz stereo WAV.
The first clip includes picture zero or the handoff picture, including tails
from earlier events. Each subsequent clip starts on the next picture.

On `finish` replay the entire input log from zero with `eng run --levels`,
`--hashes` and `--soundtrack <new-directory>`. Advance the same campaign and
mixer as [a film with cuts](0185-journey-reel.md). Write each block of 800
stereo frames to `timeline.wav` and reuse its buffer. Keep the state hashes
and skip the film's picture list, camera table and renderer. The soundtrack
mode rejects additional mix, cut, stream, progress and seek options.

Verify the hashes and read back the replay in move-sized pieces. Each
published clip must have the recorded digest, format, length and exactly the
same samples as that part of the replay. A full hour is 691,203,200 bytes
of PCM including tick zero. Allow for the temporary clips, verification mix
and published copy to coexist. The [journey limits](0211-visual-journeys.md)
on picture counts and controls still apply.

## Checks

```sh
cargo test --locked --release -p cli --test audio_mix --test player
python3 -B -m unittest authoring.test_player_audio authoring.test_player_moves \
  authoring.test_journey authoring.test_journey_reel
```

The handoff test changes a delivered sample and replaces the digest. The
independent mix must still catch the change. The native test checks the
continuous mix against the corresponding film and rejects incompatible flags.

In a local end-to-end trial a client made 360 waits of 600 ticks each over
looped music and spatial pulses. All 216,001 states and all delivered samples
matched the replay. An additional film pass agreed on the states and on
355 blocks across five ranges, including the ten-minute boundary and the
last picture. In a separate run of The Last Sounding, all 31,955 states and
the complete Seal route WAV matched a continuous cut of the same recording.
These measure transport and replay fidelity. Listening and judging the mix
remain separate tasks.
