# First pre-merge correction round

Only the [seated wave](../seated.txt) changed production rules.
Its [additional stress test](../low-bench-before.txt) failed. The other results below are experiments in separate
copies of the same scenes. The limits, fixed geometry, inputs and
tests stay unchanged. These results do not raise any mission score.

## Depot

*Did a prop really stop or did it just go to sleep?* At `f0471bc`
the [unchanged drop check](../../round-4/critique/drops.py) reproduced
the [same 167 missed ticks](../../round-4/critique/drops.txt) over 12
of 680 landings. Eleven props rocked. A snowshoe went to sleep on an
unstable edge with nonzero speed. The model and plain collider agreed.

Use a release build and a new folder from the repository root.

```sh
ENG="$PWD/target/release/eng" python3 -B docs/milestones/night-5/round-4/critique/drops.py target/merge-drops
# Grouped 591/600 held, 5430 matching world states
# 123080 body observations, 167 of 41480 rest ticks missed
```

[Box measurements and trace checks](drops.txt) for five solver trials
used the recorded initial conditions. A match here would still require
a full model run through the public program.

| Change | Landings in bounds | Reason to reject |
| --- | ---: | --- |
| Damp narrow, tall bodies | 680/680 | Changed the last hash of 10 original depot traces |
| Damp a broad support patch | 678/680 | First M1 mismatch at 370 |
| Restrict damping to emerging rocking | 680/680 | First M1 mismatch at 315 |
| Wait for sustained rocking and prevent sleep on an off-centre edge | 679/680 | Grouped clock moved for three measured ticks |
| Use the transverse support span | 679/680 | Same clock at 120 and 121 |

The [last two experiments](depot-originals.txt) kept all 601 M1 hashes
and all 5,430 original depot states. At seed 99915 the clock still reached 0.01724 m/s
and 0.09362 rad/s against 0.01 and 0.05. A later fix must keep the
hashes, the reported speed and the actual motion honest.

## Two porters

*Could the pair finish with the cargo supported by their elbows, or
drag a foot while carrying it?* The [original test](../../round-5/post/load.py)
requires genuine support, forearms only and a 50 mm maximum per
plant. Also preserve the route's actual handoff tick. For quicker
diagnosis the existing `porter_load` observer ran the stored two-player
logs from cases 02, 03 and 17 with the first rule and those three
plus 09 with each later rule. These 19 observations
do not qualify as a 20-start test.

[Command output](loads.txt) · [Measurements](loads.tsv)

| Change | Forearms only with support | Reason to reject |
| --- | ---: | --- |
| Lower the hip | 0/3 | Dropped the parcel |
| Correct wrist reach | 3/4 | Peak plant motion 84.4 mm and late handoffs |
| Extend earlier | 0/4 | Lost the parcel |
| Smooth the knee request | 4/4 | Peak motion 132.6 mm and late handoffs |
| Damp the sole and reduce sideways travel | 4/4 | Peak motion 85.0 mm and one early handoff |

The fifth version's worst plant was foot 132 in case 09 at ticks
763 through 823. Keep the existing level and its failing check.

## Sprint

*If a planted boot stays in bounds, is the runner still standing
two seconds after release?* Seven runs in the last trial ended with
a fall, even though all seven stayed under 50 mm in the measured
stride window. The best combined result, 149/161, still included
two inverted shoes. Leave the existing controller and its failures
visible. These checks cover full motions on the observer. They do
not establish agreement with a second process.

| Rule change | Missed stop or balance | Skid or inverted | Both held |
| --- | ---: | ---: | ---: |
| [Extra clearance approaching touchdown](sprint-1.diff) | 5 | 10 | 147/161 |
| [Scale the arc and ramp the throttle](sprint-2.diff) | 5 | 12 | 146/161 |
| [Lift the trailing toe during braking](sprint-3.diff) | 4 | 10 | 149/161 |
| [Resume earlier and level the sole in turns](sprint-4.diff) | 7 | 7 | 148/161 |
| [Step wider when the body escapes sideways](sprint-5.diff) | 8 | 6 | 147/161 |

[All 805 observations](starts.txt) preserve the maximum single plant,
start tick, minimum upright projection, maximum joint separation,
trace digest and reason for failure. The four inverted shoes have
no measurable plant and record `inf 0`. Earlier short training motions
used separate inputs to adjust gains. None counted toward the score.

The five sprint patches and the five porter patches
([1](load-1.diff), [2](load-2.diff), [3](load-3.diff), [4](load-4.diff),
[5](load-5.diff)) are independent diffs from `68756f4`. In a clean
copy at that revision, use one patch at a time. For example, with
`evidence` pointing to this folder outside that copy, run

```sh
git apply --unidiff-zero "$evidence/sprint-3.diff"
cargo build --locked -p cli --example summit
python3 -B docs/milestones/night-5/round-4/sprint/starts.py --jobs 7
# balance and stop misses 4 slides or inverted 10 both checks held 149 of 161
```

For the porter patches use the [exact recorded input command](../../round-5/post/README.md)
with the relevant input files. Each version must also agree with the
complete two-player route before it can qualify.

## Independent review

[Recount and patch checks](review.txt) confirmed the totals.
The critic also challenged the wave from a lower bench. At
`f0471bc`, [4/20](waves-before.txt) held continuous support. At
`1db3bf6`, [17/20](../low-bench-before.txt) held. Boot 32 still
touched but carried no load for five ticks across three performances.
Reproduce with [the additional test](../low_bench.py). Keep all 60
original cases too. The earlier attempts at the original 60 are
archived as [1](wave-1.txt), [2](wave-2.txt), [3](wave-3.txt) with
the [first](wave-1.diff), [second](wave-2.diff) and [third](wave-3.diff)
standalone patches against `f0471bc`.

The experimental solver patches against `68756f4` are
[1](rolling-1.diff), [2](rolling-2.diff), [3](rolling-3.diff),
[4](rolling-4.diff) and [5](rolling-5.diff). For the first patch
the probe's call immediately before stepping is at the top of
`Kernel::step`. The others install a contact system. The first
checks ran in an isolated kernel with box inputs, which is why the
archived count says 6,031 states. Every tick was compared before
incrementing the count. Here is a separate way to verify a rebuilt
engine with the 30 original models, their box equivalents and the
original M1 record. Use a fresh copy for each patch.

```sh
git apply --unidiff-zero "$evidence/rolling-5.diff"
cargo build --locked --release -p cli --bin eng
ENG="$PWD/target/release/eng" python3 -B "$evidence/originals.py"
```

[Check](originals.py) · [SHA-256 of every complete depot trace](originals.sha256)
· [Original engine output](originals.txt). A digest covers 181
ordered lines of tick and state hash, with LF endings. The test
also checks the box observations and both judgements. Run the
680 additional landings separately.
