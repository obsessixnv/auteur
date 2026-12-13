# 0094. Compare a film with a reference

**provisional, chosen unattended**

No images or instructions were present in `docs/look`. Keep three
agent proposals in separate folders. Each has a prose brief with
colours and numeric bands frozen before the first film. They do
not speak for the director. When the director supplies pictures,
use all reference pictures in that folder with its `look.md`.

Measure every decoded frame, in order, at the same 256 × 144 grid.
Use the full image, including borders and titles. This makes framing
matter. A square image occupies the same sampling grid as a wide
one. Compare the following four features.

| Share | Measurement | Difference that spends the whole share |
| --- | --- | --- |
| 40% | Distances between representative sRGB colours in Oklab, including coverage | 0.20 |
| 20% | Exposure in stops from mean linear Rec.709 luminance relative to 18% grey | 1.8 stops |
| 20% | Contrast as 95th minus 5th percentile of sRGB luma | 0.45 |
| 20% | Detail as percentage of interior pixels differing from the mean of four neighbours by at least 9 luma levels out of 255 | 20 percentage points |

Apply a linear penalty outside a band or from the reference value.
Compare an entire frame with one reference at a time. Pick the best
whole match. The film score mixes the mean across all frames (80%)
with the mean of the weakest 5% (20%, rounding the count up). Show
the worst frame separately. A short flash should be easy to find.

Use FFmpeg already used for film assembly. Read local PNG film
sequences or MP4 files and local reference images only. No generator
or model is part of judging. Require a written comparison by the
reviewing agent before combining scores. Keep the measurements
and the agent's mark separate and print the reasons for both.
The combined score is 70% measured resemblance and 30% agent
assessment. It is not approval, a preference or a change to the
director's scores. Refuse a stale assessment when film, targets
or method have changed.

## Pass tests set before scoring

1. Across 20 varied scenes require an exact self match. Independently
   perturb palette, exposure, contrast and fine detail. Require each
   associated score to fall. Reject a missing reference, missing film,
   a gap inside a frame sequence and a stale or empty review.
2. Run the actual command on 20 generated reference and film pairs.
   Locate an inserted wrong frame and include every frame. Verify
   the same input produces the same report. Compare an encoded
   clip and a frame directory.
3. For each of the three proposals, inspect the actual pictures,
   report a reasoned comparison with its description and honest
   shortcomings. Compare all three against all three briefs. The
   brief with the highest numeric score need not be the best fit.
   Preserve disagreements. Compare the simulation traces during
   filming and windowless playback.

Undo by omitting the `eng look` command and retaining the original
films. The judge reads completed pictures independently of the engine.

## Round 1 review

A critic supplied an MP4 with two tracks. The first showed a sample
asset while the default video was black. Verify a single video track
apart from cover art before decoding. Use FFprobe from the existing
FFmpeg installation for MP4 input. This machine's FFprobe reports
GPL-3.0-or-later. No package is bundled or linked. Without FFprobe
the PNG inputs still work.

Refuse punctuation, repeated filler and notes with fewer than three
distinct words of two or more letters. A human or an independent
agent must still check whether the reasons are sound. The score is
a comparison and cannot stand in for director approval.

Undo the selection policy in `look/decode.rs` and the minimum note
check in `look.rs`. Both are provisional, chosen unattended.

Compare colours at their visible opacity. Reject nonopaque samples
instead of letting invisible RGB earn points. For a striking example
of a gap in the four features, flip one frame vertically. The four
scores survive unchanged. Keep those published scores comparable and
report a separate warning. Pool mean RGB in 16 × 9 tiles and compare
both axes and a half turn with the closest reference or both adjacent
frames. Report a candidate when mean absolute channel error starts
above 5, falls below 2.5 and improves more than threefold. This can
miss an unfamiliar image or an almost symmetric scene.

Make the film writer refuse an output directory that holds pictures,
sound, video or highlight notes from a previous take. Otherwise a
short cut inherits the long cut's ending and possibly its soundtrack.
Leave the old take intact. Both policies are provisional, chosen
unattended. Undo by removing the orientation check and alpha test in
`look` or the take check in `render/film.rs`.
