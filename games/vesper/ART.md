# Vesper Keep art sources

## Sky

The 360° panorama in [eclipse.png](eclipse.png) sits behind the world. The towers, walkable surfaces, skyward gates and characters have their own geometry. The lighting engine uses the sky for diffuse light and reflections. A horizon row of 0.668 puts the centre of the red disc about 19.5° above level.

The original image came from the built-in image generator on 16 December 2026. Its SHA-256 digest is `2827f6f433656f70d6fb14afb11a2bf6908aaf6319c58dd0e67c379b124fcb9f`.

<details>
<summary>Generation prompt</summary>

Use case: photorealistic-natural, production sky texture for a cinematic dark-fantasy video game. Make an extremely wide 3:1 borderless single continuous panoramic colour photograph of THE SKY, as seen from high in the Carpathians above a sea of freezing violet mist on the night of an uncanny red lunar eclipse. This will wrap around a three-dimensional world as a cylindrical skydome, 360 degrees wide. The entire middle of the image is sky. CENTRED EXACTLY HALFWAY ACROSS at x=50%, at y=50% from top, a single, perfectly round, small, RED MOON engulfed in a flesh-red rusty eclipse, old dark-red marbled rock detail on its surface, bright thin imperfect coral rim and halo of scattered light on the clouds. THE MOON DIAMETER IS ONLY FIVE PERCENT OF THE WIDTH OF THE PANORAMA, 15 percent of the height. It is behind very fine ragged horizontal strands of cirrus. Tattered banks of monumental swirling photoreal layered slate thunderclouds and shredded rain curtains lit from the left in indigo, slate blue, charcoal, pewter and silver, opening at the centre around a luminous shaft of red haze, subdued rose gold, streaked diffuse pale ivory gleams in the distant cloud gaps on both sides. A huge ocean of storm clouds in every direction with delicate baroque interplay of light and shadow, texture and wisps, majestic and genuinely unsettling. Upper part richly textured and midnight blue with a few almost invisible pinpoints of stars. At y=70 percent from top the horizontal band of low, cold fog mingles with extremely distant shadowy serrated mountain ridges on left and right; near the centre a lower notch, where the ghostly crimson light filters down from the moon to the distant valley mist. Everything in the bottom fifth is featureless dark, cold grey-violet fog and atmospheric depth. Distant landscape only, never any foreground, vertical trees or buildings. Far left and far right edges share the same cold blue overcast dark clouds, making a seamless wrap behind the viewer. Very high contrast and rich blacks but subtle lighting and controlled highlights of an epic old movie on 65mm film. Absolutely straight level horizon. No people, creatures, wings, statues, settlements, prominent peaks, structures, lights on ground, trees, water, objects, text, title, interface, letterboxing, borders, split-screen, fisheye or lens flare.

</details>

## Street surface

The streets use [Cobblestone Floor 001](https://polyhaven.com/a/cobblestone_floor_001) from Poly Haven, available under [CC0](https://polyhaven.com/en/license). The [materials](materials) directory contains the original 1K PNGs for colour, ambient occlusion / roughness / metalness and the OpenGL normal map. The original normal is a preparation input. Filtered pixels can fall outside the engine’s unit-vector tolerance.

To reproduce the normal map used by the game, run this from the repository root with a fresh destination.

```sh
mat=games/vesper/materials
cargo run --locked --release -p store --example tangent_field -- \
  "$mat/cobblestone_floor_001_nor_gl_1k.png" /tmp/vesper-pave.png 0.82
cmp "$mat/pave_unit.png" /tmp/vesper-pave.png
```

The pavement meshes, worn wheel paths and cast iron details are built by [stone.py](stone.py) and [keep_paving.py](keep_paving.py). Raised and recessed markings share the same texture coordinates as their surrounding stones.
