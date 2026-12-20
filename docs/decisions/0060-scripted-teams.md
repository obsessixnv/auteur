# 0060. Measure teams that play by the captions

**provisional, chosen unattended**

A hundred repeats of one successful input log would only show that
the engine can replay it. Give the [scripted teams](../../fixtures/party_players.rs)
the labels from the previous frame. They return left, right or neither
for each seat. They have no world handle. They can read the words
exactly, so this measures the control task and says nothing about a
person's ability to read the screen.

Use both a team that follows the directions and one that mistakes how
the controls work. Match the reaction schedule, course and head count
in each pair. The first two calls cover a ten by ten grid of delays,
one tick apart on both axes. Later calls vary deterministically with the
trial and call numbers. Trial numbers start at zero. The head count
cycles from two to four.

| Game | First reaction, in ticks at 60 Hz | What the other team gets wrong |
| --- | --- | --- |
| Sundae Relay | 16–25 after TOSS | Always uses the low arc, even at the first tall obstacle. |
| Piggy Airlines | 6–15 after a direction change | Leans against the requested trim. |
| Tub Club | 17–26 after the pump assignments appear | Keeps pumping across until the bell. |

Cooks tap for eight ticks. Pilots hold until they have reacted to a
change. The team that clears the tub uses the across jet for 82 ticks,
then the other for up to 60 ticks. The next bath starts with fresh labels.

Start the [experiment](../../crates/cli/examples/party_trials.rs) in a
new world and rule context each time. Enter through the menu, play to
an outcome and capture the following frame with the scores. Count
distinct input streams without menu choices. Keep all the actions so
[an independent process](../../fixtures/party_replay.py) can check the
outcome on the exact tick, then the score, sound, progress, on-screen
tally and hash. A late reply or a missing result fails the check.

Undo by replacing the players in `games/party_players.rs`. There are
no changes to the games, the author interface or the engine.

The round 4 critic showed a row swap that preserved all individual
replays. Before sampling any replays, verify both first presses in
every pair against the trial number. A scoop's second TOSS cue follows
the first press by 59 ticks. The other games assign both controls on
the same tick. The [row tests](../../fixtures/test_party_replay.py) rotate
the trial numbers for one team, then for both. Both attacks must fail.

At a fixed level and head count, the hundred plays vary the timing.
They repeat the same sequence of directions per seat. Test adaptation
separately. In [three extra courses](../../crates/cli/tests/players.rs)
rotate who owns the pans, reverse the wind, or swap the hose controls.
Require the same players at the same reaction delay to change buttons
and still win. Keep those six runs separate from the published rates.
