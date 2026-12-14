# Auteur authoring work

Follow the [engine plan](../plan.md). This log records evidence and unfinished work. The initial local base was `a7e335b` on 14 December 2026.

## Starting point

Linux release, replay checks and the Two Bells Home case set exist. The earlier hosted scale comparison lacked a macOS artifact after cancellation. Check current CI before attributing a missing artifact to a simulation change. The physics controller limits in the [Night 5 report](night-5-report.md) remain open.

## 1 · Project navigation

[Source index](../decisions/0116-source-index.md) and [walkthrough](../../START.md#follow-a-mechanic-through-the-game). Five authoring workflow tests passed on Linux, including on-disk invalidation and CLI/MCP parity. On Two Bells Home, `action:grab` lists E, Enter, the second pad and the calls in grip and freight. `value:lower_at` identifies the initial value and both rule sites. `sound:miss` links freight to audio/miss.wav. Dynamic expressions remain visible. Follow up with actual observations and per-rule attribution.

## 2 · Native observations

[Detailed journey trace](../decisions/0117-trace.md). 68 CLI unit tests passed on Linux including exact frame and hash equality with detailed observations enabled. The first concurrent run exposed a compiler folder collision. Isolating compiler work per session fixed it. Contact pairs are solver observations. They do not measure pressure or classify a handhold.

[Trace queries](../../authoring/AGENT.md#find-a-moment) passed six workflow tests including corrupt cache recovery and input edits. With the original pinned binary, the saved strict lift-00-slip changed lower_at to 680 at picture 721 and dropped the load. A fresh forgiving build stayed at 0 there and delivered. This observation used different binaries, so use the paired runs in stage 3 for controlled comparison. On the full duo route the answer sound came from dawn.timeline at pictures 515 and 540, then from decisions at 3638 and 3668. Test another timing fault and blind diagnosis separately.
