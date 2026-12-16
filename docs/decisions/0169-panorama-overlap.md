# 0169. Join the ends of a full sky

Provisional, chosen unattended.

Looking back along the causeway revealed a vertical line over the player's hood. The sky had a strip of faint cloud on its left edge and almost black sky on its right edge. Interpolating the two edge pixels still left a step across the surrounding clouds.

A `360` horizon can end with `blend 8` to overlap eight degrees on each side of the rear meridian. The width must be greater than zero and at most 30 degrees. A half panorama already reverses at its edge and cannot take this option. Omitted widths leave existing files and sampling unchanged. An edit changes the recorded world field and invalidates the sky, diffuse light and reflections together. It never writes the PNG.

In the overlap, two coordinates travel in the original direction. Each coordinate has a quadratic falloff in speed toward the end of its strip, meeting the untouched region at full speed. Their smoothstep weight reaches one half at the join. The source image and cap projection stay the same. A sky with separate buildings or text at its two ends can show both in the overlap. Prefer an already continuous panorama for those scenes.

## Checks

Run `cargo test --locked --release -p store --test textures` and `cargo test --locked --release -p render --lib style::sky`. An extreme synthetic join changes from 255 to at most 5 red levels between rays at ±0.1 degrees. No tenth-degree step across the blend may change red by more than 4. Samples beyond the band must match exactly.

The 1,280 × 1,080 Vesper portrait used a 38° vertical field of view, looking from (0, 1.21, −3.22) to (0, 0.93, 0). For each column 590 to 661, sum the absolute change from the next column across RGB in the first 84 rows. The strongest step measured 634 with the original sky and 40 at eight degrees, below the target of 100. Four and twelve degrees measured 60 and 30. Eight degrees leaves more unaltered cloud than twelve. With the optional control off, the encoded picture matched the previous engine byte for byte. All four settings produced identical state logs.
