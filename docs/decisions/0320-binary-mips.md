# 0320 · Filter power-of-two maps on their exact texel boundaries

20 December 2026. Affects texture preparation during scene load and texture packing.

## Why

The character and stone maps in Castle Ilex often measure 1,024 or 2,048 pixels per side. The general box filter handles a source pixel that straddles the boundary between two output pixels. On these maps that split never occurs. The filtering work still shows up before the first playable frame.

## Preserve the original pixels

Keep decoding the original scanline in order and accumulating its prefix sums in double precision. For a level with width *w* and height *h* from an image with dimensions *W* and *H*, the footprint has *W/w* columns and *H/h* rows when both source dimensions are powers of two. This includes a single column or row. Add the difference of the two boundary prefixes for every row of the footprint. On its last row, divide by the number of source texels using an exact reciprocal, encode and clear the sums.

The general path multiplies a boundary by *w*, each row by *h* and divides the total by *W × H*. These factors only shift the exponent on this grid. All nonzero values are safely inside the double precision range for the supported maps. The order of the prefix differences and vertical additions stays the same. Keep the fractional path for every other size, including even dimensions that halve to odd ones. Both paths sample the source at every level. Cascading through previously quantised levels would change normal directions and roughness.

A normal-length lookup table and decoding in pairs cost more complexity without a repeatable advantage over the separate row pass.

## Verification

The unit test compares every byte with the fractional filter on square, narrow and single-texel axes. It covers the three material maps, RGB and RGBA output and opposed normals. Existing independent area and colour transfer tests remain in place.

A separate release harness alternated old and new filter order on the same bytes. It tested each width from 1 to 48 with each height from 1 to 31, then nine larger shapes through 2,048 square. All bytes matched. Across three passes on this machine, the median time ratio on the five power-of-two shapes was 0.69. This measures the CPU filter alone. Loading a game also includes decoding, staging, GPU work and compiling rules.

On the full Graft Stair run the old and new engines produced the same six 1,920 × 1,080 PNGs byte for byte. The 735 state hashes, watched trace and 323 cue records also agreed.
