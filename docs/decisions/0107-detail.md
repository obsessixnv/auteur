# 0107. A second mesh when an object appears small

**provisional, chosen unattended**

Let a rigid model recipe opt into one lower level with `lod N P`.
N is a triangle budget smaller than the accepted mesh. P is its
screen size in pixels. Build the alternative locally from the
checked model using the existing reducer. Refuse an impossible
budget. Both versions use the same material, dimensions, origin
and physical state. A change to this choice must respect the same
director locks as any other part of the recipe.

For a perspective view, project all eight corners of the transformed
local bounding box. Keep the original geometry if the largest
screen dimension reaches P or the near plane intersects the box.
Use the actual output height and current vertical field of view.
No history. A repeated picture or a seek must not depend on which
side of the changeover the previous camera occupied.

## Pass tests before timing

- Require a million source triangles on screen throughout a 1920
  by 1080 camera tour. Report both the source and selected counts,
  based on actual index buffers. Exclude the scenery from the
  million. Check the visibility of the models independently. A
  fleet entirely outside the view must fail.
- Count state update, placing the bodies, drawing, GPU completion
  and reading 8,294,400 colour bytes. After warmup, measure at least
  600 frames across 20 seeded perspectives. Require mean and p95
  within 16.667 ms on three runs. Report slower individual frames
  and keep the setup and film encoding times separate.
- Compare at least 20 matching pictures with and without the level
  change. Require a visible difference and mean absolute change
  below 3 levels per RGB channel out of 255. Inspect the worst
  picture. Confirm changes of level for individual moving views
  and compare simulation state with a run without drawing.
- Check empty scenes, removal, replacement, near-plane crossing,
  field of view and changes to resolution. Leave every previous
  import check, timing target and image comparison in force.

Undo by omitting the new recipe entry. Remove the model detail
module and the renderer's selection layer to retire this option.
No new dependencies.
