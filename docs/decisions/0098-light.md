# 0098. Light a scene from its sky

**provisional, chosen unattended**

Keep the established pictures as `--render judge`, the default.
Offer the same camera and physical materials to film and play with
`--render pbr`. The two options only affect the renderer. The host
and each guest can choose independently. No mode or lighting setting
belongs to the simulation or to a rule. The original film checks
remain in force, including the comparison of two settled pictures
on this machine. Use fixed samples, no jitter and no history in
the new mode too.

In the PBR mode, light surfaces from the sky seen by the camera.
Diffuse light depends on orientation. Reflections should grow softer
with the surface roughness. Use the existing linear metallic and
roughness data, tangent-space normals and sRGB colour. Reduce constant
ambient fill to leave room for the sky. Use a warm directional key,
the existing shadows, distance fog, HDR, an ACES tone curve and
screen-space ambient occlusion. Add spatial bloom before the tone
curve and smooth high-contrast edges afterwards. The two optional
Bevy packages for those last operations are absent from this checkout.
Keep the GPU passes in the render crate using the existing pipeline
and local shader sources.

## Pass tests set before the first full run

Use at least twenty distinct seeded starts, inputs or views per
behaviour. Preserve every failed seed.

1. Prove the three maps have separate visible effects in the new
   mode using the original asset gate controls and thresholds.
2. Remove each light or effect in turn on the same scenes. Look
   for directional light on unlit faces, highlights on a glossy
   surface, occlusion where surfaces meet, soft light outside a
   bright feature, reduced stair steps at a contrast edge and
   distance-dependent haze. A difference in a serialised camera or
   a single changed pixel cannot pass. Require at least 16 affected
   pixels per test at 384×216 or above. Check the direction of change
   where it has a physical meaning.
3. Film varied inputs twice, compare decoded frames exactly, and
   compare the whole exposed simulation trace against a windowless
   run for each. Check the previous judge mode on the same machine.
4. Inspect the new film, compare it against its written brief with
   the reference judge and report frame time including the first
   picture. Include the same shot in the earlier mode. The existing
   40 ms film budget is a separate measurement. Keep overshoots
   visible. The 1080p performance test belongs to C4.
5. No new dependency. Bound each short GPU probe to 180 seconds
   and each full film to ten minutes.

Undo by omitting the new render option. Removing its camera setup
and plugin leaves the original stage, sources and simulation intact.

## Test what reaches the eye

[The source](../../crates/render/src/style.rs) selects the fixed
sky, direct illumination and camera. Each camera gets its own choice.
A graphics adapter offering fewer than five storage textures per
shader stage cannot run the ambient occlusion plugin in this Bevy
version. Report that error on PBR cameras. A shader that failed to
compile cannot count as a stable picture.

The [probe](../../crates/cli/examples/lighting.rs) uses a dark wall
80 m behind a small stage. A tilted card on a black panel creates
highlights. Two balls, a ledge and an upright give shadows, creases
and edges. One ball drops onto the floor. Vary its release, finish,
camera and card orientation from the seed. Repeat the same poses
and frames after removing one effect. The Rust `PbrSettings`
switches let the probe isolate each pass. The CLI enables all of
them together.

[The first run](../milestones/night-5/light/fringe.txt) found a
fringe in 18/20 trials. A bright gold edge and grey wall can have
nearly equal display luma. Interpolating their linear RGB values
made a lighter stripe where the colours mixed. For this final
anti-aliasing pass, interpolate coverage in sRGB. Leave the lighting,
reflections and bloom linear. The [new results](../milestones/night-5/light/lights.txt)
also check the individual contact areas below each ball. Keep the
original thresholds and the flat background control.

Keep [the irradiance and reflection maps](../../crates/render/src/style/ibl.rs)
in linear half-float texels. Build them once per process from the
same direction function as the visible sky. Compare with a separate
integral over 65,536 directions. At each of 24 sample directions,
compare the mirror, diffuse, gloss, satin and matte responses. Test
orientation separately at the sun. The convolved image is a local
graphics calculation. It needs no service, key or asset recipe.

Use `--render pbr` when starting an agent session for the new light
in live and MCP film and review. Append the mode to the view in the
review facts so a director decision refers to the version shown.
Keep previous judge records unchanged. To undo, use the default
session. No generator or subscription required.

## Painted detail in motion

The first edge test measured pixels that changed and a reduction
in total edge energy. It did not establish that each pixel improved.
A [separate camera test](../milestones/night-5/round-2/maps/README.md)
exposed flicker inside the painted lettering on 21 of 24 takes.

Use area-integrated mip levels when physical lighting sees a map
from a distance. Calculate each level from the full-size image.
Average colour in linear light and unit normals as vectors, then
normalise the mean. Average squared perceptual roughness before the
shader's floor and average metallic values directly. Preserve single
level linear sampling for an explicit `minFilter` of 9729, and for
the original judge renderer. No new import format, dependency or
simulation input. This choice is provisional, chosen unattended.
Undo by removing `kind.add_mips` from the physical texture upload.

Keep the critic's 24 seeded pairs and the original measurements.
Require fewer than 16 brightness swings of 40 levels within each
sign pair. Protect letter contrast and the correlation with the
source artwork. Reject deliberately blurred titles. Keep the 180
second short film budget and show any 40 ms per-frame overrun.
