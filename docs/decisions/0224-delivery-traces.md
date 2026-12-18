# 0224. Read the campaign events needed to check a package

A package comparison needs every state hash, the controller stream, the
authored results and the ordered checkpoint events and sounds. The complete
pose of every body is expensive to write. A rematch in *The Last Sounding*
generated 305,584,324 bytes of temporary trace data on its first pass.

## Decision

Add `--details events` to the [selected campaign trace](0223-input-responses.md).
It keeps the existing columns and appends `event` and `sounds`. A rule can
emit multiple sounds in one tick. Keep their order, including positions,
gains and channel changes. Omit the option for the original six columns.
The ordinary full trace remains available.

```sh
eng run scene.world --levels game.levels --rules rules --inputs takes/rematch.log \
  --ticks 28251 --hashes states --trace report.tsv --watch - --details events
```

The Python delivery check selects the union of the case's measured and
outcome values. An empty selection uses `-`. A case needing more than
24 fields, an unsupported name, a physics budget, required detailed
observations or another trace mode still gets the full trace. A pinned
engine that rejects the new arguments before starting gets a regular run.
A failure during play still fails the check. Other callers that need
poses continue to get them.

## Evidence

In the same editable High Water rematch, both passes produced identical
state files, reports after removing timing, 2,874 cues, 12 game events
and the exact input suffixes for 11 restarts. The smaller trace used
1,500,141 bytes, a reduction of 99.5%. The complete package reports
for eight cases were byte-identical across the two trace modes, with
96,542 states and 32 verified checkpoint restarts. Their SHA-256 was
`3faccb4dcb8d9aa26e51970e99f4ca79ef536ad4410377d7b01f6b4a420df644`.

The two-worker checks took 18 minutes 35 seconds and 15 minutes 51 seconds
on a shared computer. Load varied between the runs. Replaying all the
prefixes and resumed suffixes still accounts for most of the work.

```sh
cargo test --release --locked -p cli --test watch --test levels --test audio_mix
python3 -B -m unittest authoring.test_parallel_delivery authoring.test_release
```
