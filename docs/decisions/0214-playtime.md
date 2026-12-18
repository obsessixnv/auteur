# 0214. Measure simulated time by visit, phase and raw input

Provisional, chosen unattended.

A director asked for a first visit lasting 15–30 minutes. A winning
take gives a duration. It does not distinguish an opening menu, an
approach to a fight, a pause and an ending. A visual agent can also
spend much longer thinking than an actual run of its recorded inputs.

`./game playtime` uses the public campaign trace. The interval beginning
at tick N belongs to the level and optional authored phase visible at N.
The raw controls come from the step into N+1, including a step that
changes levels. A final picture adds no duration. A local tick of zero
starts a visit, including a return to the same level. Count a handoff
from its takeover by default but check the original prefix as well.

Only classify time when an author supplies a public numeric field and
its codebook. Missing and unmapped values stay unclassified. Report
neutral and nonzero inputs separately from phases. Holding a sprint
can produce a long constant input. Reading directions can produce
a long neutral input. Neither establishes that the player was idle.

A [visual visit](0211-visual-journeys.md) carries a report, inputs and
original states. Check the digests and compare every tick. A window
recording needs its complete original state stream. A current project
case can be measured without a reference and reports zero matched
states. Checksums cover the controls, engine, source, report and
reference files that were actually supplied. This establishes replay
agreement, with no inference about player identity or wall time.

The first implementation streams through POSIX `/dev/fd`. It keeps
aggregate counts, up to 100 example visits and a single trace row at a
time, with a 4 MiB line limit. The regular hash stream remains bounded
by the campaign limit. On systems without the pipe interface the
command reports the missing capability before simulating.

Run `python3 -B -m unittest authoring.test_playtime`. The [cases](../../authoring/test_playtime.py)
cover an exact exit at the last tick, retries, held input, missing phases,
an input mismatch before a handoff and bounded output for an hour of
restarts. On Linux an independent 108,000-tick visual test matched all
108,001 states and located a single nonzero input at tick 107,995.

[Command examples and field meanings](../../authoring/AGENT.md).
