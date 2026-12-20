# 0313 · Record the observations a check reads

20 December 2026. A check of a second attempt at a fight wrote
372,621,799 bytes to a temporary trace. Its report needed 17 values,
the controls and the ordered events and sounds. It used none of the
body poses. Running several checks alongside renders put substantial
pressure on the build disk.

## Decision

Use the [event trace](0224-delivery-traces.md) for a simple case with
at most 24 values. Extend the native campaign trace with a separate
`--details checks` mode for larger reports and required tools.

```sh
eng run scene.world --levels game.levels --rules rules --inputs takes/smoke.log \
  --ticks 60 --hashes states --trace report.tsv --watch health,visits --details checks
```

Select up to 64 distinct value names, or `-` for no values. The native
writer records each tick, campaign hash, level, local clock, raw input,
values, event and ordered sounds. It also writes the subtitle and the
same contact, outcome, control and clipped-caption fields as an
interface trace. Existing watch modes keep their limit of 24 values
and bodies. Checks do not accept body selectors.

`auteur check` and delivery verification select the declared outcome
and peak fields. Include each required tool's reductions, changes of
value and increase triggers, including values read only by a tool.
Keep the full trace for layout, coverage, displacement, history,
physics or an unsupported selection. Requests for an explicit trace
still receive the detail requested.

A pinned engine that rejects the option before creating a trace
can run the original command, retaining any required interface or
story fields. Never replay a partial trace to hide a failure.

## Evidence

On the same engine, each pair below returned identical reports
apart from elapsed time, every state hash and every cue in order.
The test ran the shorter trace first for the doors.

| Case | States | Cues | Full bytes | Selected bytes |
| --- | ---: | ---: | ---: | ---: |
| Retry | 12,123 | 3,484 | 372,621,799 | 2,815,071 |
| Doors | 5,261 | 1,729 | 143,759,701 | 3,057,503 |

The complete set of 31 checks covered 159,967 ticks and wrote
57,537,155 bytes of temporary traces. All reports matched the prior
full runs except for elapsed time. The reduction concerns trace
storage. The simulation still runs every tick.
