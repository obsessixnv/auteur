# 0277 · Identify the pictured revision and inspect it at delivery size

Provisional, chosen unattended on 19 December 2026.

When reviewing a combat take, a useful first request is the impact,
the anticipation and the recovery. An author may ask for these in the
order they found them. `screens` accepts one to six distinct picture
numbers, then orders them before the single native replay. A duplicate
number, including the same number with extra leading zeroes, is an error.

A baseline requests the saved copy itself. The JSON names the revision
in `drawn` alongside the baseline label, fingerprints, picture numbers
and hashes. An author comparing two revisions calls the tool twice.

Use the same total pixel limit as the still exporter. Keep 960×540 as
the default. Larger pictures raise the PNG byte budget in proportion
to pixel count. For large batches use `--out` to avoid inline copies.
Edge measurements still use the original 960×540 strip and row thresholds.
Reject other sizes with `edge` until those thresholds have their own tests.

## Checks

`python3 -B -m unittest authoring.test_screens` passed three tests.
The native fixture requested 508 then 0, exported 480×270 PNGs in
chronological order and matched both state hashes against the original
960×540 take. The explicit default preserved the original metadata.
The saved revision kept its own source fingerprint. Invalid dimensions
and incompatible edge requests left the output directory absent.
