# 0070. Count one fresh author per unseen sentence

**provisional, chosen unattended**

Apply [0040](0040-author-trial.md) to ten new briefs. The trial is
one invitation and one initially empty room per sentence. The author
may try controls, inspect the world in MCP and revise their own game.
There is no second author, evaluator hint, change to the guide or new
batch after seeing a failure. The first pair of outcomes in separate
cold processes must belong to a single revision. Check the delivered
revision independently.

A first trial can include a failed launch, a route that loses or an
incomplete preview. [Count those too](../milestones/night-4-authors/starts.py).
Report how often the first two named input launches already established
both results. This diagnostic counts a preview that stopped too early
as unproven. Keep the two rates separate. [The protocol](../milestones/night-4-authors/README.md) describes the
frozen inputs, evidence and timing.

The new trial adds three cross-checks.

- Compare the entire ordered list to the committed list at dispatch,
  check for repeats against the earlier list and require the ten authors
  to share one launch commit.
- [Reconstruct actual key combinations](../milestones/night-4-authors/keyboard.py)
  at every input change. The earlier bindings check tested one action at a
  time. The existing typed menu exposed another problem in the evaluator.
  Its Backspace and Enter are key events, so the Unicode check rejected it.
  Keep the original bounds on scalars. Check the two supported keys in
  the event stream and reject nonprinting characters, surrogate values,
  holes, overlong packets, clicks during typing and input after Enter in
  the same tick. [These tests](../milestones/night-4-authors/check_text.py)
  use the old menu and 14 malformed packets.
- [Try the individual mechanics](../milestones/night-4-authors/challenge.py)
  with new inputs or independent measurements, outside the author rooms.
  Preserve every original submission and record any failed check.

Undo by running the [original experiment](0040-author-trial.md)
without the extra diagnostics. These checks are in the evaluator.
The engine and agent interface do not depend on them.
