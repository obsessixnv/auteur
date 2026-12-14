# E4 · The incomplete delivery

[52-second film](../../films/last-post.mp4) · [Play](../../../../../scenes/last-post/README.md)
· [Controls](../../../../decisions/0113-two-players.md)
· [Carry design](../../../../decisions/0114-freight.md)

**Failed in round five.** The opening cinematic is still missing.
This is a short trip through a yard, a lift with a partner and a
departure call. A change of scene at the rack restarts both characters
at their marks. The game has three saveable events. The last two are
entry to another level and a win. The carrying lane has only forward
and back. The two workers share one window.

### What played

[20/20 recorded pairs](routes.txt) reached both exits and won with
160 points, including pauses of one to three strides requested by
one player. We recorded 62,620 states during development. The batch
straddles a stricter arrival check. Retain the [exact inputs after
arrival](controls/) for the load comparison below. No human or
hand-operated controller has tried it. [20 keyboard and controller
streams](controls.txt) through the Linux and Windows decoders matched
at 12,000 ticks. An independent [standalone test](package.txt) matched
2,040 states, including 20 blocked solo deliveries.

*The first porter might be walking a path on a timer.* The awning
initially obscured the walk. A lower starting camera shows the turn.
[At first](walk-before.txt) the step fired while a boot was 71.1 mm
above the floor at its centre. Require both centres below 55 mm, all
forecast steps parked and ten continuous ticks of balance. The
[20 final approaches](walk.txt) reached the rack in 770–872 ticks.
All 20 idle players and 20 who missed their return turn stayed out.
Amber's highest boot centre at the last visible tick was 44.58 mm.
The head, torso, hips and boots had [at least 42 logical pixels](projection.txt)
to the edge over 16,488 approach states. This measures framing only.

The [express case](props.txt) and stands fit the original contact
shapes within 0.000024 mm. All 40 offset drops settled on the pairs
of supports, all 40 misses lost and all 7,240 simulation hashes held
with models removed. Dye changes exposed each of the five designs
in all 20 views. The new meshes and colour maps come from
[code in this repository](../../../../../scenes/last-post/art/).

### What the delivery verdict missed

*The box could be glued to a hand, the partner could just follow
along, or sliding boots could do the work.*

The [observer](../../../../../crates/cli/examples/porter_load.rs)
checks the mass, original human motor limits, contacts and impulses
on all four forearms. No edit may translate, push or bind a rigid
body. Count upward support over a continuous airborne interval,
require at least 4 m of net advance and measure each partner over
every 30-tick window. Both receiving platforms must bear weight and
the hands must withdraw. The stricter checks require no upper-arm
contact, momentum accounted for by the four forearms alone within
0.003 N·s and at most 50 mm of slip per continuous plant. The program
returns failure for **any** of these checks.

The first observer matched all 33,060 visible freight states. Each
worker averaged 95.87–99.11 N across those 20 trials. All 20 loads
travelled at least 4.753 m in flight. Once the next level replaces the
last physical tick on screen the observer measures that final tick
separately. The next four trials rerun the same commands in isolation,
so their cross-game match count is zero. Each row has 20 trials.

| Trial | Change | Support | Forearms only | Plant | Worst slip |
| --- | --- | ---: | ---: | ---: | ---: |
| [1](trial-1.txt) · [measurements](trial-1.tsv) | Original tandem balance with live steps | 20 | 0 | 11 | 56.02 mm |
| [2](trial-2.txt) · [measurements](trial-2.tsv) | [Raise swing, tip wrists to centre the load](trial-2.diff) | 20 | 0 | 0 | 89.59 mm |
| [3](trial-3.txt) · [measurements](trial-3.tsv) | [Lower swing and shorten reach](trial-3.diff) | 20 | 0 | 0 | 81.71 mm |
| [4](trial-4.txt) · [measurements](trial-4.tsv) | [Earlier horizontal arrival, longer support lever](trial-4.diff) | 20 | 19 | 0 | 67.36 mm |
| [5](trial-5.txt) · [measurements](trial-5.tsv) | [Maintain wrist correction longer, follow the planted boot](trial-5.diff) | 20 | 20 | 0 | 118.66 mm |

Stop after five. Keep trial one for its lower slip. The largest
per-tick slip was usually just after landing. Trial five gives a
way to keep the parcel forward, with the worst single plant of the
night here. All five still fail. The [film log](film.txt) records
the retained lift after the tighter approach check. It reaches the
rack at 838, the bell tower at 2384 and wins at 2911. The tower's
red and blue bells can be confused with the players' jacket colours.

### Reproduce

From the repository root, build the release engine and follow
[the game instructions](../../../../../scenes/last-post/README.md).
Use fresh output directories. The load command deliberately returns
an error while a check fails. For trials two to five the linked
diffs apply to the retained rules at this commit.

```sh
export ENG="$PWD/target/release/eng"
d=docs/milestones/night-5/round-5/post
p=scenes/last-post
out=target/last-post
python3 -B "$d/approach.py" "$out/post.levels" target/approach --jobs 2
OUT=target python3 -B "$d/projection.py" approach
python3 -B "$d/routes.py" "$out" target/paired --jobs 3
cargo build --locked --release -p cli --example porter_load
python3 -B "$d/load.py" "$out/freight.world" target/paired --jobs 3
```

For the exact recorded inputs, use the same engine and build with
`for i in "$d"/controls/*.log; do echo "$i 2020"; done | target/release/examples/porter_load "$out/freight.world" "$p/rules"`.
The probe prints hashes in a final column. The archived tables replace
that long column with the seed and, for trial one, the number compared.
