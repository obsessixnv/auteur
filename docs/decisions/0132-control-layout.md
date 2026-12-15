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

## Removed bodies and control bounds

A moved static body generates a position update. A removed one can leave no further updates, indistinguishable in a sparse trace from remaining still. Following the last known position can then invent an obstruction. The optional native `--details coverage` trace extends layout with all current static IDs and centers. Moving bodies already have full positions. Read both on the same picture. A missing target fails inspection immediately. This mode increases output on large scenes, so keep ordinary layout and spatial traces unchanged. Inspect at most 256 MiB of layout trace per request.

The single-picture report includes the level and local tick even when there are no controls. Use the same binary for the original and revised recordings. Rebuild before using `--body` with an earlier engine.

## Keep a screen clear across revisions

An intentionally crowded Comet Café passed the original seven cases. Control overlap and projected-center coverage are now opt-in extension checks. Keep policy with the game. A panel can intentionally cover the scene. Require samples, choose controls by ID and bodies by level, and count distinct pictures so hitting several rectangles at once has one meaning. Report up to eight hit pictures and leave each failing verdict intact.

Share an extra trace between required screen checks on one case. A separate trace preserves earlier reference columns including dialogue answers. Pass the input file used by the trial, which may be an edited probe. Check every state, raw input, camera, clock, stage, control inventory and clipping report before reading the layout. Calling the public layout query inside a required check would recurse through the case cache and could substitute the wrong recording.

## Revisit a comment after an edit

Ordinary `notes` verification refuses a changed project. With explicit `--against LABEL`, bind an unlabelled layout note to a saved version and verify it there before replaying the current game. Require the same engine, case, input bytes and check definitions. A different recording called `visitor` is a common trap. Never silently search for a similar caption or another control at the old coordinates. Compare neighboring captions, the clicked pixel and the current issuer. Return changed stage and local time explicitly. Do not copy earlier observation times into the revised control.

## Find a change between revisions

Provisional, chosen unattended. During a paired replay request the native layout trace on both revisions. Find the first change in the control records independently of the first changed state, scalar, dialogue or sound. Decode only that picture. Show at most eight differing controls ordered by name. A null record denotes an absent control. A null caption on a field protects its contents. Use `layout` to investigate more differences on either revision.

An engine that rejects the layout mode can still compare the ordinary traces. Mark whether layouts were checked and propagate run failures. Keep identical input and case requirements in force. If a changed recording prevents comparison, identify the affected take and show how to check it separately.
