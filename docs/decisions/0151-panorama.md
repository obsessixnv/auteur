# 0151 · One landscape for the sky and reflected light

Provisional, chosen unattended.

A chase camera travels hundreds of metres and sometimes faces backwards. A flat backdrop has edges, moves relative to the camera and leaves the cab reflecting a different sky. A single angular image can describe the landscape at infinity. Moving objects and anything the player can approach still need their own geometry.

## Contract

`world.horizon models/dawn.png 180 .821 0` reads a local opaque sRGB panorama. The filename must be a single token. The same still PNG checks used by textured mesh imports apply. Source bytes are capped at 16 MiB, each side at 4,096 pixels and the whole image at 4,194,304 pixels. Alpha is ignored. The source is packaged, indexed by level and tracked by revision. A director can pin `world.horizon`, including the bytes at an unchanged path.

The horizontal span is either 180° or 360°. Half turns mirror onto the rear hemisphere, so a recognisable feature such as a lighthouse or the sun will repeat. Use a seamless full turn for unique surroundings. The centre faces −Z at heading zero. Positive angles turn toward +X. The eye row is a fraction measured down from the top of the strip. Each pixel has the same angular extent along both axes. Bilinear filtering crosses the seam of a full turn. A cropped strip continues into the mean colour of the nearest edge over 0.25 radians. Each pole converges to one colour.

The first PBR view builds a cube of up to 1,024 pixels per side, at most 24 MiB for six RGBA8 faces. The diffuse irradiance and roughness mip chain use the same direction sampler. They filter in linear light. The current view reuses these maps until the source pixels or projection change. A new landscape can add work at a cut. Shadow direction, direct sun and exposure remain independent. This is a low dynamic range source. It cannot provide the intensity or dynamic range of the sun. The comparison renderer keeps the existing painted sky. The kernel receives no new geometry, rule input or clock.

## Checks

Run `cargo test --locked --release -p store --test textures`, `cargo test --locked --release -p render --test lighting -- --test-threads=1 --nocapture` and `python3 -B -m unittest authoring.test_project.Workflow.test_panorama_dependencies`. Check that the GPU actually drew the pictures. The lighting test turns a red and blue sky through 180°. The centre of a sphere responds to the hemisphere behind the viewer. Translating the camera leaves an unobstructed sky pixel unchanged. Cutting back to the first sky and then the original scene restores both entire frames byte for byte.

In a 1,024 × 576 vehicle study on an RTX 3060, two four-view PBR runs took 2.76 and 3.19 seconds with a 2,172 × 724 sky. The same run with the default sky took 2.61 and 2.70 seconds. Both custom runs produced identical PNGs. The four state hashes agreed with the original study. These are whole process times including startup and PNG writes, measured under other build activity. They do not predict game frame rate.

Omit the field to restore the built-in sky. Remove the field before opening a scene on an older engine.
