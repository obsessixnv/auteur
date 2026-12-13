# When a loaded shoe sank through the floor

Two carriers lifted a 20 kg box, walked about six metres, then
dropped it. A [fresh reviewer](../night-4-rack-review.md) reproduced
the fall by moving the box back 6.5 mm on its supports. A separate
start failed when the box moved back 22 mm and the centre of the
unchanged flat floor moved back 1 mm. The starts immediately to either
side had passed the [previous test](../night-4-rack/README.md).

[Raw delivery measurements](trial.txt) · [Ranges for both rounds](summary.txt) ·
[Decision and rollback](../../decisions/0085-contact-refresh.md)

## Why it happened

In both failures a carrier tripped over the planted shoe. The
first measured problem was earlier. A corner of the loaded shoe
had gone 43.0 or 47.4 mm through the floor. A wider swing helped on
some starts but left the poor contact underneath it.

The physics library normally reuses nearby contact points between
ticks. It updates their depth, but a rotating shoe can put the load
on a different corner. In a [controlled comparison](approaches.txt)
on a 7.68 m lane, the old mode lost three of twenty loads. It gave
164 ticks of collision between a carrier's two shoes. Calculating
contact geometry every tick eliminated all three losses and all
164 collisions. Nothing changed in the controller. Repeating the
comparison with the new setting reproduced all the measurements
of those two modes.

| Short approach | Starts completed | Deepest corner below the floor | Measured shoe collisions |
| --- | ---: | ---: | ---: |
| [Reuse contacts](cached.txt) | 17/20 | 52.33 mm | 164 carrier ticks |
| [Refresh a massed box against a static surface](boxes.txt) | 20/20 | 4.52 mm | 0 |
| [Refresh every pair](fresh.txt) | 20/20 | 4.37 mm | 0 |

The [two worlds](../../../scenes/body/carry.py) opt into
`world.contacts fresh`. The [contact mode](../../../crates/kernel/src/contact_mode.rs)
changes the existing solver's option to reuse geometry. It keeps
point matching and the previous impulses as a starting guess.
Other worlds default to `cached`. A director can lock the setting.
Both changing the setting to `cached` and deleting it were refused
over MCP in the [regression test](../../../crates/cli/tests/m4.rs).
This setting changes motion. Keep the original mode when replaying.

## What the camera shows

[Watch both comparisons](../night-4-films/contacts.mp4) ·
[Measurements and picture hashes](films.txt) ·
[All command-line traces](replay.txt)

![At tick 1433 the old team drops the yellow box while the new team keeps walking. The graphs below show the earlier shoe penetration.](comparison.png)

Each half of the 30-second film compares the same starting file with
one setting changed. The first starts 6.5 mm back. The second starts
22 mm back and moves the floor centre by −1 mm. The left column
reuses contacts. The right refreshes them. The playback rate appears
beside the tick. Both views run at normal speed through the incident.
The close-ups hold the same tick in both columns, when the old right
carrier sank furthest. The chart peaks cover ticks 1200 through 1440.
The table also includes the deepest corner across the entire journey.

| Start and mode | At the close-up | Deepest in chart | Deepest overall | Box height at tick 1406 | Final state |
| --- | ---: | ---: | ---: | ---: | --- |
| −6.5 mm, cached | 42.974 mm | 42.974 mm | 42.974 mm | 1.1861 m | `9ddd26a8e11c9c6f` |
| −6.5 mm, fresh | 2.448 mm | 3.844 mm | 3.999 mm | 1.2881 m | `e3d16e462778a6eb` |
| −22 mm with −1 mm floor, cached | 47.352 mm | 47.352 mm | 47.352 mm | 1.1847 m | `1109e2a67fdcbabd` |
| −22 mm with −1 mm floor, fresh | 2.264 mm | 3.900 mm | 4.032 mm | 1.2879 m | `b1e41e737c05f842` |

The [observer](observe.py) reads the box and all four shoes over
`eng live` at every tick including zero. It transforms all eight
corners of each shoe independently of the Rust judge. Both original
boxes dropped below their starting height at tick 1406 and finished
on the floor. The new deliveries advanced 10.5228 m and 10.5409 m.
The carriers set down the load and stepped away.

There are four continuous source films. Each was made twice, in a
fresh process, with identical state hashes, pictures and MP4 bytes.
The [cut](comparison.py) only selects recorded pictures, displays
the corresponding measurements and labels the speed. Both cuts
match. The first partial encode was interrupted and was never used.

## Full walk

The [test](../../../crates/cli/tests/haul.rs) measures the force from
both hands, the impulse on the box, footfalls, sliding, motor torque,
joint limits and the release onto the table. The two unpowered
controls still fail to lift the box level and clear of both posts.
The [original thresholds](../../decisions/0076-carry.md) all apply.
On every tick the new checks also allow at most 10 mm of shoe
penetration and 0.0001 N s of contact impulse between the same
carrier's shoes.

Keep all 96 original deliveries. Test both boxes every half
millimetre between −22 and +22 mm at each of three floor positions
(−1, 0 and +1 mm). That gives 89 × 3 × 2 = 534 distinct starting
conditions. Each of the two centred controls runs twice. The
[summary script](summary.py) reads every carrier and every shoe.
It counts 268 deliveries with each load, 804 carrier walks and
1,608 individual shoe measurements.

| Full walk | 5 kg, one carrier | 20 kg, two carriers |
| --- | ---: | ---: |
| Completed | 268/268 | 268/268 |
| Net distance while carrying | 10.5297–10.5508 m | 10.5038–10.5413 m |
| Lowest rise above rack height in transit | 98.4 mm | 86.7 mm |
| Deepest shoe corner below floor | 3.430 mm | 4.621 mm |
| Largest impulse between shoes | 0 N s | 0 N s |
| Mean vertical support per carrier | 49.05 N | 96.39–99.82 N |
| Lowest support in any half second per carrier | 45.66 N | 68.71 N |
| Foot alternations per carrier | 44 | 44 |
| Ticks with neither foot supporting a carrier | 0 | 0 |
| Largest accumulated slide of a single foot | 1.111 m | 0.947 m |
| Largest gap between joint anchors | 0.15 mm | 0.18 mm |
| Largest momentum error | 0.000014 N s | 0.000092 N s |
| Highest speed on first table contact | 0.1808 m/s | 0.1998 m/s |
| Minimum final gap to a carrier | 224.1 mm | 198.2 mm |

**Limits.** The proof covers these positions, two loads and a
planned route over level ground. Both feet still slide under load.
The table is 480 mm deep and centred at Z = 11 m. The heaviest box
rests with its centre 50.6–53.2 mm inside the near edge. The box
overhangs the edge and remains still for the entire measured last
second. This does not test placing it centrally, picking it up from
the floor, a sideways displacement, an unexpected shove or a turn.

## Repeat from the repository root

Use the [normal toolchain](../../../README.md). The optional worker
count runs independent kernels in parallel and prints complete
observations in a fixed order. The normal suite includes the six
original floor cases, sixteen whole-millimetre regressions and six
fractional or combined starts. The larger sweep includes all of them.

```sh
cargo build --workspace --locked --bin eng --example haul
proof=docs/milestones/night-4-contacts
AUTEUR_SWEEP_RACK=1 AUTEUR_RACK_JOBS=10 cargo test --workspace --locked --test haul -- \
    --test-threads=1 --nocapture > target/carry.txt 2>&1
python3 -B scenes/body/rack.py --grid target/carry.txt --jobs 10 > target/grid.txt
diff -u "$proof/replay.txt" target/grid.txt
python3 -B "$proof/test_grid.py" -v
python3 -B "$proof/summary.py" > target/summary.txt
diff -u "$proof/summary.txt" target/summary.txt
```

[The checker](../../../scenes/body/rack.py) requires all positions,
both disabled controls, matching repeats and the exact fingerprint
of the ordered measurements. Each text replay uses a new process.
The hash of a pose cannot attest to an impulse. Re-run the Rust test
for that measurement. The fingerprint detects edited output against
the filed record. Changing the trusted checker and the record together
would defeat this comparison.

For the short comparison, use the [round 7 replay instructions](../night-4-rack/README.md)
first to stage the original sources from the local Git history. Both
runs below use the same binary and the same cases. Sort the two streams
because workers finish in different orders. The intermediate cuboid-only
experiment is recorded separately in [0085](../../decisions/0085-contact-refresh.md).

```sh
for mode in cached fresh
do
    src=scenes/body
    if test "$mode" = cached
    then
        src=target/rack-replay/round-7
    fi
    SHOES=1 WORKERS=8 target/debug/examples/haul "$src" \
        < "$proof/approaches.txt" > "target/$mode.txt"
    LC_ALL=C sort "$proof/$mode.txt" > target/filed.txt
    LC_ALL=C sort "target/$mode.txt" > target/current.txt
    cmp target/filed.txt target/current.txt
done
```

## Reproduce the comparison

Use a local checkout with commit `d160205` available, the same display
hardware, FFmpeg with libass, DejaVu Sans and DejaVu Sans Mono. Use
the same encoder settings and CPU availability for both takes.
The source pictures stay in `target/rack-camera`. The output from
the second step should compare byte for byte with the first cut on
the same machine. Graphics hardware and encoder versions can change
output on other machines.

```sh
proof=docs/milestones/night-4-contacts
python3 -B "$proof/observe.py" --film
python3 -B "$proof/comparison.py"
cmp target/rack-camera/cut-1/comparison.mp4 target/rack-camera/cut-2/comparison.mp4
cmp target/rack-camera/cut-1/comparison.mp4 docs/milestones/night-4-films/contacts.mp4
```

The [grid checks](test_grid.py) reject missing, repeated and altered
starts, damaged measurements, a different contact mode and a complete
trajectory for the adjacent position. When all 536 comparisons were run
as one shell command, the process stopped after 298. Six smaller groups
of the same checks started again from the first case. Every resulting
world, director file, tick number, trajectory digest, final hash and
whole-file SHA-256 was rechecked in case order. The first 298 matched
the interrupted attempt byte for byte. After the parser correction
at `651518b`, a single command with `--jobs 8` also ran to completion
in 8 min 59.547 s. The output and all 1,608 individual files matched
the grouped run byte for byte.

## Other systems

The standard suite runs a subset of the long sweep. Each delivery
prints the final hash and a digest over all 2,911 hashes. The
[log comparison](hosted.py) requires a complete delivery test at
a specific revision in logs from three different operating systems.
It compares the **multiset** of pairs including repeat counts.
Workers may finish concurrently. A result line can therefore appear
after another case's opening label. Do not assign trajectories to
particular starts by proximity in a parallel log.

The [previous run](https://github.com/obsessixnv/auteur/actions/runs/49098814784)
at `d160205` matched all 22 pairs from the older series on Ubuntu,
Windows and macOS. In one Ubuntu log the last film result printed
after Cargo announced the delivery test. Bound each test to its
executable, then read from its own test count. Require all named
tests and their completions, full hash lines, one successful
summary and no skipped or failed tests in that section.

The [checks on altered logs](test_hosted.py) rejected 21 altered or
incomplete records on each revision and three copies of the same
job. These include the critic's extra digit and an attempt to borrow
the result of a following suite. Re-run with local text copies of
the test job logs. The comparison cannot verify the provenance of a
copied log.

```sh
python3 -B "$proof/hosted.py" 7 ubuntu.txt windows.txt macos.txt
python3 -B "$proof/test_hosted.py" 7 ubuntu.txt
```

For the fresh contact runs at [5288329](https://github.com/obsessixnv/auteur/actions/runs/49101981546)
use `8` and the three corresponding logs. Ubuntu, Windows and macOS
each matched all 28 hash pairs. The separate scale and push artifacts at this revision
match across all three systems, including 601 tick hashes for each
of 500, 2,000 and 5,000 bodies and 1,801 hashes with the push from
each direction. The Linux executable from CI reproduced all 2,911
states in the two centred deliveries, the two original falls and the
two corrected deliveries. The Windows job exercised the packaged
executable against a trace and a game. The two downloaded archives
passed their size, integrity and architecture checks.
[Artifact and comparison results](systems.txt).

These comparisons do not run the entire 536-case grid on each OS.
The long sweep and picture comparison ran on the local Linux machine.
