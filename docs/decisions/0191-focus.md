# 0191. Pull focus within a shot

Provisional, chosen unattended.

In Vesper Keep the Cantor's hands pass in front of her eyes. Beyond the face, a great wheel keeps turning. All three planes occupied the same narrow frame and carried equally sharp ornament. The framing point sits inside the head and can be quite far from the moving eyes. The camera operator needs control over what reads clearly while following the choreographed path.

## Authoring

```text
value.rack 2.1
value.iris 0
world.focus rack iris
```

The first name supplies the distance along the optical axis in metres. For a moving subject take the dot product of its offset from the camera with the normalized view direction. Measure to the visible surface. The second name supplies the entrance pupil diameter in millimetres. Try 12 for a slight softening or 32 on a close portrait. Both values must exist. Rules can animate them independently of the view and a director can lock the binding.

The renderer clamps the distance to 0.05–10,000 m and the diameter to 0–64 mm. Zero diameter bypasses the pass and frees its working images. Keep that setting for gameplay and test the first tick after skipping a shot. An omitted binding also bypasses the pass. Judge keeps its ordinary picture.

## Drawing

A fixed blur ignores the changing distance between a face and the camera. A temporal autofocus could select the passing hand and make a seek depend on the preceding shots. Instead [the lens](../../crates/render/src/style/focus.rs) derives a focal length from the projection and a 24 mm virtual frame height. With all lens distances in millimetres, the radius of a distant point in pixels is `height × diameter × focal / (48 × (distance − focal))`. Multiply by `1 − distance / depth` for the actual surface. Negative radii identify the foreground. Limit the absolute radius to one eightieth of image height, bounded between 4 and 22 pixels.

[The shader](../../crates/render/src/style/focus.wgsl) reduces linear HDR colour and signed radius at half resolution, retaining a nearby silhouette. Forty-five area-weighted samples of a disc accumulate foreground and background separately. Recombine both at full resolution before bloom and tone mapping. Preserve the full-resolution sharp centre and draw the HUD and subtitles afterwards. Three half-size RGBA16F surfaces use about 11.9 MiB at 1920 × 1080. Each view is independent. The approximation cannot recover what is hidden behind opaque edges. Transparent particles use the depth of the surface underneath them. Check for bright rims and stair steps on fine wires.

## Checks

Run `cargo test --release --locked -p store focus` and `cargo test --release --locked -p render --test focus -- --nocapture`. [The optical chart](../../crates/render/tests/focus.rs) has bars at 1.25 and 5 m at an odd output size of 577 × 325. Retain at least 95% of the contrast on the selected plane and at most 72% on the other. The near and distant settings must exchange sides. Require an exact image after closing the iris, seeking and removing the binding, plus identical caption pixels. A skipped graphics check leaves that adapter untested.

The validation adapter measured 37.1 and 38.6 units of contrast on the two sharp planes. Focusing on the other plane reduced these to 12.0 and 11.9 in both balanced and PBR. The integration case holds on the eyes through the question, opens the depth of field as the mask separates and cuts back to a sharp input camera.
