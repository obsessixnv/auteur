# 0119 · Checks as extension data

Provisional, chosen unattended. Add optional, declarative checks to the existing pinned extension format. Expose one discovery path to terminal users and individually named MCP operations to clients. A game cannot replace a built-in tool. A tool invokes one verified replay query, regardless of the number of checks. It cannot provide an executable or request additional privileges.

A general script host would support more questions and require an isolation and permission model. Defer that decision. Keep thresholds explicit, always report sample counts, reject misspelled metric names and fail when evidence is missing. Game outcomes and tool verdicts answer different questions.

See the [extension guide](../extension-tools.md) and `python3 -B -m unittest authoring.test_project.Workflow.test_game_tools`.

A stage may occur more than once. Keep aggregate checks as the default. A tool with an explicit stage may name a one-based visit number or the last visit. Use the local clock to identify a new visit even when the level name stays the same after a retry. Report the interval and total visit count. An unvisited stage or missing attempt yields no samples and fails. Keep full-case checks for invariants that apply across attempts.

## Project overlays

Provisional, chosen unattended. Let projects describe a set of fixed landmarks, links and fields. Read the game's decisions from verified traces for the agent, regression tools and the browser. Duplicating the route solver in JavaScript would allow a preview to disagree with the game. A graph renderer can be shared across projects. Use the current map and vocabulary on both observations, compare by value key at the same global picture and reject changed input files. Dynamic geometry and semantic time alignment are separate problems. Show gaps when visits differ and retain the resolved dialogue text even if a node name stays the same.

## Reachability at the harbour

Provisional, chosen unattended. Publish each overlay directly over project MCP and include an ordered, bounded history of game fields, cues and dialogue. A terminal state and first differences alone omitted the misleading advice when the actual words had not changed. Each version has its own history so a client can check what happened before and after the edit. The engine reports sound onsets, without claiming a player heard them.

Keep the six-turn search in the game. A resident is reachable when some future walk from here can collect them and reach the ferry by departure. A separate playthrough tests whether everyone can board together. Surface a rejected crossing without spending a turn. In the revised schedule keep the route over the steps, the two flooded bridges and the old east recording. Test the latter as a loss. Moving high tide back would discard the design edit. The advice, difficulty and sightlines remain unreviewed by the director.

## Motion at the endpoints of a visit

Provisional, chosen unattended. A score and a sound cue can both be right when a prop is stuck. Measure signed displacement of one body along one axis from the first to the last picture of a specific visit. Require two actual samples of the same declared ID in that stage. Crossing a restart could otherwise look like movement. Use the existing spatial replay and compare the stage, local clock, state hash and camera with the verified trace at each endpoint. All the movement checks in one tool share those two reruns. This costs up to two extra replays from the opening. The method cannot establish that the object remained visible or moved smoothly.

## Tie a cue to the event that earns it

Provisional, chosen unattended. A count can pass when a cue is one turn late. With `on_increase` require one matching event on every picture where the named value rose. Require at least one increase. Count a jump as one picture. Compare adjacent values only inside a single visit to avoid treating a reset as a reward. Report the first eight misses. Keep independent count checks for unwanted extra cues. A game with several reasons to play a sound can check one reason without forbidding the others.

## Keep a check attached to the recording that needs it

Provisional, chosen unattended. In the [repair trials](../milestones/repair-pilots.md), two faulty edits passed every ordinary outcome check. Agents with access to optional tools proposed changes without querying them. Give an author the option to bind an existing tool to a case with a reason. No trial result or choice becomes a requirement automatically.

The case selects the input. The tool supplies the existing stage selector, visit and measurements. Resolve each named tool when opening the project. Reject missing or disabled tools and empty reasons. Compare the definition as well as the case and input against a saved baseline. Changing the acceptance criteria requires a new reference for the affected comparison. Preserve the outcome, score and hash alongside failed measurements.

Use one detailed trace for the outcome and required checks on each side. Reading it again for another tool avoids simulating another run. Body displacement still needs spatial endpoints. These must use the same engine and inputs as the trial, including an alternate input log. Rehearsal includes case results regardless of the optional tools requested. A filtered batch identifies required cases it omitted. Report a source check failure separately from any standalone state divergence.

Baseline selection includes required cases that disappeared from the working manifest. A wildcard matching a missing one must fail. An explicit selection excluding it must name it among untested cases. Resolve replay costs using the bound recording's length so changing only the default case duration cannot block a different case.
