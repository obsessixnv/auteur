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
