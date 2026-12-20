# 0319 · Resolve the case after the last cut

20 December 2026. A game can let the player walk after an ending.
The Sable Orchard sets one of two values when the player chooses.
Its film showed the coronation, its case check returned `crowned` and
the campaign renderer printed no terminal outcome. The raw `end`
record in a [case reel](0217-case-reel.md) consequently read `unfinished`.

## Decision

Named campaigns in `journey-reel` and `journey-stills` expose
`case_result` next to `expected`. Keep `end` as a faithful record of
engine status. The case check and film use one rule to resolve the
result. An explicit outcome wins, even at score zero. Otherwise the
first name in the case's ordered `outcomes` list whose final value
equals one wins. If neither condition holds, the result is `unfinished`.
`outcome_source` records `report`, `value` or `none`. Use `check` to
test expected events, budgets, assertions and other requirements.
An export can document a failed attempt.

Keep the engine independent of the case manifest. The existing
`--cuts` path writes `final.tsv` beside its scratch mix once, after
the full replay. Its first row is the final absolute tick, lowercase
sixteen-digit state hash and count, separated by tabs. The remaining
lines list exactly those value names equal to one, in ascending order.
The writer walks the ordered map, without retaining past snapshots or
changing the replay log. No file is added to ordinary mixes, soundtrack
exports or published media.

The reader checks the final tick, hash, count, names and ordering.
For a reel it compares the two passes, including values reached after
the last picture. With an older engine and no explicit outcome, a case
that needs these values receives a null result and source `unavailable`.
A loose recording has no case and keeps its original fields.

## Checks

```sh
cargo test --release --locked -p cli --test audio_mix
python3 -B -m unittest authoring.test_journey_reel authoring.test_journey_stills \
  authoring.test_journey authoring.test_parallel_delivery
python3 -B -m unittest \
  authoring.test_media.RenderedEvidence.test_case_values_in_an_unfilmed_tail_match_the_check \
  authoring.test_media.RenderedEvidence.test_journey_reel_keeps_exact_pixels_across_a_gap \
  authoring.test_screens.Pictures.test_journey_stills_match_native_pixels_across_levels
```

With a renderer and FFmpeg, a two-frame cut and two stills both
reported the second flag when the manifest listed it first. The flags
changed together 58 ticks after the last picture. The expected flag
deliberately differed and the case failed its check. In the full castle
trial the final case result was `crowned`. The two builds agreed on
all 14,346 replay states, the cue log and the six sampled 1080p frames.
