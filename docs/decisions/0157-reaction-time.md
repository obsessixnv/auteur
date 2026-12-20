# 0157. Measure the response window from a cue

Provisional, chosen unattended.

A screen-only driver followed the brake warning in [Saltline](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/saltline/README.md#test-a-drivers-reaction-time) and stopped short of the working range. Scanning a fixed input range with `sweep` would leave the original brake in place whenever the reaction arrived late. A change to the warning could also move the cue. Bind the experiment to the picture on which it actually occurs.

## Contract

[The reaction test](../../authoring/reaction.py) replays the original case under a pinned source and engine digest. Picture `T` includes the result of input `T-1`. A response with zero delay begins on input `T`. Count panel, control, subtitle and exact-value activations on entry, including a new level at local tick zero. Count each sound onset picture, including adjacent pictures. A panel must emit a nonzero-opacity rectangle inside the logical screen. The artwork can still be transparent or covered. Use a rendered preview to check what the player saw. Internal value tests are instrumented. Neither method measures human perception.

For every named seat, hold its input from immediately before the cue during the chosen delay, starting neutral at picture zero. Replace that seat's entire input with the requested controls for the duration. Then return to the original recording. Other seats keep their exact recorded inputs. The comparison holds the previous inputs through the maximum requested delay plus duration. It then returns to the recording. Compare the two at each trial's own check picture. The full comparison outcome belongs to that longer run.

Require exact equality to the target at the end of the hold. Report the first hit even when the flag later clears. A missing value cannot match. A match can also occur with the inputs held. Keep that separate from a match gained or lost by responding. A case may satisfy the immediate goal yet lose when the original controls resume. The original requirements, score and physics verdicts remain visible. Variations in other players' reactions or subsequent decisions need another experiment.

## Verification and limits

Use one to four workers and test at most 32 delays. Each trial has a 300-second replay limit. Check the original source again after the last run, compare the raw inputs at every tick and compare each trial with the held-input run through the response picture. When drawing [previews](../../authoring/reaction_view.py), require the entire rendered prefix to agree with the corresponding measured states. Save the input and state logs for import as a new recording. The MCP operation writes no project files. Use the CLI for local exports.

[Automated checks](../../authoring/test_reaction.py) include a two-seat recording with two distinct panel activations. One late response reaches the target on its first tick and loses it on its second. A different delay reproduces the recording exactly. A second seat and the original input after the hold must survive. Other checks cover consecutive sound onsets, input release, a missing cue, invalid delays, a replay-verified import and the public MCP schema.

For the causeway at `c378a84`, panel 834 first appeared at picture 1,059. Holding the brake for 155 ticks met `ready=1` at ten of sixteen delays sampled every 100 ms through 1.5 s. The last matching sample was 900 ms. Continuing to hold the throttle missed every sampled endpoint. Only four of those ten trials also won with the original follow-up. This sample gives no guarantee between tested delays.

Undo by removing the `react` entry points and the mounted observation option in the evidence runner. Existing `sweep` reports and recordings keep their format.
