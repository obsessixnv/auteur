# 0072. Attribute deliberate breaks to specific tests

**provisional, chosen unattended**

Run twenty new edits against all eight crates. Each edit lives only
in a disposable Git archive. Check the source files against the
commit before applying a single replacement. Restore the exact bytes
in a finally block and verify them against Git before proceeding.

Use the relevant Cargo test targets for each break, with no test name
filter. Exercise their union before and after the batch. A missed
break means these targets passed with the fault present. Other,
unrelated tests may also exercise that code. Run the entire clean
workspace separately, including the opt-in measurements.

Keep the first pass, even when a test misses a break. Add regressions
to the unchanged production code and rerun all twenty. Require the
[specified test names](../milestones/night-4-breaks/expected.txt) to
appear in the failure lists with a panic each. A link failure, build
error, skipped test or unrelated failure does not count. Refuse to
compare different production sources.

To undo this choice, use the individual commands and replacements in
[the experiment](../milestones/night-4-breaks/) directly. The new
regressions are ordinary Cargo tests and remain independent of it.
