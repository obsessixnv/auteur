# 0086. Count all launches for the next ten game authors

**provisional, chosen unattended**

The [round 5 review](../milestones/night-4-report.md#independent-review-of-round-5)
ranked D5 weakest. [0070](0070-unseen.md) counted one fresh
author per trial. Four of ten authors won and lost in their first
two launches **with named input**. Some looked at the opening picture
in another process first. Test whether a guide that teaches how to
plan two routes and inspect pictures during a run helps. Keep both
earlier counts and all earlier recordings.

## Rules fixed before dispatch

- Commit [ten new sentences](../milestones/night-4-authors/strict-briefs.txt),
  the [guide](../game-author.md) and the evaluator before inviting any
  author. Use the same binary and commit for every room and compare the
  briefs to both earlier lists. Use the [same invitation](../milestones/night-4-authors/README.md#author-invitation).
  Each author receives just one sentence, a private room by instruction,
  the guide and the local MCP server. No second invitation or coaching.
- Record every launcher invocation in order before checking arguments
  or loading files. Count an unnamed preview, a bad path, a compile
  error or a crash. Never move a later proof up in the order. The
  stricter target is nine of ten games with **both endings in the
  first two launches**. Keep the one-author result separate. Later
  corrections may count toward that result only.
- Require the earliest proven win and loss on one game revision, with
  two different recordings and clean cold exits. Require an actual
  matching tool reply on each, with tick, state hash, result and score.
  Recover the launch files and replay both. Verify the submitted version
  independently. Check controls, pictures, both outcomes in a window and
  the particular mechanics requested. Neither a hidden test action nor
  an ornamental second player can earn a pass.
- Report the result even if the stricter target fails. Report the
  median time to the first demonstrated pair in a session. The recorded
  time includes guide reading, iteration and verification by the author.
  The two clocks here measure author work only. They never enter a game.
  A new set of games also changes difficulty, so differences between
  groups alone cannot establish cause.

Undo by selecting the earlier guide and [0070](0070-unseen.md)
for further trials. The extra recording and checks live in the author
experiment. No changes to the game engine are needed.

## Replay parser correction after dispatch

The launch counter, guide, engine, briefs, author instructions and
recording stayed fixed at `3e2824b`. When the scorer read the first
winning reply in room 02 it found the string `error ` in
`value outer_error -2.958…`. This was a false rejection during the
independent command-line replay. Read actual error lines, and require
the complete result, tick and 16-digit hash for **both** commands.
See [the negative controls](../milestones/night-4-authors/check_score.py).
Keep the original score script at the dispatch commit for comparison.
Run both scripts over all ten. The old scorer is reproducible with a
copy in `target` and the author checks directory in `PYTHONPATH`.

## Inspecting a delivery after a failed author tape

[0088](0088-complete-evidence.md) extends the check through process
exit. It also disqualified room 01's delivery. The earlier measurement
below records the first two rejections.

Keep the original score and the corrected replay parser's score. In
rooms 09 and 10 the author added a scratch log beside a running
verification. This caused an edit record before the final winning
status. Both winning runs remain disqualified under the rule for
unchanged files. Their initial two launches were clean.

[Inspect these games separately](../milestones/night-4-authors/delivery.py).
Reject changes to the rules, assets or either route. Require the exact
reported outcomes, ticks, scores and hashes on both a fresh MCP
server and a fresh live process. Give each only the game and its own
input. Record these observations in a clearly marked score file so the
same control, picture and window checks can run on a rejected delivery.
An inspection earns no credit on the author test.

Undo by omitting the independent delivery check and retaining the two
failed results. The author files and their transcripts stay unchanged.
