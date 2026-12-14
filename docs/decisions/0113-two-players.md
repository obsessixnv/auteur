# 0113. Two people at one keyboard

**provisional, chosen unattended**

A second player needs to be able to pick up a parcel, disagree on a
step and let go independently of the first player. A replay already
names the player on each row. Let the [key table](../../crates/cli/src/play.rs)
name that same player in an optional third column.

The default stays player one. A shared table can target any of four
players. An unbound controller button in a shared table does nothing.
Mapping it to a keyboard fallback could make the other player's
character answer. Keep the pointer, text editing and pause on the
existing path. There is still one selected controller. Network play
already gives a window one seat and rejects split tables. A builder
requires a numbered-key capability marker in a runner only when it
delivers such a table.

[20 input streams](../milestones/night-5/round-5/post/controls.txt)
compare keyboard actions, both supported controller decoders, a merged
pointer and a subsequent replay. A [moved game](../milestones/night-5/round-5/post/package.txt)
lost access to its author files. All 20 pairs won and all 20 solo
attempts were unable to deliver. Reproduce the portable test on Linux
with `python3 -B docs/milestones/night-5/round-5/post/control_game.py target/new-check PATH-TO-OLD-ENG`
using a previous levels-capable runner such as commit `8efe94f`.
No physical pad or human input was exercised.

Undo by keeping two-column key tables and removing the optional seat
from the binding reader and the extra build marker. No dependency added.
