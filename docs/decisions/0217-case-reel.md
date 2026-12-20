# 0217. Use a campaign case directly as a film source

The Seal route in The Last Sounding has a final button release at tick 29,881.
Its ending continues through 30,499. Counting input lines or ending the movie at
the last command would lose the consequence of the player's decision.

## Decision

`journey-reel` accepts exactly one of `--case NAME` and `--recording FILE`.
Read case inputs as bytes and take the duration from the manifest, even if a
comment in the file mentions a different length. Verify both the case definition
and the input bytes in the working copy before simulation. Keep the existing
header parser for standalone recordings. An isolated stage has no campaign
clock, so it remains on the [multi-case reel](../../authoring/reel.py) path.

The report adds the case name and expected outcome for a named case. Compare
them with the [resolved case outcome](0319-filmed-result.md) in `case_result`. A successful edit proves matching
replays. Use `check` to evaluate the project's assertions. Optional `--hashes`
on either path still checks every tick before drawing, even past the final cut.
Both paths use the same [campaign renderer and mixer](0185-journey-reel.md).

## Verification

Run the following checks on a machine with a renderer and FFmpeg.

```sh
python3 -B -m unittest authoring.test_journey_reel \
  authoring.test_media.RenderedEvidence.test_journey_reel_keeps_exact_pixels_across_a_gap
```

The tests cover an empty input, an incompatible duration comment, conflicting
selectors, a stage-only start, a wrong final state and matching pixels and audio
for six pictures across two gaps. For the larger Seal trial the engine and game
remained fixed. The previous workflow used a duration header on a copy of the
scripted inputs. The direct case reproduced the complete frame ledger and WAV
byte for byte across 22 shots, 3,451 pictures at 1,280 × 720, and 30,500 states.
