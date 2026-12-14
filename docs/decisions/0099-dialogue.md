# 0099. Let the player answer

**provisional, chosen unattended**

An optional text dialogue supplies a graph. A separate strings file
supplies every speaker, utterance and answer. Keep game code and labels
out of the graph. Use stable keys. Reject a missing translation before
play, including one on a branch the test player will never choose. Start
with the printable ASCII and accented Latin letters that the bundled
bitmap type can actually draw. Limit the speaker to 22 characters, the
line to 80 and one to three replies to 38 each. Count characters, never
bytes. Reject a pair of indistinguishable answers, unreachable branches
and loops without a way out.

Give one player the choices from an authored start tick. Record a
decision as a normal input. Save the active node and selection as
world values. Apply a choice and all its value assignments together
before the rules for that tick. A rule can read the consequences.
Retain input edges in the simulation's input history. Capture that
player's actions while they answer, including movement on the same
keys, until released. Other players and timed instructions continue.
A pointer must land on an actual displayed row. A held key cannot
accept two answers. A visible conversation takes priority over a
timeline subtitle. The timeline and simulation keep their clocks.

## Tests chosen before implementation

- Check at least 20 seeded paths including delayed starts, branching,
  loops, different players, pointer edges, held keys, ambiguous input,
  incomplete translations and closure. Compare values and hashes with
  independently expected results. A wrong choice anywhere fails.
- Render at least 20 varied conversations in two languages. Verify
  matching game traces and different visible speaker, text and choices,
  real accent marks, no clipping and no stale ink on closure or seek.
  Compare decoded pixels within the same render mode on this machine.
- Require the same consequences on replay after a window session.
  Show a rule using the value in the world. Check the other choice
  actually changes the game. A status message alone is insufficient.
- Allow 30 seconds per short CLI run, three minutes per short film or
  window session and ten minutes per showcase film. Keep the existing
  film budget visible.

Undo by omitting `--dialogue` and `--strings` and removing the optional
dialogue modules. Existing worlds, timelines and logs keep their old
semantics. No new dependency or service.
