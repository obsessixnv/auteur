# 0031. Testing games through the author interface

**provisional, chosen unattended**

Keep the second spread in `games/`. A stand-alone Python test starts a
fresh `eng live` twice per scenario, using only the world, rules and input
files. The test reads the same status, sound events, hashes and body queries
available to authors. It has no import from the engine. A CI step runs it
before the Rust suite so the games have their own result.

The scoring unit is a change required in any core crate to build or test
the four games. For this run, compare the crate tree with the one in
`4a382e5`. The item 14 author interface is available to every game.
Reversible design choices in individual games, including the Hoist
shared keyboard mapping and Echo's pitch sequence, live with that game.

Undo the test placement by moving the runner and changing its one CI step.
No game depends on the runner.
