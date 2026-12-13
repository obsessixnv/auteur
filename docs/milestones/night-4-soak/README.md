# An hour in the yard

One Linux host runs the world. Four guest processes on the same
machine each control a different ball over TCP. Player 2 keeps the
same connection throughout. Players 3, 4 and 5 leave once a minute
and get a new process and connection each time. The body stays in
the game. See the [seat contract](../../decisions/0077-vacant-seats.md)
and [measurement rules](../../decisions/0078-soak.md).

## Result

[Timed log](hour.txt) · [Independent replay](reference.txt) ·
[Short protocol test](smoke.txt) · [Film](../night-4-films/handover.mp4)

The live session completed in 3,600.002192 s. It ran 216,000 measured
ticks after 120 warm-up ticks. All four guests were driving for 197,711
ticks (91.53%). Three guests kept playing during the remaining 18,289.
The host checked 845,711 guest inputs. Across all five balls the shortest
travel by one player in a minute was 90.1 m. There were 1,939 new contact
events after warm-up. The maximum gap between completed steps was
81.422 ms against a two-second limit. No process crashed or hung.

The original host and one guest stayed for the full hour. There were
90 normal leaves and 90 socket closures. All 180 replacements came from
fresh processes, giving 185 distinct process IDs. All four final guests
confirmed `complete`, the event sequence since they joined and state
`823d47c4fb00be6b` at tick 216,120. The host then restored from tick zero
and reproduced the final state. The independent single-kernel run agreed
at every minute and on the digest of all 216,120 states,
`38203e52e97e055b`.

### Resident memory in MiB

| Minute | Host | P2 | P3 | P4 | P5 | Five processes | Separate kernel |
| ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 0 | 34.81 | 34.95 | 34.33 | 34.20 | 34.75 | 173.04 | 34.96 |
| 15 | 124.95 | 33.59 | 36.89 | 35.67 | 37.00 | 268.11 | 125.91 |
| 30 | 218.48 | 33.52 | 36.78 | 35.41 | 37.05 | 361.24 | 213.57 |
| 45 | 312.05 | 33.56 | 36.36 | 36.34 | 36.38 | 454.69 | 305.97 |
| 60 | 405.43 | 33.58 | 36.65 | 36.20 | 36.33 | 548.19 | 395.28 |

Each process read its own Linux `VmRSS`. The total counts a shared page
in each process that has it resident. It excludes the separate reference
process. Recorded every minute with all four clients present, before the
final extra copy for a cold restore. These samples cannot measure the
peak between readings or the restore's temporary memory.

The host grew by 370.62 MiB in an hour. A kernel running the same inputs
without any networking grew by 360.32 MiB. Both retain [every input since
tick zero](../../decisions/0002-snapshots.md) for exact replay. The 10.30 MiB
difference includes allocator and process variability. This experiment
cannot attribute it all to the network. A long session still incurs
growing memory use.

## Which run counts

The [earlier hour](before/hour.txt) on `f65ec57` started at 08:34:31 UTC.
It ran for 3,600.002457 s, survived 180 changes and matched its own
[reference](before/reference.txt) all the way through replay. It had
1,919 contact events, its longest gap was 318.327 ms and its total RSS
went from 175,868 to 556,232 KiB. Its [short run](before/smoke.txt)
also completed. However, the [workspace tests](before/workspace.txt)
found eight regressions from a change in sleep physics. At minute one
the yard hash was `5095216ecc6c4af3`. The [corrected physics](../../decisions/0079-wake-replays.md)
gave `760a4740e1243b32`. The checker rejects the earlier hour against
the new reference and also rejects substitution of both older files.

The second trial started at 08:43:00 UTC on `85ec6be`. Both ran on
this machine on separate loopback ports for part of the hour.
The recorded process totals for each trial cover that host and its
four current guests only. This build passed all [260 local tests](workspace.txt)
after a restart of the suite. Only this trial is used for E5.

## Reproduce the test

From the repository root on Linux, using Bash and Python 3.10 or later.
A viewer can check the stored record offline without running an hour.

```sh
proof=docs/milestones/night-4-soak
python3 -B "$proof/check.py"
python3 -B "$proof/test_check.py" -v
```

For a new measurement, keep the same executable for every guest.
The separate reference runs as fast as it can. Its state hashes are
independent of how fast the socket test runs. A time measured with
`--smoke` or `--reference` never qualifies as the timed result.

```sh
set -euo pipefail
proof=docs/milestones/night-4-soak
out=target/night4/soak$$
mkdir -p target/night4
mkdir "$out"
cargo build --workspace --locked --example soak
cp target/debug/examples/soak "$out/soak"
"$out/soak" --smoke
"$out/soak" --reference > "$out/reference.txt"
"$out/soak" --activity > "$out/activity.txt"
cmp "$proof/activity.txt" "$out/activity.txt"
{
    date -u '+start %FT%TZ'
    git rev-parse HEAD
    sha256sum "$out/soak"
    "$out/soak" --hour
    date -u '+end %FT%TZ'
} 2>&1 | tee "$out/hour.txt"
python3 -B "$proof/check.py" "$out/hour.txt" "$out/reference.txt"
```

A reader can check the schedule, timing, input and view counts, memory
sums, final acknowledgements, checkpoint hashes and replay digest.
The [checker](check.py) compares SHA-256 digests of the reference
rows except machine-specific memory readings, and of every contact
count and trip distance against the [activity trace](activity.txt).
The initially connected guests take three frames to show the first
view on this schedule. Fresh guests joining later take seven. From
then on there must be exactly one new view per tick. See
[0081](../../decisions/0081-motion-replay.md). A text record by itself
cannot authenticate a machine or prove the origin of its clock samples.
The reproduction above exercises the actual sockets.

## See the handovers

[Watch three changes of driver](../night-4-films/handover.mp4) in
18 seconds. These are three six-second cuts from the first minute.
The coloured key shows inputs along X and Z. During a vacancy the ball
can still roll. The display says `NO INPUT` only when there was no
sample for that seat. A zero value is an actual stick reading.

| Guest | Last tick from previous driver | Departure | Ticks empty | First new input | Film source |
| --- | ---: | --- | ---: | ---: | --- |
| 3 | 686 | Leave | 73 | 760 | 567–926 |
| 4 | 1814 | Socket closed | 103 | 1918 | 1695–2054 |
| 5 | 2915 | Leave | 108 | 3024 | 2796–3155 |

This is a cutaway replay from the same inputs as the live host. The
overhead view omits the ceiling. Every simulation step, including the
[hash for each frame](frames.txt), retains it. Read
[0080](../../decisions/0080-turnover-evidence.md) for what was compared.

To make it again, run these commands after the measurement. They need
a working graphics adapter and FFmpeg. Use the independent replay for
the pictures so the timed processes never draw, encode or copy a
snapshot during the measurement.

```sh
"$out/soak" --reference "$out/first.snap" > "$out/picture-run.txt"
python3 -B "$proof/check.py" "$out/hour.txt" "$out/picture-run.txt"
for take in one two
do
    cargo run --locked -p cli --example handover -- \
        "$out/first.snap" "$out/hour.txt" "$out/$take"
    cmp "$proof/frames.txt" "$out/$take/ticks.txt"
done
diff -qr "$out/one" "$out/two"
```

## Losing a process in the middle of input collection

The 90 closures in the hour were scheduled between ticks. Killing a
guest at any other time fails the timed test. An unplanned crash is a
failed soak even if the remaining players could continue.

A separate [test](../../../crates/net/tests/rejoin.rs) runs four TCP
guests. The process for player 4 exits with status 86 after sending
two more inputs but before sending the receipt for the current tick.
The host must discard both inputs, let three guests play and then
give the same body to a new driver. See [0082](../../decisions/0082-interrupted-input.md).

```text
cargo test --locked -p net --lib --test rejoin -- --nocapture
test local::tests::a_cut_packet_is_a_lost_seat_but_a_bad_packet_is_an_error ... ok
P4 exited 86 before receipt, P2/3/5 continued, P4 [7,8,0,0,-6,-7,-8], all four and replay d14bc86d2d878a41
```
