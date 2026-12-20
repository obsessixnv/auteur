# 0062. Report live counts and warn when a caption clips

**provisional, chosen unattended**

A rule had collected all three fireflies in the first author's game.
The pictures and score agreed. The count from the loaded file stayed
at 208 even after the rule had removed 30 pieces. Both interfaces now
use the kernel's current structure for bodies and joints. Intents
and fixed values still come from the director.

Three authors only saw missing letters in a preview. Let `status`
return an extra line such as `clipped hint length 12 fits 11` alongside
the full button or field. A field intentionally scrolls to the end and
can keep more text than fits. An error would prevent that use.
[The drawing code](../../crates/render/src/controls.rs) now supplies
the character count and limit to the command. No graphics adapter or
additional frame is required. The check cannot detect occlusion of
world labels. The guide gives a clearance calculation for those.

[The regression](../../crates/cli/tests/m4.rs) changes the live count
from two to one to three, moves and turns a static box, replaces the
outcome twice, and compares one exact fit with one truncated button
through both protocols.

Undo the optional warnings by removing the `clipped_caption` call
in the MCP status handler. Keep the live counts.

The Night 3 rerun showed a second use for the file total. Sift checks
the original 514 pieces after some have already left the scene.
Keep `bodies N joints M intents I` as the live line. Where either count
differs, follow it with `loaded bodies N joints M` from the last
accepted file. The original black-box runner passes unmodified.
[The expanded check](../../fixtures/spread2.py) requires exactly 514
loaded at both samples, 482 live after 32 removals and two live after
512. The MCP and line protocol checks require one unambiguous live
line and verify the source count after both removal and creation.

Undo the second line by removing the conditional loaded-count output.
The Sift compatibility test will detect the loss of that information.
