# 0197. Inspect one shot inside a continuous playthrough

Provisional, chosen unattended.

An actor may enter in the sixth level of a recording. Asking for an eye position earlier can select an unrelated body with the same number or stop the replay because the body does not exist. Rehearsing only the last room also loses the state and camera handoff from the stairs.

## Contract

On the authoring CLI, combine `framing --recording play.log --hashes play.hashes` with `--start`, `--end` or both. These are inclusive, absolute tick numbers. Omitted bounds default to the beginning and end of the recording. Every recorded hash must match, even on the first frame after the interval.

The native `--window FIRST:LAST` argument is separate from the replay bounds. The probe writes a skipped row with its hash outside the selected window. It never reads a level-specific filter or resolves the target there. Within the window the [usual measurements](0177-framing.md), [angle limits](0184-lens-angles.md) and [lens checks](0196-focal-plane.md) apply. A target missing from a measured frame still fails. Case reports and their MCP equivalent retain their existing interval semantics.

## Verification

Run `cargo test --release --locked -p cli --test framing` and `python3 -B -m unittest authoring.test_framing`. The two-level fixture follows a static mesh for two pictures, removes it on exit, and checks all eight states against an ordinary replay. The project fixture checks bounds and changed hashes outside the shot. An interval with no measured samples cannot pass.
