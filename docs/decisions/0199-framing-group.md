# 0199. Check several subjects in the same shot

Provisional, chosen unattended.

On the Funeral Road, the traveller could stay centred while a close enemy's head left the picture. Moving the camera around the obstruction brought the head back but left a wooden post between the lens and the enemy's chest for two frames. To find both failures the agent needs three sightlines at the same instant.

## Contract

`framing` accepts a primary `--target` and an optional `--also` string containing one to five additional targets separated by spaces. The MCP argument is `also`. Each point uses the existing `look`, `body:ID` or `body:ID@x,y,z` syntax. Offsets rotate with the body. Two points on one rigid body are useful. Two spellings of the same point are an error.

Run the simulation once. Share the replay clock, camera, poses and rigid mesh index. Each sightline excludes only the body it targets. In particular a secondary subject can block a primary subject. The owner's geometry remains eligible for a `look` target. Use `--only` to narrow the mesh owners for all subjects. Limit each target to the existing fifteen rays per measured tick, with at most ninety in one picture. Preserve the [shot window](0197-framing-window.md) and level changes.

Without `--also`, the single-subject format is unchanged. With it, native output appends numbered columns for each point after the primary group. The authoring report keeps the primary measurements at the top level and adds `primary_passed` and an ordered `also` list with the other names, verdicts and measurements. Each point must have coverage and satisfy its own obstruction, screen and optional focus limits. The top-level `passed` also requires the shared camera movement limits. Neither a visible point nor an unmeasured one can excuse a failure elsewhere.

## Verification

Run `cargo test --locked --release -p cli --test framing` and `python3 -B -m unittest authoring.test_framing`. Compare each group with its own single-subject replay, including skipped and outside frames, a subject with its own mesh, an optional lens and both sides of a level change. Check the same interface against a saved project through MCP. A changed hash on either side of a selected shot must still fail.
