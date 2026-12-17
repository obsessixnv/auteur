# 0203. Drive both ends of a visual span

Provisional, chosen unattended.

The [first version of spans](0154-visual-spans.md) allowed travel at the first anchor. The other end stayed fixed to its body. A cable between two sliding carriages needed an extra body just to move that end. A weapon trail connecting several recorded tip positions would need one extra body per sample.

Add `end_slide` to a mount with a `span`. It uses the same axis and value pairs as `slide`. Resolve the first offset in the parent frame and the second in the target frame, including travel, before taking a section of the curve. A single body can supply both frames. A missing value, missing body or collapsed span hides the part. Files that omit the new field retain the original fixed end.

The renderer takes all positions from the current snapshot. The game decides how long a sample persists and when to break a trail. Seeking backward, resuming after a pause and exporting a single frame all use the same rules. The inspector links values to both ends. The studio applies the authored values to the static view and reads the measured pose and length during replay.

## Checks

Run `cargo test --locked --release -p store --test textures -p render --test mount` and `python3 -B -m unittest authoring.test_project.Workflow.test_span_preview_dependencies_and_measured_length` with the matching engine.

Round-trip the binding and reject unknown values, axes, excess pairs and a drive without a span. Rotate the target a quarter turn, move its local anchor, then compare the shared midpoint and the far tip within 0.01 mm. Remove a value and restore the original pose. The studio fixture changes both travel and sag during playback. Its source preview, dependency report, replay and single-tick inspection must agree.
