# Fanfare · Bell Run

Two players fly a balloon over three roofs and beneath two bridges.
The crew must ring a low bell with the basket under each bridge.
Get the basket high again before the next roof.

**The [independent review](review.py) found two limitations.** Both
players must stay, but copying each other can earn full points.
A grazing hit on the decorative top of a bell can go uncounted.
This page preserves the reviewed course and its original films.
[Play Duet](duet/README.md) to try the follow-up with the high bell.

![Launch, approach, missed bell and finish](course.png)

[Complete flight](win.mp4) · [Late winch](lose.mp4) · [Missed bell](short.mp4) · [All measurements](checks.txt)

This is a separate course made after [the author's original submission](../night-4-authors/strict/04/NOTES.md).
The original lets the second player leave after one press. Its
[failed result](../night-4-authors/strict/review.txt) stands. The
new course keeps the same controls, collision shapes and two
recordings. It lowers both bells 34 cm and makes them part of the
objective. [Decision 0089](../../decisions/0089-fanfare.md) records
the experiment and how to undo it.

## Play in two windows

From the repository root with [a working build](../../../README.md),
start the host in one terminal. The builder checks the archived game
and writes a derived copy under `target/night4/fanfare/`. The printed
path depends on the contents of the copy.

```sh
game=$(python3 -B docs/milestones/night-4-fanfare/build.py)
target/debug/eng host "$game/game.world" --rules "$game/rules"
```

In a second terminal on the same machine, from the same directory,
run `target/debug/eng join --pad 0` on Linux or Windows. The host
waits for the guest. Keep keyboard focus on the host window. The
guest can use a separate controller, with the D-pad or left stick
mapped to the arrows by [the input adapter](../../../crates/cli/src/play/controller.rs).
Two windows cannot normally take simultaneous keyboard input.

- **Pilot, host.** Press W to launch. Hold W for heat and S to vent.
  Release to level off. Allow a little time to slow down.
- **Winch operator, guest.** Hold Up on the pad to reel in and Down to lower
  the basket. Release to keep the current length. A winch motion
  can also start the flight.

Wait for the front of the basket to reach a bell. Start reeling
in as soon as the bell rings. A gate earns 100 points and a bell
earns 50. Missing a bell or hitting an obstacle ends the flight.
Both windows share the host's score. These tests use scripted inputs.
No physical controller or human timing was tested.

## Why the crew has to stay

The pilot can take the envelope up to 2.58 m or down to −0.83 m.
The basket extends 0.265 m below its centre. At full height, clearing
a roof at 0.35 m needs a line shorter than 2.58 − 0.265 − 0.35 =
1.965 m. At the lowest altitude, touching a bell centred at −3.49 m
with radius 0.29 m requires at least 3.49 − 0.83 − 0.265 − 0.29 =
2.105 m. A horizontal offset only makes the reach harder.

| In order of flight | Necessary line length |
| --- | ---: |
| Roof 1 | < 1.965 m |
| Bell 1 | ≥ 2.105 m |
| Roof 2 | < 1.795 m |
| Bell 2 | ≥ 2.105 m |
| Roof 3 | < 1.695 m |

The line starts at 2.44 m. This forces at least three hauls and two
descents in sequence. The game checks contact and clearance. It
does not count inputs. The [geometry check](geometry.py) derives
these bounds from the course, checks that the basket cannot go
under a roof or skip it between ticks, and measures the actual
overlap on the frame each bell leaves the screen.

## Counterexamples and reproduction

[The win](../night-4-authors/strict/04/game/win.log) reaches 600
at tick 1160. [The loss](../night-4-authors/strict/04/game/lose.log)
snags the basket at the second roof and ends at 250 on tick 599.
The critic's early departure now ends at 100 on tick 464. The
[two-press route](routes.py) and the [flight through the truss](truss.log)
also lose. Removing each of the ten distinct actions in turn lost
all ten games.

Keep launch fixed and shift the pilot's four later actions and the
crew's five actions independently. Use five offsets for each player,
from 200 ms early to 200 ms late. All 25 routes won. At tick 333
they had 25 different states, with five different heights and five
different line lengths. The same final hash on all routes would
have hidden those differences.

The measurements include state hashes at several ticks. The route
survey samples every game at 1160. The offset test samples the
original loss at 599 and the rest at 1160. The two windows stop at
the first result. [The tick is separate from the state hash](../../game-author.md).
In the loss, ticks 599 and 600 both hash to `05f0c619876fb536`
while the spark effect is active. After it expires, ticks 650
and 1160 both hash to `cd05c1a56ad2078a`.

```sh
d=docs/milestones/night-4-fanfare
python3 -B "$d"/geometry.py
python3 -B "$d"/offsets.py
python3 -B "$d"/seats.py
python3 -B "$d"/movies.py
```

The window check needs a display. The films also need FFmpeg
and the same graphics and encoding setup to match byte for byte.
`seats.py` splits the controls across two real processes on loopback,
checks each recorded input and replays the host recording.
`movies.py` renders every route twice, including the second after
the result. It checks all state hashes, all PNGs and the encoded
video and compares decoded sound to each cue. Add `--write` to
replace the review films and sheet.
