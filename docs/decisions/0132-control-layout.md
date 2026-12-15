# 0132. Inspect controls on the recorded picture

Status is provisional, chosen unattended.

A player reported a confusing counter after serving a sixth star. A search for the full caption could not locate it in source. Rules assemble numbers and words at runtime. Observe the actual controls on the resulting picture before searching for the issuing rule.

Add an opt-in `--details layout` campaign trace. Preserve earlier trace formats byte for byte. Extend the interface trace with logical rectangles, seat, hover, active state and encoded button captions. Omit field prompts and values. A button can still contain arbitrary player-provided text, so treat recordings and reports as private input.

The CLI and project MCP tool repeat the input prefix without drawing a frame. Compare every state, control ID and clipping warning against the normal trace. Search by substring or position. Group consecutive identical observations per control, splitting them on stage or local-clock discontinuity. Intersect returned intervals with the observation times from an imported playtest if its input digest still matches. Time alignment alone cannot prove identical pixels or where a person looked.

Check at most 128 simultaneous controls and return 24 intervals by default, up to 100. Count all matches even when the response is truncated. The player server never receives these data. World meshes, projected text, subtitle placement, dialogue panels and unregistered art still need visual inspection.

## Test a projected body center

The second player trial of Comet Café identified a star entering behind a counter. A caption check alone cannot find this. With `--body`, replay the spatial interval and reconstruct the target including moved static bodies. Check the stage, local clock, camera and state against the reference at every sample. Reuse the sightline projection and count only on-screen centers inside control rectangles. Refuse an interval across distinct levels where the same numeric ID may belong to another object. Mesh outlines, transparency, the depth buffer and the actual rendered silhouette remain outside this check.

## Attach feedback to one control

The optional CLI export joins the rule request trace, layout and actual screenshot on the same project stamp and picture. Only name a rule when it issued the matching request in the same stage. Show the definition range. Helper calls can be deeper than this issuing rule. Keep the command available for users who prefer the terminal.

The local page lets a reviewer select controls and save a comment. A note has no authority to alter source or expectations. Reconstruct the selected control from the project, check its issuer and any clicked point, and verify the recorded state. Ignore the suggested shell command in a downloaded file. The note reader does not render pixels. To verify the original screenshot separately, compare its digest with an image exported by `screens` for the same picture. A live text field is still visible in a screenshot even though the text report omits its contents.
