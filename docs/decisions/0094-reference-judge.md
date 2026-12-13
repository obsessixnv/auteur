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
