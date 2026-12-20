# 0324 · Concentrate panorama detail on one distant object

20 December 2026

## Why

A moon a little under four degrees across spans about 43 pixels in a
4,096 pixel panorama. In the first view of Castle Ilex it can cover more
than 100 pixels of a 1080p picture. Increasing the entire strip costs
memory even in the featureless bank of fog behind the castle. A nearby
billboard moves with the player's position and can disagree with the
sky reflected by the armour.

## Projection

An optional `detail` after the panorama's optional `blend` names a second
PNG and three angles in degrees. Its centre has a heading relative to
the panorama, between −360 and 360, and an elevation between −90 and 90.
Horizontal field of view is between 1 and 120 degrees. Preserve the
pixel aspect ratio. A landscape image covers a smaller vertical angle.
Both files belong to the same `world.horizon` field.

Build a local camera from the sum of the heading and panorama yaw, then
pitch up about its right axis. The axis remains defined at the poles.
For rays in front of this plane divide the horizontal and vertical
components by the forward component. Multiply by the focal length in
pixels to find the image position relative to the centre. Apply the
detail once, including on a half turn with a mirrored background.
Bilinear samples beyond the edge are transparent. Decode the straight
alpha PNG, weight RGB by alpha in linear light and composite over the
strip before returning to sRGB.

## Cost and scope

The panorama keeps its current resolution when the detail is absent.
If present, raise the sky cube side to at least twice the inset focal
length, rounded up and capped at 1,536. Six RGBA8 faces take at most
54 MiB. A very narrow image can therefore contain detail finer than
the final sky. The source PNG has its own limits of 16 MiB on disk,
4,096 pixels on either side and 4,194,304 pixels total. No extra
render pass or per-frame overlay is needed.

Visible sky, glossy and diffuse light and indirect light use the same
directional sampler. Both image sources contribute to the revision.
Changing any inset angle invalidates the environment and baked light.
A scene without an inset retains its existing revision and bake key.
Packaging, scene locks and the dependency index follow the second
image. No body, depth value or collision plane is created.

## Checks

- Test orientation at the join and the pole, transparency, filtering
  at mixed alpha, and rays behind and outside the image.
- Reject unbounded angles, repeated detail clauses, a late blend, bad
  image data and asset paths outside the project. Preserve the original
  sky when a locked image is changed.
- Turn a green inset from the front of the camera to the rear. The
  same sky pixel survives 50 metres of travel. Turning the inset
  changes the reflected colour of a sphere. Reloading the plain sky
  restores the original frame.
- Change each angle with the same pixels and check the indirect
  light cache key. Inspect the package and ask the project index
  which level uses the inset.
