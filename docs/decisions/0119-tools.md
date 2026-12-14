# 0119 · Checks as extension data

Provisional, chosen unattended. Add optional, declarative checks to the existing pinned extension format. Expose one discovery path to terminal users and individually named MCP operations to clients. A game cannot replace a built-in tool. A tool invokes one verified replay query, regardless of the number of checks. It cannot provide an executable or request additional privileges.

A general script host would support more questions and require an isolation and permission model. Defer that decision. Keep thresholds explicit, always report sample counts, reject misspelled metric names and fail when evidence is missing. Game outcomes and tool verdicts answer different questions.

See the [extension guide](../extension-tools.md) and `python3 -B -m unittest authoring.test_project.Workflow.test_game_tools`.

A stage may occur more than once. Keep aggregate checks as the default. A tool with an explicit stage may name a one-based visit number or the last visit. Use the local clock to identify a new visit even when the level name stays the same after a retry. Report the interval and total visit count. An unvisited stage or missing attempt yields no samples and fails. Keep full-case checks for invariants that apply across attempts.

## Project overlays

Provisional, chosen unattended. Let projects describe a set of fixed landmarks, links and fields. Read the game's decisions from verified traces for the agent, regression tools and the browser. Duplicating the route solver in JavaScript would allow a preview to disagree with the game. A graph renderer can be shared across projects. Use the current map and vocabulary on both observations, compare by value key at the same global picture and reject changed input files. Dynamic geometry and semantic time alignment are separate problems. Show gaps when visits differ and retain the resolved dialogue text even if a node name stays the same.
