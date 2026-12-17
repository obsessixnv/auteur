# 0196. Measure the focus of a recorded shot

Provisional, chosen unattended.

The Cantor is in the middle of a frame, with a clear line of sight to both eyes. The focal plane can still land on the fingers in front of her face. The [framing probe](0184-lens-angles.md) already knows the exact camera and the requested point on its subject. Evaluate the [same lens](0191-focus.md) without drawing every frame.

## Use

Give `framing` a `--lens-height` in pixels to record the nominal blur radius at the target. An optional `--max-blur-px` sets an inclusive integer radius limit of 0–22 pixels, using 1080 pixels tall if no height was supplied. The MCP operation uses `lens_height` and `max_blur_px`. Existing commands that request neither retain their original fields.

Aim the probe at the detail that should be sharp. The body origin of the traveller's hood is near his neck. His left eye is at `body:102@-.02986,.161586,-.100409` on that body. Use the same height as the film, account for the local offset and look at the worst frame before moving the camera. The check uses the geometric point even if something blocks it. The usual obstruction and viewport checks still apply.

## Measurement

For each on-screen target, [the renderer](../../crates/render/src/framing.rs) projects the offset from the eye onto the normalized camera direction in metres. A radial distance would incorrectly defocus off-centre points in the same focal plane. A rotation through a quaternion also introduced a tiny nonzero error in an exactly aligned shot. The scalar projection does not need that intermediate rotation.

Look up the two bound scene values at the current tick. Apply the same clamping, focal length, distant radius and sample limit as the shader. The radius is the absolute value of the signed circle radius in display pixels. The [native table](../../crates/cli/src/framing.rs) appends `depth_m focus_m pupil_mm blur_px` only when requested. An unbound lens has zero distance, pupil and radius. A closed iris retains its distance. Skipped and offscreen samples carry no numbers. [The authoring report](../../authoring/framing.py) identifies the first violation and worst measurement, including tick, level, local time and hash. It also counts qualified samples and frames with an open pupil.

This estimates the size of the blur disc from geometry. A soft texture, foreground occlusion, motion or poor lighting can still hide a feature. Inspect the printed image.

## Checks

Run `cargo test --release --locked -p render --lib framing` and `python3 -B -m unittest authoring.test_framing`. The native fixture checks an off-axis point, the cap at two image sizes, a closed pupil and an offscreen point. The project fixture slips focus for one frame while the camera and every ray stay fixed. Require the exact offending tick, successful filtering and the same result through MCP for a saved scene.

The summit rehearsal covered 147 frames of the reverse shot. At 1080 pixels tall, the older shared correction for both faces put the left eye as far as 0.514 pixels out of focus. Removing the glass-radius correction on the traveller's metal mask brought the maximum down to 0.143 pixels for the left eye and 0.120 for the right. The glass correction stays on the Cantor's sockets.
