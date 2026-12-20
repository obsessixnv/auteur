# 0306 · Show the cover while loading the game

20 December 2026. A player launching a large campaign can spend several
seconds looking at the desktop. Launching another copy then makes both
copies slower. Give the player a window early and keep that same window
through the handoff to play.

## Decision

`eng play` and `eng build` accept an optional `--cover FILE.png` and
`--title TEXT`. Projects opt in with a project-relative `cover` and their
existing title. The PNG passes through the panel decoder, with a 16 MiB
file limit, at most 4,096 pixels on a side and 8,388,608 pixels in total.
A packaged cover is part of the checked inventory. Require the runner's
opening-window marker when either option is present. Ignore both settings
in verification and film. Keep ordinary launches synchronous.

After package checks and cover decoding, a scoped reader imports the
world or campaign. The window polls for one result. Rules, checkpoints,
input, subsequent recording and its completion stay on the window thread.
During import discard transient input. Held controls are still live at
play time. Closing the window during import waits for the reader to exit.
With sound enabled, opening early can open the audio device even for
a game whose eventual bank is empty. Use `--audio off` to avoid that.

Draw one unlit picture on its own layer. Fit the whole image in the
window. Start collecting [warmup samples](0298-window-drawing.md) only
when the world arrives. Keep the cover over the opening draws and remove
its camera and geometry together at the first playable update. Do not
advance the simulation or add an extra opening level. Loading rules and
preparing graphics on the window thread can still delay a redraw.

## Evidence

With `--pacing summary`, `pacing cover first_update_ms` measures time from
engine entry to the first loader poll. See the [startup boundaries](../../authoring/AGENT.md#measure-the-window).
Only a window capture can confirm visibility. On a private KWin display
a capture that completed 2.9 seconds after launch showed the cover for
the detailed orchard. Play became available at 33.5 seconds in that
run under load. This is a responsiveness change. The cost of importing
a world and preparing the graphics still matters.

All eight window cases passed on Linux, including the saved seek and
input comparison with and without a cover. Both packaging cases, 105 CLI
unit tests, 162 render unit tests and six authoring workflow tests passed.
A render regression test runs twenty extraction passes before the world
arrives and checks the hidden materials are still sampled once.
