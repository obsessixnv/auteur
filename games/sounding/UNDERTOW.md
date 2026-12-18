# The harpoon hit empty air

A first-time player faced Ora with one hit left. She raised her hand to call
the water. The player threw the harpoon. The game said it hit stone.

The player was an agent with the controls, successive pictures and short
audio clips. It had no access to the rules, state fields, map or earlier
playthroughs. It had reached the fourth cordial, opened the shortcut,
lost to the wave once and returned for the duel. It won the rematch and
chose the blue lever with no healing left. The session on **High Water**
produced 844 moves and 50,300 verified states over 13 minutes 58 seconds
of simulation. A player could pause between moves to read a picture.
These timings tell us little about a human's first attempt.

## What moved before the barb arrived

The [harpoon](src/game/rules/harpoon.ts) aims for a moving hand. At picture
48,273 the hand was a few centimetres inside the back wall. The old rule
tested the entire throw on release. By 48,278 the hand had cleared the
wall. The barb was still travelling.

Undertow tests only the part of the cast the barb has reached. The cast
still hits stone if the wall is in its path. Starting the isolated rule
simulation at 48,255 with the old inputs now catches the hand at 48,283.

We also tried the entire recording in the native game with just this
change. A difference at 7,055 affected the later fight. Stone stopped real
throws at 46,754 and 47,502. A catch at 47,868 interrupted the call. Ora
was already down by the time the original throw would have landed. That
is why we keep the local test and the full recording.

## Three more things we changed

* **The buzzing guard.** [Repeated sound checks](../../docs/decisions/0225-repeated-cues.md)
  found 348 breath requests in eight bursts. The guard could enter and
  leave pursuit at the same distance. A wider retreat distance removed
  all four bursts in the opening 9,819 pictures of a controlled rerun.
  The guard also became harder to escape. The same inputs got the player
  killed. The [foundry test](tests/game/foundry.mjs) exercises retreat,
  pursuit around a pillar and the cue.
* **The missing hook.** The player lost sight of the weapon overhead.
  The [camera](src/game/rules/lens.ts) now rises, backs away and widens
  through the warning. A red glint marks the hook. The projected warning
  stayed in frame on all 337 locked pictures across the two ending routes.
  This check measures the marker. It cannot tell whether a person noticed
  it in time. The same two audits still counted 457 camera moves of more
  than 55 cm per tick **on each route**. The [follow-up camera
  review](CAMERA.md) traces ten of those moves to moments with no turn or
  look command and checks the revised path on both routes.
* **The unmarked plinth.** The old register gave the player text over a
  bare surface. The [open book](src/castle/register.py) now pairs missing
  ships and spared villages. The player can read the last entry in a
  close shot. [Four approaches and 24 skips](tests/game/register.mjs)
  check the framing and return to control. The ending also spells out
  who takes the watch.

The first bell now shows its benefit before the choice. The gate's two
inlays rise with its stonework. A player who slips past the bridge patrol
can enter the tower once clear of pursuit. A heavy blow against a guard
with broken posture deals double damage. Ora keeps her original multiplier.

## Replay the release

Follow the [build instructions](README.md#play-a-local-build) and
[run the checks](src/game/README.md#verify-the-playable-work). The packaged
Linux player and editable game agree over 96,542 states and 32 restarts.
These eight recordings exercise the same input logs as High Water. They
are distinct from the visitor's session. A change to pursuit can invalidate
a particular strategy while leaving another player's route intact.

The rule tests include 908 mechanics assertions, 54,280 camera views,
both bell orders, the shortcut, the gate, both endings and skipping scenes.
All run locally. A fresh human visit, a controller in hand and a monitor
at play speed are still the best ways to judge timing and comfort.
