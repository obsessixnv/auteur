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

## After independent review

A wall 10.04 cm from the eye hid the entire conversation and
a camera kilometres from the world origin damaged the letters.
Use one orthographic pass with its own depth and the game's logical
coordinates for dialogue, subtitles, pause notes and controls.
The camera sees only this layer. It keeps the colour from the first
pass without another application of lighting or tone mapping.
Create it only while needed. World labels still belong in the scene.

[Check](../milestones/night-5/round-2/overlay.py) the two hit rows
and the prompt as pixels. Require the exact 508 × 82 region across
20 near-wall views, 20 further back, 25 translations including
19.5 km, and the near-wall click. At least 24,000 colour channels
must change by 40 or more levels under the panel against the
same shot without it. Every editor rehearsal must show the blank
line, an edit and the clean game in three different pictures.
Require identical ink across camera poses and identical traces
with and without drawing. Use the same time limits as above.
Undo by restoring the original world-space controls.

[Steering](../milestones/night-5/round-2/steering.py) must help
the players recover after they start early. In the two translations,
say when to let go and when to press again. Keep the existing rules
for captured movement. Test at least 20 on each side per pattern
including absent, reversed, early, same-tick, released and retried,
and after-panel input. Check actual cart contact and the ending.
Undo by restoring the two original steering prompts in each language.

Run the same graph with `--dialogue` and an optional `--strings` on
agent sessions and both sides of a review. Read graph and language
when opening the session. A new session picks up changes. Check
world edits against the active graph before applying them. On an
advancing dialogue command, checkpoint the exact replay, stored
world and audio once. If a rule fails, recover the whole command
including an answer made in the failed tick. The cost of this copy
grows with replay history. Sessions without dialogue need no such
checkpoint. Compare 20 different scripts to independent traces and
film frames and try a failing rule. Use the short session budget
above. Undo by removing the optional conversation from these
interfaces and using the original play-only step.

Replaying a snapshot from tick zero cannot tell a cold fork from
an ordinary start. Keep the settling tick and pending edit list
together with the replay in a private in-memory checkpoint. Use it
for command recovery and queued trials. No snapshot file changes.
A cold fork must still refuse to give evidence through tick 30 after
a failed command, with the first measurement at 31. Check 20 sessions
through live and MCP and compare the queued baseline and edits.
Undo by restoring plain snapshots for these in-memory copies.
