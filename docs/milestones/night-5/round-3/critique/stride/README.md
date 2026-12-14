## A2 · Restart tests after the review

**Do not count the fifth version as a pass.** [Watch the stumble](../../../films/stumble.mp4)
after a [46 tick pause](94633.log). It runs again on command and
then goes over when it tries to slow down. The film and the CLI
[matched all 691 states](film.txt). Capture cost averaged 52.2 ms
per picture including startup, over 40 ms.

### Climb

Stop at fifteen points and hold the pause for one to five step
periods. [49/75](grid-2.txt) held on the original course. On the
third version the walker remembered its support side, waited for
the trailing shoe to land, and used the measured sole positions
when starting again. It held [73/75](grid-3.txt) but missed
[one original restart](climb-3.txt). Restoring the entire sideways
error in one transfer could pull the hips away from the loaded
shoe. Start at the measured stance and correct halfway toward the
planned path, up to 2 cm on each axis.

The fourth version held [75/75](grid.txt) including loading both
feet throughout the rest check of all 30 long pauses. All
95,475 states matched an independent engine replay. The same
version held [20/20 critic and 20/20 fresh inputs](uphill.txt)
and both runs together reproduced 50,908 states. It needs the
original surfaces and course order. These tests do not establish
descent or general traversal.

### Run

The stick selects among short walking steps, quick steps and a
jog. Within each band the stride can vary. At the edges the
requested speed changes abruptly. Per-step acceleration and
braking limits still apply. The fifth version eases into a walk
and lets the supporting leg receive the load before resuming.
The earlier attempts queued a new command until [the next step](jog-a.txt)
and [partway through the swing](jog-b.txt). Those caught 16/20
and 19/20 of the critic's interrupted sprints. Their diagnostic
summaries give the number held followed by a list of failures.

| Grade on version five | Held |
| --- | ---: |
| [Original continuous sprint tests](unchanged.txt) including held-out starts | 100/100 |
| [Critic's 20 partial, 20 interrupted and 20 turning runs](new.txt) | 60/60 |
| [New group in the same three categories](new.txt) | 59/60 |
| [Further observations](extra.tsv) with the same stopping, balance and motor limits | 273/276 |

The 276 include the 60 critic sequences, 140 additional seeded
starts and 76 fixed throttle levels. There are 275 distinct input
streams. Count duplicates once for coverage. 82044 and 72056 fell.
72064 still moved at 0.349 m/s and drifted 147 mm. Measuring
each planted contact that overlaps ticks 144 through 312 also
found 44 skids over 50 mm. 38 were during interrupted runs, three
in partial stick sequences, two in the fixed throttle sweep and
one during a long turn. An inverted shoe prevented a distance
measurement on 72056. It stays failed. A correct stop does not
excuse sliding. [The test](more.py) exits nonzero on either defect.

### Run again

Use the repository's existing Node setup. The current controller
may have changed since these observations. Use the same game and
engine revision to compare full hashes.

```sh
cargo build --locked -p cli --bin eng --example summit
p=docs/milestones/night-5/round-3/critique
python3 -B "$p/stride/grid.py" --jobs 3
python3 -B "$p/interruptions.py" --jobs 3
python3 -B "$p/interruptions.py" --jobs 3 --fresh
python3 -B "$p/stride/more.py" --jobs 3
s=scenes/body/summit/sprint
target/debug/eng film "$s/game.world" --rules "$s/rules" --inputs "$p/stride/94633.log" --ticks 690 --size 960x540 --render pbr --out target/stumble
```
