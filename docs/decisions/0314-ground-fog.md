# 0314 · Let the air clear above the valley

20 December 2026. A uniform fog that separated the bridge from the far
cliffs also hid the dark side of the tree above the roofs. Reducing the
density exposed the tree and brought the valley floor forward. The
existing wind layer introduced moving patches. The scene needed a
stable bank below the skyline.

## Decision

An optional presentation field describes still, low air.

```text
world.fog .701 .761 .858 .0063
world.ground_fog .701 .761 .858 .0103 2 8
```

The six values are sRGB, density per metre, base elevation and taper
thickness. The taper starts at full density at the base. It falls
linearly to zero at the top. Below the base the medium is uniform.
In this example the taper spans elevations 2 to 10 m. The existing
distance fog applies at every elevation.

In the PBR and Balanced depth pass, integrate the density fraction
along the world ray from the lens to the nearest opaque surface.
Split the ray where it crosses either plane. A full segment contributes
its length, a taper segment its length times the mean density fraction
at its ends. Their sum is the equivalent distance in full fog.
Transmission is `exp(-(density * distance)^2)`. A horizontal ray has
constant density. Compute the integral without dividing by the slope
unless the ray crosses a plane.

Use the same full-screen draw as [moving mist](0170-mist.md). Compose
the still bank over the opaque colour, then the moving mist, then the
[local volumes](0292-local-mist.md) and halos. The bank takes no local
volume slot. Sky pixels can receive air along the unobstructed ray.
Like mist, it also covers unlit opaque surfaces. Transparent effects
and the interface draw afterwards. This is a layered approximation.
There is no multiple scattering or separate attenuation of each
transparent fragment.

The fog switch controls the whole stack. With the new field absent,
leave existing scenes alone. Linking density to an individual mesh
would let adjoining surfaces at the same point see different air.

## Evidence

Run `cargo test --release --locked -p store --lib` for ownership,
round trips, rejection and unchanged simulation. Run
`cargo test --release --locked -p render --test mist -- --nocapture`
on a graphics adapter. Test the same integrated distance over a
shorter ray in full fog, both directions across a taper, each plane in
isolation, combined layers, cuts, removal and the fog switch. The
paired red samples must agree within three levels on an eight-bit
channel.

On the RTX 3060, PBR and Balanced gave red levels 2 clear, 94 across
the shorter ray, 94 at mid-height and 177 in full fog. Both diagonals
and their horizontal equivalent gave 97. At the two boundaries the
values were 164 and 11. Both matched their uniform equivalents exactly.

All 99 store tests and five GPU mist tests passed. A game with the
field absent kept all 735 state hashes, 323 sound cues and six
1920 × 1080 frames from the preceding renderer, pixel for pixel.
