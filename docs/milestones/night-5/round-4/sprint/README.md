# Five attempts to brake and start again

[The fall at 94633](../../films/stumble.mp4) reproduces on the retained
controller from `c7860a5`. It also skids 50.452 mm. **Fail.**

The [check](starts.py) takes 80 interrupted runs and all other cases
above 45 mm from [the previous survey](../../round-3/critique/stride/extra.tsv).
It adds 60 starts with seeds 94622 through 94641, covering held turns,
partial throttle and pauses. All 161 input streams are distinct.
Every version used the same motions and the original 50 mm limit.
Measure the total distance travelled by a material point on the
supported shoe over each stance that intersects ticks 144 through 312.
An inverted sole makes this reading invalid and fails both checks.

| Version | Missed balance or stop | Skid or inverted | Both held |
| --- | ---: | ---: | ---: |
| Retained controller | 4 | 51 | 109/161 |
| [Earlier horizontal finish and slower gain change](first.diff) | 90 | 99 | 49/161 |
| [Damp measured sole velocity](second.diff) | 7 | 45 | 113/161 |
| [Delay vertical touchdown](third.diff) | 12 | 35 | 124/161 |
| [Shift weight more gradually and queue through contact](fourth.diff) | 15 | 42 | 117/161 |
| [Level the sole as it approaches](fifth.diff) | 5 | 30 | 129/161 |

See [all 966 readings](measurements.tsv). The maximum slide is rounded
to 0.001 mm after grading, with `inf` for an inverted shoe. The
first five batches used a diagnostic ordering with prior failures
first. The fifth change used the packaged check below. Each row
reports the digest of the observer's full trace. These observations
cannot establish two-process replay on their own.

## Why the better number still fails

Levelling the sole caught 94633, with 30.866 mm of slide. It introduced
falls at 91783, 91784, 81241, 82031 and 72062. In 81238, one slide
rose from 108.3 to 140.6 mm. Delaying the instant of contact helped
some arrivals. Under the old controller at ticks 200–202 of 81238
the other shoe is airborne and the vertical support implied by the
change in centre of mass velocity falls to 20%, 25% and 33% of body
weight. The knee and ankle are still compensating for almost the
whole weight. The shoe slides 7, 15 and 20 mm over these intervals.
A level foot does not resolve that rebound.

In the previous survey, of the 79 interrupted starts with measurable
stance distances, 38 had a skid. [Sixteen crossed the limit](interruption.txt)
before the new command was accepted. The other start inverted a shoe.

## Reproduce

From the repository root with its Node setup, use the original sprint
rule and world at `c7860a5`. Each diff describes a separate change
against that same version. The first command builds the observer.

```sh
cargo build --locked -p cli --example summit
python3 -B docs/milestones/night-5/round-4/sprint/starts.py --jobs 10
```

All six variants return failure. Leave the [larger test](../../round-3/critique/stride/more.py)
in place. [All 180 original climbs and joined runs](climbs.txt)
still matched [the seven earlier logs](../../round-3/exam/v2/).
