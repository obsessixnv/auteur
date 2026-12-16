# 0167. Compare a whole playthrough with the shipped game

Provisional, chosen unattended.

A route through Vesper Keep reaches the second half of the castle after a normal regression case would have ended. Reconstructing the last chapter alone would drop carried values, the controls at the gate and the transition itself.

The [journey verifier](../../authoring/journey.py) runs a single window recording from the campaign start. It uses the same relocation, trusted executable and inventory checks as `verify-build`. Each replay receives the normalized controls and an empty working directory for its outputs. Neither process loads player progress. Run the processes in sequence by default. `--jobs 2` runs them together on hosts with spare capacity.

The verifier reads one line per state from each stream. It requires exactly one 16-digit lowercase hash per tick, consecutively from zero through the recorded duration, and identical state histories. Optional `--hashes` adds the original window as a third reference. The engine's final state must agree with its own status. Results, scores, checkpoint and exit events, level position and sound cue lines must agree, and the result must match `--expect`. Sound cues alone do not measure the mixed audio. A first difference, even one that disappears before the end, fails the comparison.

## Limits

- A journey lasts from 1 to 216,000 ticks, one hour at 60 Hz. Inputs and the optional reference each have the existing 16 MiB limit. Each native replay gets five minutes plus the recording duration. Normal regression cases keep their 36,000-tick ceiling and all original checks.
- Full spatial traces scale with object count as well as play time. The verifier requests state hashes and event output. Use a short case to investigate poses, frames, saves and physical limits. No trusted-executable operation is exposed to MCP.
- A successful comparison establishes agreement on this recording. It cannot certify playability, visual quality or unvisited branches.

Run `python3 -B -m unittest authoring.test_journey`. The [checks](../../authoring/test_journey.py) cover a real 36,001-tick run through a relocated game, source changes at the point of input, a divergent original state, missing and additional states, event differences and untouched player progress.
