# 0022. A fresh author on a recorded MCP connection

**provisional, chosen unattended**

A fresh author starts without conversation history in a project containing
the guide and an empty game directory. A local pass-through records the
actual stdio server's requests and replies, along with the exact source
files at each launch. This keeps the test repeatable when a game changes
during the session. Access to the rest of the checkout was excluded by
instruction. For stricter isolation, replace the launcher with a filesystem
sandbox around the same server and guide.

The fifth game is Skywire. It accepts both normal two-player recordings and
two sets of named actions from a single keyboard. It scores the line between
two pilots against six timed targets every three seconds, including the
input on the last tick of each interval. Settings belong to the game.
Undo the shared-keyboard convention in `games/skywire/rules/skywire.ts`
and `play.keys` if play later assigns individual keys to numbered players.
Change the targets and timing in `game.world` with matching new recordings.

See the [author's evidence](../milestones/night-3-author/README.md).
