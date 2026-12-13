# Carrying a box from 45 tested depths

These measurements describe commit `d160205`. Two further starts
[failed independent review](../night-4-rack-review.md). The result
covers whole millimetres and separate floor changes. It does not cover
the intervals between them or changes to both at once. The
[next test](../night-4-contacts/README.md) includes those changes.

[Watch both deliveries together](../night-4-films/rack-pair.mp4) ·
[Judged runs](trial.txt) · [Command-line replays](replay.txt) ·
[Film hashes](films.txt) · [Final positions](table.txt)

In the [original challenge](../night-4-load-offset.md), moving a 20 kg
box forward just 11 mm made both characters fall. They could lift it
but could not balance it on the walk. The adjusted rule checks where
each end of the load sits, reaches farther when needed and squats to
keep the forearms below the box. A shorter transfer of weight between
feet and roll feedback help keep both carriers upright. All contact
is physical. Nothing joins the characters to the box or to the floor.

The support posts are 300 mm deep and the box is 256 mm deep. We
changed its starting depth in steps of one millimetre from −22 to
+22 mm. Either extreme puts one edge exactly flush with the posts.
We also retained the original centre run and the two floor changes.
That makes 48 deliveries per load, with 47 distinct starts because
the centre appears in both series. Both unpowered controls failed
to lift the heavy box level and clear of both posts.

| Across the complete trials | One carrier, 5 kg | Two carriers, 20 kg |
| --- | ---: | ---: |
| Successful deliveries | 48/48 | 48/48 |
| Distance carried | 10.5232–10.5499 m | 10.5057–10.5411 m |
| Smallest rise above the rack in transit | 98.5 mm | 72.3 mm |
| Mean vertical support per person | 49.05 N | 96.05–100.16 N |
| Lowest support in any half second per person | 45.48 N | 63.43 N |
| Alternations of feet per person | 44 | 44 |
| Ticks with both feet off the floor | 0 | 0 |
| Worst accumulated skid per foot | 1.030 m | 1.199 m |
| Largest momentum residual in transit | 0.000011 N s | 0.000086 N s |
| Highest speed on first table contact | 0.1806 m/s | 0.1993 m/s |
| Minimum distance from a person in the final second | 224.6 mm | 199.2 mm |

Each person must supply 60% of their equal share in every rolling
half second, so the two-person limit is 58.86 N per person. The
[trial](../../../crates/cli/tests/haul.rs) measures contact impulses
from the actual solver. It also checks whole-box momentum and requires
upward force from both forearms. Every joint is checked on all
2,910 ticks. The foot-slip limit stays at 1.50 m. The [first attempt](first.txt)
tipped the light parcel from −22 mm and ended with SIGTERM. All cases
ran again, including that one.

**What the film shows.** Each panel is one uninterrupted engine film.
Left is the centred 5 kg case. Right is the 20 kg case shifted forward
20 mm. Both use the same tick counter. The colour below the pictures
indicates the current part of the task. The distance is measured
between ticks 300 and 2340. The boxes rest on the orange surfaces
while the carriers withdraw. The boxes overhang the near edge.
The centre of the heavier box in the right panel rests 52.81 mm inside
the front edge and its nearest corner projects 80.97 mm beyond it.
The box remains level and still. The centre of the light box rests
93.42 mm inside with 37.87 mm overhang. These are pickups from a rack
on level ground. Skid, overhang, precise foot planning and a shared
start time are limitations. We have no evidence here about a sideways
shift of the load, lifting off the floor or an unexpected push.

## Reproduce the checks

Use the repository root with the [normal toolchain](../../../README.md).
On the current branch the delivery worlds opt into fresh contacts.
To replay this historical series the checker reads the two worlds,
director files and rules from the local Git object for `d160205`.
It leaves the checkout alone. Use a clone containing that commit.

```sh
cargo build --workspace --locked --bin eng
python3 -B scenes/body/rack.py docs/milestones/night-4-rack/trial.txt --jobs 8 > target/cli-replays.txt
diff -u docs/milestones/night-4-rack/replay.txt target/cli-replays.txt
python3 -B docs/milestones/night-4-rack/test_replay.py -v
```

For fresh measurements of the original forces, use the round 7
revision `a3fb32f` for the following commands. The serial test prints
each case under its label. The environment
variable adds the remaining millimetre positions to the default
regressions. Both the test and the replay start with no player inputs.

```sh
cargo build --workspace --locked --bin eng
AUTEUR_SWEEP_RACK=1 cargo test --workspace --locked --test haul -- \
    --test-threads=1 --nocapture > target/carry.txt 2>&1
python3 -B scenes/body/rack.py target/carry.txt --jobs 8 > target/cli-replays.txt
diff -u docs/milestones/night-4-rack/replay.txt target/cli-replays.txt
python3 -B docs/milestones/night-4-rack/test_replay.py -v
```

[The replay script](../../../scenes/body/rack.py) writes every variant
as a real text world, with its own copy of the original director file.
Each gets a new engine process. Read each line of [replay.txt](replay.txt)
as case name, last state hash, 64-bit digest over all 2,911 state hashes
and SHA-256 of the entire command-line trace. The first digest lets the
script compare the judged run with the actual file. The last lets a
reader compare two command-line runs. These are reproducibility checks.
An edited output log cannot establish which process created it. The
test is the source of the joint, impulse and contact measurements.

[Fifteen changes to the record](test_replay.py) must fail. In addition
to the identities and positions of the cases, check the exact SHA-256
of the serial judge readings. Exclude compiler paths, trailing spaces
and elapsed time. The critic removed all 960 lines of final positions,
contacts, motor readings, gait and support. This now fails, as do
single changes to forces, distances, steps or slip. Try using the
+11 mm trajectory for +20 mm or keeping the final hash and changing
the digest. The last two cases run the engine again.

## Reproduce the side-by-side film

Run the replay first to create the shifted world in `target/rack-replay`.
The current replay also stages the original sources in
`target/rack-replay/round-7` for the film commands below. Require
each complete trace to match the run without drawing. Repeat from
a new process and compare the PNGs and MP4 files before assembling.

```sh
set -eu
proof=docs/milestones/night-4-rack
out=target/rack-films
mkdir -p "$out"
for name in parcel tandem edge
do
    src=target/rack-replay/round-7/$name.world
    check=$name-box-+0
    if test "$name" = edge
    then
        check=tandem-box-+20
        src=target/rack-replay/$check.world
    fi
    for take in 1 2
    do
        dest=$out/$name$take
        target/debug/eng film "$src" --rules target/rack-replay/round-7/haul \
            --out "$dest" --size 960x540 --ticks 2910 --hashes "$dest.hashes"
        cmp "$dest.hashes" "target/rack-replay/$check.hashes"
    done
    diff -qr "$out/$name"1 "$out/$name"2
done
for take in 1 2
do
    ffmpeg -v error -y -framerate 60 -i "$out/parcel$take/tick_%06d.png" \
        -framerate 60 -i "$out/edge$take/tick_%06d.png" \
        -filter_complex "$(cat "$proof/steps.ffgraph")" -map '[out]' \
        -vframes 2911 -movflags +faststart -c:v libx264 -pix_fmt yuv420p \
        -crf 18 -threads 5 "$out/pair$take.mp4"
done
cmp "$out/pair1.mp4" "$out/pair2.mp4"
```

The [film checks](films.txt) apply to the same hardware and encoder.
The measurements and choices are recorded in [0076](../../decisions/0076-carry.md),
[0083](../../decisions/0083-rack-depth.md) and [0084](../../decisions/0084-rack-replay.md).
