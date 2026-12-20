# 0292 · Clip lit local mist at the lens and visible surfaces

20 December 2026. Extends the ground mist and halo pass.

Castle Ilex needs light behind a guard without losing the outline of his sword on the near side of the door. Increasing global density obscures the approach. A transparent plane shows its edge as the player comes through. A point halo depends on the fixture and has the wrong proportions for an opening.

## Local mist

Give a free world ID a `mist_volume` and a centre in `position`. The [author guide](../game-author.md#lighting-and-motion) specifies the units. These static ellipsoids share the fog switch and need no physical body or light. The architecture compiler also accepts `mist_volumes` and checks IDs against the rest of the drawing.

Transform the normalised camera ray by the inverse radii. Let *t* measure distance on the resulting unit-sphere ray from the point nearest its centre. At that point let *a* equal one minus the squared radial distance. Reject misses. Clip the chord from −√a to √a at both the camera and the nearest opaque depth. The peak extinction falls as (a − t²)². Evaluate its integral

```text
F(t) = a²t − 2at³/3 + t⁵/5
depth = density × (F(end) − F(start)) / length(scaled direction)
opacity = 1 − exp(−depth)
```

Multiplying linear colour by radiance and opacity gives the premultiplied contribution. A conservative projected sphere bounds the work for each of the 16 slots. A camera inside one may require the whole screen. There is no ray march or history buffer.

Draw over the ground layer and under the lamp halos. Use increasing stable ID order to keep overlaps predictable on a turn or cut. This approximation cannot reproduce depth ordering from both ends of a corridor. Transparent particles and panes drawn later do not shorten a chord. Author the light in the air directly. The pass neither traces shadows to a light source nor illuminates surfaces.

## Checks

In the 384 × 216 GPU fixture the bright ellipsoid must affect 2,300 to 15,999 pixels, leave an intervening wall and a view facing away unchanged, and give centre red within five levels when the lens and a clipping wall separately bisect it. The full chord must exceed the half by at least five. A second fixture checks all 16 centres and complete removal with fog disabled. Check reloads, a camera cut and the combination with wind mist and halos.

On an RTX 3060, PBR and Balanced each changed 5,968 pixels. The sampled red levels were 2 dry, 130 clipped, 175 full and 131 from inside. All 16 centres drew. The 735 states of a recorded fight up the Graft Stair matched with and without four local volumes and a revised sky. One run under load exceeded the 250 ms rule deadline at tick 694. A repeat with the same build and deadline matched through tick 734.
