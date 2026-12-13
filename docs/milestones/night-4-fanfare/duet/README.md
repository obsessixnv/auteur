# Duet

Fly a circus balloon over three roofs and under two bridges.
One player pilots the balloon. The other raises and lowers the
basket to ring three bells. Under the second bridge the pilot
has to stay low while the basket climbs.

![Basket touching a bell cap, two near misses and the high bell](course.png)

[Full flight](win.mp4) · [Late at the roof](lose.mp4) · [Copying the pilot](copy.mp4) · [Grazing the cap](cap.mp4) · [Not enough vent](miss.mp4) · [Not enough line](short.mp4)

## Play locally

Use a [working build](../../../../README.md). From the repository
root, start the host first. This writes a copy of the game under
`target/night4/fanfare/`. The builder reads the [archived submission](../../night-4-authors/strict/04/NOTES.md)
and keeps it intact.

```sh
game=$(python3 -B docs/milestones/night-4-fanfare/duet/course.py)
target/debug/eng host "$game/game.world" --rules "$game/rules"
```

Open another terminal at the same place. Run
`target/debug/eng join --pad 0` with a controller connected.
Keep keyboard focus on the host. Both windows run on one computer.
Each player has a separate input stream.

- **Pilot**. W starts the flight and heats the balloon. S vents.
  Release to level off. Allow a little time to slow down.
- **Winch operator**. Up reels the basket in. Down lowers it.
  Use the left stick or the D-pad. Moving the winch can also
  start the flight. Release to hold the line.

Fly high and reel in for the roofs. Vent and let out the line to
ring a gold bell. Under the long bridge, wait for the gold chime
before reeling in for the small blue bell. The pilot has to wait
until the balloon is clear of the bridge to climb. Each gate earns
100 points, each bell earns 50. A win is 650.

## Why two different actions are necessary

The [earlier course](../README.md) lets both players follow a
single rhythm. In this one [the bridge](proof.py) leaves only 6 cm
of travel for the balloon. The basket has to move at least 30 cm
up the line. Copying both press and release times with a fixed delay of up to
50 ticks in either direction cannot lift the basket that far.

Here is the bound for a winch operator who copies every pilot
direction, with a fixed delay of up to 50 ticks in either direction.

1. Allow for the width of every visible part, the full swing of
   the line and the delay. Between the two contacts, the relevant
   pilot samples and the two previous ticks are all inside the span.
   The altitude is between −0.83 and −0.77 m. A line of at least
   2.029 m is necessary at the low bell. At most 1.729 m can reach
   the high one.
2. Let `u` be the pilot direction, −1, 0 or 1. The next speed is
   `v' = 0.84 v + 0.16 × 0.064 u`, in metres per tick. The two
   most recent changes of height must fit inside 6 cm. If the
   speed exceeds 0.01024 m per tick in either direction, those
   two changes have the same sign. A height limit resets speed to
   zero. Solving this inequality bounds speed at 0.032957 m per tick.
3. For altitude `y`, the quantity `y + 5.25 v` changes by
   `0.064 u` per tick. A stop at the bottom can only increase it.
   The upper stop is beyond the bridge. This bounds the sum of
   pilot inputs on any part of the interval. Each copied input
   reels 0.036 m. If the winch reaches full extension again,
   start at the last such tick. Hitting the other stop can only
   reduce the net haul.
4. The resulting limit is 0.22850 m including a 0.1 mm allowance
   for rounding. This leaves over 7 cm missing. The game checks
   shapes and positions. It never compares input sequences.

The bound applies to a fixed shift of a copied stream. It says
nothing about copying selected actions, a variable delay, one
person using two sets of controls or enjoyment. All window runs
used ordinary recorded input. Human play and physical controller
feel remain untested.

### The same rhythm can still win

The round 11 critic found another way to play. Use the same press
times for both seats. Have the winch operator release a little
later on each haul. With 22 pairs of taps, one extra tick per
haul lifts the basket 79.2 cm. With four pairs, six extra ticks
per haul lift it 86.4 cm. Both score 650. Removing that delay
on release loses at 400 in both cases. [Recreate the inputs](rhythm.py).
The game requires different held actions under the bridge.
There is no requirement that they begin at different times.

Compressing the whole winch recording to 90% of the pilot's
duration also works. Another win changes just one key release.
The pilot keeps S held while pressing W. These inputs cancel for
143 ticks while the winch reels in. Both examples highlight the
difference between pressing keys and moving the balloon.

### Loss messages

[Two corrections at tick 463](advice.png) show the former messages
on the left and the revised ones on the right. In the top row even
the longest line cannot reach the bell. Two extra ticks of vent win.
In the bottom row the pilot and winch have reached their limits too
late. Lowering one tick earlier wins. The [check](hints.py) also
replays a late haul at the high bell. The message uses the available
vertical reach at the miss. It cannot diagnose every earlier action.

### Timing each hold separately

The 25 offset tests move each player's later actions as a group.
A tougher test keeps the duration of each hold and moves its
start 12 ticks earlier or later. Include the launch. Ten
independent choices give 1,024 combinations per recording.

| Recording | Won | Lost | Engine output |
| --- | ---: | ---: | --- |
| [First](win.log) | 656 | 368 | [Every case](original.txt) |
| [More time before descent and climb](spaced.log) | 1,024 | 0 | [Every case](spaced.txt) |

The two winch payouts in the second recording start 6 ticks later.
The final climb starts 12 ticks later. All other edges stay fixed.
In both tables each sign corresponds to a hold in start order.
The other columns are expected arrival tick, outcome, score,
failure code and hash. Code 2 is a basket caught on a roof and
1 is a bridge impact. A late launch shifts the world relative to
the later inputs. Check the win at the shifted arrival tick.

```sh
d=docs/milestones/night-4-fanfare/duet
python3 -B "$d"/jitter.py original  # exits 1 on the preserved losses
python3 -B "$d"/jitter.py spaced
```

These are the extremes of the timing grid. Intermediate values
and independent changes of every release were not exhausted.

## Check the evidence

Read [the measurements](checks.txt) and [the test chosen before
building the course](../../../decisions/0090-duet.md). The
[196 input trials](controls.py) end at tick 1420, so a late launch
can still finish. The windows record the first result. State hashes
at these two times can differ.

The [geometry check](measure.py) compares the movement law with
every winning pose, measures obstacle clearance and tests every
visible bell part against the basket. The bell remains in the
contact picture for one frame. At tick 438 in the grazing film
the basket hits only the cap. The [isolated checks](parts.py)
place each of the 15 parts at basket height in its own temporary
world, move the other four parts out of reach, and require exactly
one ring at contact.

```sh
d=docs/milestones/night-4-fanfare/duet
python3 -B "$d"/controls.py
python3 -B "$d"/rhythm.py
python3 -B "$d"/hints.py
python3 -B "$d"/measure.py
python3 -B "$d"/parts.py
python3 -B "$d"/show.py windows
python3 -B "$d"/show.py films
```

The windows need a display. The films use FFmpeg and two fresh
captures of each route. Comparing the encoded files byte for
byte needs the same graphics and encoder setup. This separate
course leaves the [first-launch result](../../night-4-authors/strict/README.md)
unchanged.
