# Summit · Round 3

[Run](../../films/track.mp4) · [Jump and climb](../../films/crest.mp4)
· [Climb](../../films/incline.mp4) · [Jump](../../films/jump.mp4)
· [Sideways pushes](../../films/balance.mp4)

The same 70 kg, 13-part physical character plays on all five courses.
The controls and limits are in [0097](../../../../decisions/0097-summit.md).
These are separate practice worlds. Only the jump and the climb
are linked in one uninterrupted trial. You cannot switch freely between
every gait. The runner is jogging at about 1.55 m/s. The courses do
not establish five minutes of running, downhill steps or grip during
an unlimited pause on the incline.

## Read the measurements

For the [first attempt](v1/) at `bf3def6`, five of the 220 running
and climbing examples missed. In [the next attempt](v2/) the runner
changed how it distributes the remaining motion at rest. The climber
anticipates a toe strike and damps the last step. Tests, rig and
motor limits stayed fixed. No change to the standalone broad jump or
push response followed the first attempt. Their first records apply
to the second attempt as well. The additional audit starts were
chosen after tuning. Keep the original groups in every repeat.

| Motion | Evidence in addition to the original controls |
| --- | --- |
| [Running](../../summit/sprint/README.md) | [Stopping](../sprint/next.md), [sole sliding](../movement/README.md), [new starts](v2/sprint-audit.txt) |
| [Climb](../../summit/ascent/README.md) | [Contact changes](../ascent/README.md), [long commands](v2/climb.txt), [new starts](v2/ascent-audit.txt) |
| [Jump and climb](../../summit/traverse.md) | [Second press](v2/relay.txt), [stick](v2/traverse-pad.txt), [new starts](v2/traverse-audit.txt) |
| [Gap](../../summit/gap.md) | [Two jumps](v1/twice.txt), [new starts](v2/gap-audit.txt) |
| [Sideways pushes](../../summit/shove/README.md) | [Live check](v1/impulse.txt), [new starts](v2/shove-audit.txt) |

## Repeat from the repository root

Use the repository's existing Node setup. The long checks need a few
minutes. Use four jobs or fewer if other work is running. The CLI
and probe must be from the same revision.

```sh
set -e
cargo build --locked -p cli --bin eng --example summit
p=docs/milestones/night-5/summit
r=docs/milestones/night-5/round-3
export MASKS=1
for set in "" --fresh --audit
do
    python3 -B "$p/check.py" all $set --jobs 4
done
for c in ascent sprint
do
    python3 -B "$p/check.py" "$c" --pad --jobs 4
done
for set in "" --pad --audit
do
    python3 -B "$p/traverse.py" $set --jobs 4
done
python3 -B "$p/ascent/check.py"
python3 -B "$p/sprint/held_out.py"
python3 -B "$p/shove/check.py"
python3 -B "$p/repeat.py"
python3 -B "$r/relay/check.py"
python3 -B "$p/paint.py"
```

[Movement checks](../movement/README.md) include the synthetic attacks
and the native controller tests. No physical gamepad or person took
part. Repeated inputs are paired with distinct offsets. Each primary
group has at least 20 distinct inputs. Later versions of the same
case count once.

## What to look for

In the [track recording](v2/sprint-film.txt) watch the sole over the
metre marks. Moving the hips back too quickly made the previous
runner rock after both shoes landed. The new stop still waits up to
0.30 seconds before shortening the steps. In the [joined recording](v2/traverse-film.txt)
watch the leading toe on the yellow incline. Brief contact with two
boards can last less than a tenth of a second. The contact masks,
read every tick, are stronger evidence than the video. The
[isolated incline](v2/ascent-film.txt) makes the weight transfer easier
to see. Each of these films used 960×540 PBR while other tests ran.
The mean time includes the initial capture. These are capture timings
and do not establish window frame rate.
