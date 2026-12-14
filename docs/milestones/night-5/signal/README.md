# Signal at the platform

The original film below ends on the last seated instruction.
[Keep watching past the cut](../round-4/seat/README.md) for the
critic's finding, the repair and 30 seconds of additional tests.

[![Nine frames of Mara on the platform](frames.png)](../films/signal.mp4)

[Watch 12.6 seconds in PBR](../films/signal.mp4) · [Capture report](film.txt)

Mara signals a friend, points along the line and sits on the platform.
She wears mittens. Read the direction of the whole arm and watch the
head dip before the sit. Her face has one painted expression. She has
no separate fingers or wrist joints.

The [animation file](../../../../scenes/body/signal/mara.gltf) contains
the real rotation channels. The [exporter](../../../../scenes/body/signal/build.py)
writes them from a simple storyboard. A [timeline](../../../../scenes/body/signal/show.timeline)
asks for them by name. The [game](../../../../scenes/body/signal/rules/perform.ts)
feeds them to its usual motors. A missed seat, a blocked hand and an
uneven stance can all change the result. See the [author guide](../../../game-author.md#acting-out-animation-clips),
[clip contract](../../../decisions/0103-clips.md) and
[impact prediction](../../../decisions/0104-turning.md).

## What the camera cannot tell us

The [independent observer](../../../../crates/cli/examples/gesture.rs)
compares all 13 masses, 12 motors, gains, limits, solver substeps and
gravity to the free walker at launch. A rule can request a hinge or
ball goal, change a value or direct the camera. Any other edit stops
the test. Check the joint judge, limits and anchor separation at every
tick including deliberate falls. The hinge number is the kernel's
tick mean, the ball number its peak. Every drive retains its physical
torque cap in every substep. The 5 mm separation bound and the 0.01 rad
judge apply to the negative controls too.

[Start selection](takes.py) varies foot position in the world,
drop at spawn, height and position of the bench, direction of the arm,
amplitude of the wave, cue times and the wall distance. In each set
every seed gets six worlds. [Scoring](score.py) reads centres,
orientations, impulses, motor goals and hashes.

| Test | Required observation |
| --- | --- |
| Performance | Above the shoulder, two complete 20 cm out-and-back strokes, a straight arm forward over 50 cm within 18 cm of shoulder height for 30 ticks, and upright until sitting. |
| Seated | Hips at least 25 cm lower. For the last 60 ticks both thighs load the seat, both boots load the ground, knees bend, the chest and hips stay upright and move below 0.15 m/s. Mean support over 10 N per boot and 100 N per thigh. All four loads sum to the weight within 15 N. |
| Idle | Remove the cues. Neither stroke nor point, no seat, no fall. |
| Empty space | Remove just the seat. The hips must reach below 30 cm and the chest must tip over. |
| Free arm and blocked arm | Same requests to shoulder, elbow and head. At least 6.5 cm less reach for a continuous half-second with an impulse at the wall on every tick. |
| Changed asset | Change only the shoulder keys of the point in the model. The observed glove must lower by over 22 cm. |
| Replay | Match every main performance hash against the CLI and its suffix against a seek. |

## Keep the misses

1. [12/20](first.txt) at `82eae5e`. [Seven backwards falls](first-falls.txt)
   briefly separated waist and hips when the seat was absent. One
   forwards stumble started with an 8 cm stagger of the shoes after
   the wave. The wrist hit the floor and the elbow opened. Run
   [the pivot diagnostic](impact.py) on the first observation folder.
2. [19/20](second.txt). The seated right boot on seed 53780 looked
   planted, with zero load. Turning prediction [on the old clips](initial-turn.txt)
   fixed the seven backwards cases. The forwards stumble still opened
   the elbow by 27.3 mm. Begin the bend from the normal flexed knee
   angle. Applying the new prediction globally also [lost two
   jumps](global.txt). Keep earlier worlds on linear prediction.
3. [19/20](third.txt). Leaning further forward put only 6.37 N on
   that boot. The [four earlier courses](courses.txt) and [joined
   jump and climb](joined.txt) reproduced all 120 archived motion
   records with the original physics.
4. [20/20](fourth.txt) on the [first set](scores.csv), then
   [19/20](new-fourth.txt) on 20 new starts. A forearm hit a wall
   faster than the falling-pair test predicted. Protect a fast
   swing as well. The [unchanged endpoint test](fourth-tests.txt)
   also caught a change in the final hip angle. Ease back to the
   original angle with the arms further forward to keep the boots
   loaded. [The endpoint, replay and turning checks](turning.txt)
   include the two-box comparison. The first 20 starts count again.

5. [Original 20](final.txt) and [additional 20](additional.txt)
   all held, including the obstacle at seed 85039. See both sets of
   per-seed readings in [original.csv](original.csv) and
   [additional.csv](additional.csv). The [store run](store.txt)
   passed 90 tests, with zero ignored. Use the same ending key as
   before. The hands reach forward as the chest eases back. They
   still look suspended in the last shot.

**Known failure on superseded motion.** For a separate comparison
I played the old missed seats from `82eae5e` with the final solver,
adding only `world.impacts rotating`. The [forward tumble still
fails](archived.txt) at 53775. The elbow opens by 27.3 mm at tick
610. The current clip avoids the forwards pitch at entry and
passes the same start, both with and without the seat. The impact
setting alone cannot rescue arbitrary clips.

To reproduce the older case, load the earlier exporter without
changing branches, and keep the new rule, solver and seed.

```sh
p=docs/milestones/night-5/signal
s=scenes/body/signal
d=target/signal
mkdir -p "$d"
git show 82eae5e:scenes/body/signal/build.py > "$d/old.py"
PYTHONPATH="$p:$d" python3 -B - <<'PY'
from pathlib import Path
import old, takes
old.PORTER=Path("scenes/body/porter")
folder=Path("target/signal/old")
cues,start,angle,dip,_=takes.script(53775)
old.build(folder,cues=cues,seat=False,clips=old.gestures(angle,dip),**start)
world=folder/"game.world"
world.write_text(world.read_text().replace("world.complete","world.impacts rotating\nworld.complete"))
PY
echo "$d/old 843" | target/debug/examples/gesture "$s/rules" > "$d/old.csv"
awk 'NR>1 && $5>.005{print $2,$5;errors++}END{exit (errors>0)}' "$d/old.csv"
```

## Repeat from the repository root

Use the repository's existing Node setup. Pick a fresh target folder.
The script stops on a missed condition. Run both sets even if one
fails, and retain the output and all six cases of each seed.

```sh
cargo build --locked -p cli --bin eng --example gesture
cargo test --locked -p store --test rotating -- --nocapture
cargo test --locked -p store --lib -- --nocapture
p=docs/milestones/night-5/signal
s=scenes/body/signal
d=target/signal
python3 -B "$p/takes.py" "$d/original"
python3 -B "$p/score.py" "$d/original"
python3 -B "$p/fresh.py" "$d/additional"
python3 -B "$s/build.py" --film --out "$d/platform"
target/debug/eng run "$d/platform/game.world" --rules "$s/rules" --inputs "$d/platform/play.log" --timeline "$d/platform/show.timeline" --ticks 755 --hashes "$d/headless"
target/debug/eng film "$d/platform/game.world" --rules "$s/rules" --inputs "$d/platform/play.log" --timeline "$d/platform/show.timeline" --ticks 755 --render pbr --size 1280x720 --out "$d/film" --hashes "$d/drawn"
cmp "$d/headless" "$d/drawn"
```
