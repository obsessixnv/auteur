# Did the arm follow the captured wave?

[measure.py](measure.py) compares the opening of Lantern Run with the
same opening driven by the [tracked side view](tracked.json). It reads
the simulated rigid bodies at 60 Hz. Each run covers the first 660 ticks
of the `lantern` campaign, including the cut to the yard.

## Reproduce

Start at the repository root with the [build prerequisites](../../../BUILD.md)
and a trusted release engine. The example creates two editable projects
in a fresh temporary directory. If you have those projects already, run
just the two measurement commands with their paths.

```sh
export AUTEUR="$PWD/auteur"
export AUTEUR_ENGINE="${AUTEUR_ENGINE:-$PWD/target/release/eng}"
here=docs/milestones/arm-capture
work=$(mktemp -d)
./auteur new "$work/original" --template lantern-run
python3 games/clocktower/act.py "$work/original" "$here/tracked.json" "$work/capture" \
    --size 720x960 --facing right
python3 "$here/measure.py" "$work/original" --tsv "$work/original.tsv"
python3 "$here/measure.py" "$work/capture/game" --clip "$work/capture/arm.json" \
    --markers "$here/tracked.json" --tsv "$work/capture.tsv"
```

The script uses `auteur inspect` for rule order and the input path, then
`eng run` with trace, hashes and a motor request sample. It prints JSON.
Exit 0 means the checks passed. Exit 1 means a motion tolerance failed.
The optional TSV must be a new file. Its 162 rows contain original and
blended targets, measured angles in radians and wrist coordinates in metres.
The original curve has no raw clip columns.

## What the numbers mean

Decision 348 applies clip sample 0 to picture 349. Sample 161 produces
picture 510. The report checks those ages, every state hash against the trace,
and the cut at 660. The last platform pose is picture 659.

* Hinge angles come from the relative quaternions of the chest and upper
  arm (10 and 33), then the upper arm and forearm (33 and 34). Negative
  rotation about local X raises the arm. The wrist is the inferred tip
  0.17 m below the forearm centre in its own frame. Coordinates start at
  the shoulder and use chest axes. The rig has no independent hand.
* The original reference reconstructs the analytical greeting and the
  remaining arm swing from recorded footprints. The clip reference blends
  the fitted samples with rest at (0, −0.23) radians. The residual stride
  may change that estimate by at most 0.001 rad. The actual motor requests
  are sampled once at picture 401, with a 0.002 rad tolerance.
* For the clip, the script checks the world and helper digests and sample
  table. With `--markers` it also checks the marker digest and independently
  reconstructs the angles from the right-facing image coordinates. The
  maximum discrepancy allowed is 51 nanoradians for seven-decimal rounding.
  This checks the recorded points through interpolation. The recording
  itself can still contain tracking or projection errors.
* Root mean square errors use every sample at its original time. The
  separate lag estimate searches 0–15 ticks in 0.1 tick increments by
  linear interpolation. Neither lag nor aligned error changes the verdict.

## Opening-specific regression thresholds

| Measurement | Pass condition |
| --- | --- |
| Shoulder and elbow tracking | Each RMSE ≤ 0.20 rad and peak error ≤ 0.70 rad |
| Wrist tracking | RMSE ≤ 0.15 m and wrist reaches shoulder height |
| Wrist versus measured arm angles and 0.32/0.34 m links | Disagreement ≤ 0.003 m |
| Pelvis and shoe centres, horizontal drift from picture 348 through 659 | Pelvis ≤ 0.10 m and each shoe ≤ 0.03 m |
| Chest tilt over the same interval | ≤ 15° from vertical |
| Fall indicator, pictures 0–659 | No pelvis below 0.65 m or chest tilt above 60° |
| Recovery, pictures 540–659 | Both hinges stay within 0.06 rad of rest |

These thresholds apply to this rig, recording and stage geometry. The
fall indicator is a pose test. Shoe drift measures centre displacement,
so it can miss rotation around a planted foot. Watch the film to judge
the acting and run the complete campaign separately for gameplay coverage.
