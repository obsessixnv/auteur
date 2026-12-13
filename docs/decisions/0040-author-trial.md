# 0040. Measuring a first playable game

**provisional, chosen unattended**

A fresh author has a single sentence, a frozen guide, an empty game
folder and a local stdio MCP server. Author invitations use a new context
each time. Each author receives the same operational instructions. See the
[protocol](../milestones/night-4-authors/README.md). File isolation uses
separate directories and explicit instructions on a shared filesystem.

Start the stopwatch immediately before dispatch. Include startup, authoring,
the first compile, revisions and both outcomes. Stop at the first successful
pair of cold replies for one game revision. This is a conservative, verifiable
upper bound on when the first build was playable. The clock measures the
author trial only. It never feeds the simulation or a tick budget.

Keep complete launch files and input logs with the MCP exchanges. Exclude
hot reloads and forks from the proof. Require clean server exits. Replay
the earliest proven revision and the delivered version from scratch,
comparing ticks, hashes, scores and win or loss. Inspect the input bindings,
challenge, visible play and the actual brief separately. A hard-coded
win button, an inaccessible input, two identical pictures with different
scores or a nominal second player cannot earn a pass.

Undo by omitting the recorder and using the direct MCP command. There
is no change to the server or the engine.

The first critic showed that a window and its replay could agree on
the wrong state. Check the window hash against the saved MCP state
before accepting the independently replayed capture. The negative
control in [check_score.py](../milestones/night-4-authors/check_score.py)
supplies two answers that agree with each other and differ from the
author's original.

For the D3 timing check, reconstruct both recordings of the **first**
playable build and try them in a window. Require key bindings in the
measured version. Reject non-monotonic timestamps, duplicated launches
and messages after a server exits. Cross-check the guide against each
launch commit and measure the median again directly from reply times.
[Timing and replay evidence](../milestones/night-4-authors/first/d3.txt).
