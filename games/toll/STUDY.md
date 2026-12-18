# What does an agent gain from Auteur?

One agent made a complete game with a conventional C++ stack. The other
reached a playable build sooner with Auteur and could ask the engine
questions about the fight after the fact. The C++ game had a much smaller
player, simpler saves and a camera the reviewer preferred. Both games
survived a surprise change.

[Watch the comparison](../../docs/showcase/toll.mp4) or [build both games](README.md).
The first three scenes show the original games. The next four follow the
edit. We cut between takes and labelled the active soundtrack on split
screens. Both games run at 60 ticks per second. The comparison plays at
normal speed at 30 frames per second.

## Setup

On 18 December two independent instances of the same model got the
[same prompt](BRIEF.md). One chose C++20, SDL2 and OpenGL. The other
had a prebuilt public Auteur at `d34a857` with its empty template and
TypeScript compiler. Neither could read another game, use external
assets, delegate, send anything or call another generative service.
They had equal core allocations and a 1.6 GiB working limit each,
excluding the supplied tools. They shared an RTX 3060, disk and
background load. The wall clock ran for both at once.

We fixed the [change request](FOLLOWUP.md) before the original work
started and held it back until both submissions were preserved. We
recorded file hashes, lengths and executable bits, kept the originals
read-only and checked them again after the edit.

| Milestone from the start of each round | Copper · C++ | Silver · Auteur |
| --- | ---: | ---: |
| Interactive build | 17 min 30 s | 11 min 12 s |
| First recorded win | 23 min 54 s | 14 min 39 s |
| End of first round | 105 min | 105 min |
| First working interruption logic | 7 min 42 s | 5 min 22 s |
| Both timings replayable | About 7 min 49 s | 5 min 31 s |
| End of second round | 45 min | 45 min |

The authors logged their own milestones. Early builds lacked finished
art and sound. Both spent the remaining time on the game, testing and
evidence. The times measure these two implementations. The levels,
languages, mechanics and choices about testing differed. No conclusion
about models, typical productivity, total cost or human preference
follows from a single pair.

## What the camera and sound revealed

An independent agent saw sampled clips with audio and stills under
the labels Copper and Silver. It had the brief and no information about
the tools or authors. It narrowly chose Copper for combat and the view
around columns. Silver's opening, music and incentive for a well-timed
dodge stood out. [Read the review](SCREENING.md). Its times refer to
the original films, before editing for this page.

The reviewer saw damage in Silver just before the mace head reached
the player. We used the saved inputs to build a reusable [impact
check](../../docs/decisions/0227-impact-poses.md). On the original
`cut` take, pictures 1,141, 1,364 and 1,824 all showed the **shaft**
within reach and the head at least 49 cm clear. The other ending lost
health to a wave with both parts clear. That explains the rule. The
staging can still mislead a player.

Copper fades a foreground column. Silver's original camera jumps at
a pillar. This led to [camera opacity](../../docs/decisions/0228-camera-opacity.md),
which lets any game reveal its player through a post and keep the
post's physical cover and shadow. The capability came after the trial.
The two submissions here keep their original camera behaviour.

## What changed when the bell appeared?

The clocks are local to each game. A picture number refers to the state
at that tick, starting at zero. We replayed original inputs in both builds.

| Observation | Copper | Silver |
| --- | --- | --- |
| First different image in `cut` | 2,334 when the duel opens | 794 when the bell and hint appear |
| First different image in `ring` | 2,532 | 1,352 |
| First different sound on those routes | Original stereo mix unchanged | 839 in `cut`, 1,431 in `ring` |
| Original behaviour retained | All six old input files matched all previously logged fields over 45,700 ticks. The new bell fields have a separate trace. | All 18,943 states across three routes kept their camera and 154 of 156 prior values. Two contextual hints changed. |
| Last interruption, then a late contact | 2,669, then 2,670 | 1,166, then 1,167 |
| First injury from the live wave in the late demonstration | 2,723 | 1,202 |
| Bell restored on retry | 4,111 | 2,189 |
| Resume the old checkpoint | Loaded the original 16-byte gate save | Direct load refused. A custom tool replayed the approach to earn a fresh gate save. |

The full state hash in Silver changed at **zero**. Thirteen tracked
fields and additional objects had appeared. The first changed picture,
sound and effect on play came later. A difference at zero gives little
help to an artist checking an edit. Comparing what the old game already
exposed tells us much more.

The one-tick gap is a test of the **boundary**. On the tested approach
Copper allowed 92 consecutive interrupting taps. Its 198 trials varied
both timing and distance. In Silver 68 presses from the audible cue
through the last valid click worked, a 1.13 s response window. We
repeated all 84 sampled click times. A later dodge saved the player in
both games after a late cut. The bell stayed spent until the next duel.

## What came with the engine?

Copper's agent implemented simulation, rendering, sound synthesis, input
capture, save handling, state logging, headless playback and media tests.
Its [verifier](copper/verify) checks the game's own fields. It is
especially good at explaining which attack is still moving and why.

Silver's author wrote the [rules](silver/vigil/rules/), art and music
generators, input pilot and [fight checks](silver/verify). Auteur supplied
the renderer, rule interface, mixer, checkpoints, package builder,
per-tick hashes, frame and audio capture, and replay from a saved
checkpoint. A new agent can run those same checks on another project
without implementing the underlying systems.

The framework has costs. On this Linux host the original playable files
for Copper totalled **680,388 bytes** for executable and shaders. Silver's
player and data totalled **262,139,218 bytes**, including the general
runtime and generated art and audio. These counts exclude system
libraries, development tools and recordings. Copper makes its meshes
and sounds at runtime. Both agents used substantial custom code.
The comparison exposed a real need for smaller releases and a clearer
way to carry player progress through edits.

## What we verified separately

* We replayed both original games and both revisions in independent
  directories. Copper's original recordings lasted 123.63 and 145.82
  seconds including the endings and one retry. Silver registered the
  two wins at 113.97 and 114.47 seconds. The extra time on the recording
  shows the ending. These are scripted routes.
* Copper reproduced its captured controls, state traces and PCM through
  the SDL event loop. Two of four revised runs needed one sound queue
  resynchronisation each on a dummy device. We compared the first changed
  images again by rendering both binaries.
* Silver's five revised runs reproduced 29,420 states, then 25,300
  states from the saves through the endings. Independent offscreen window
  runs matched all 14,445 original states in both endings and 10,477
  revised states on the early and late takes. Window tests used muted
  audio. We checked captured sound separately.
* We regenerated both submissions from source. Both C++ binaries matched
  the submitted executables byte for byte on this machine. Both Silver
  builds reproduced the original art, audio, level and all submitted
  state hashes on the newer engine. Other compilers, drivers or library
  versions can give different outputs.

We have not measured human input feel, speaker playback or a human
preference. The next comparison needs more pairs across more genres
and a cold handoff to an agent that did not write the game.
