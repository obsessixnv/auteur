# Night 3

Started 12 December 2026, Prague. Local branch `night/3` from `14e016b`.
All commands run from the repository root unless noted. No remote pushes.
The director's own M5 film decision remains pending.

| Item | Work | Status |
| --- | --- | --- |
| 1 | Audit fixes | Passed |
| 2 | Remaining and new mutation checks | Pending |
| 3 | Review in live and MCP | Pending |
| 4 | Local play and controllers | Pending |
| 5 | Three clients at 40 and 100 ms | Pending |
| 6 | Fifth game from the author guide | Pending |
| 7 | glTF looks and capsules | Pending |
| 8 | Named sounds | Pending |
| 9 | Performance | Pending |
| 10 | Standing figure | Pending |

## 1. Audit fixes

**Passed.** The workspace run included the three opt-in measurements.
Summing its test summaries gave `115 passed 0 failed 0 ignored`. Formatting
passed. Clippy finished with three pre-existing warnings in net and M3.

Kept the original M4 tolerances. The old test for same-body intents now
covers hold, touch and plant. The two forged lines were refused in a
world, then tried in a director file after the session opened. All six
judge readings and the world hash matched an untouched control. Editing
the director file added two more failures. Starting an entirely new
session still trusts that session's director file.

`cargo test --locked --workspace --no-fail-fast -- --include-ignored --nocapture`
gave the following output, excerpted.

```text
test m2_empty_or_cut_off_world_is_refused_without_losing_state ... ok
m2_a_0: engine sync and first tick in 3.465664ms
m2_b_0: engine sync and first tick in 2.791293ms
m2_a_60: engine sync and first tick in 7.314341ms
m2_b_60: engine sync and first tick in 5.566224ms
engine reload and first tick in 201.468042ms
test m3_refused_files_preserve_both_rules_and_world_in_the_running_session ... ok
test outside_state_is_refused_when_the_set_loads_including_shared_files ... ok
test the_type_checker_has_no_date_constructor_or_date_type ... ok
rule "endless" exceeded its 250 ms budget
FAIL contact_distance 30: worst 0.2749 m at tick 1, tolerance 0.02 m, measured at 120 of 120 ticks
FAIL director 30.anchor2: the file says 0 0.3 0, approved is 0 0.03 0
FAIL director 31.intent: the file says touch 3 4, approved is touch 4 5
judges: 4 pass, 4 fail
test m4_two_forged_lines_cannot_turn_a_missed_grip_into_a_pass ... ok
```

A separate `eng live` probe put a push before an infinite loop and then
reloaded a corrected file in the same process.

```text
ok tick 0 hash 8cd658083390f878
error at tick 0: rule "never" exceeded its 250 ms budget
ok tick 0 hash 8cd658083390f878
rules test.ts
ok tick 1 hash 530083c946de229f
```

The first build overlapped edits to the rule loader and saw an old
interface. Rebuilding the dependent crate resolved it. My first forgery
test compared the initial interval to the next 120 ticks after settling.
It now compares matching intervals and checks both offsets, 0.2749 m
initially and 0.2650 m after settling. Both one-second budgets still apply.

| Provisional choice | How to undo |
| --- | --- |
| [0016](../decisions/0016-director-intents.md) spells the marker `world.complete` | Change the store reader and writer together and migrate world endings. |
| [0017](../decisions/0017-rule-guard.md) uses the pinned TypeScript parser through Node at load, with frozen constants | Replace `script::check` and its embedded script, keeping the load-time tests. |
| The compiler receives a clock-free copy of standard declarations | Swap out `script::standard_library`. |
| The V8 watchdog gives each rule 250 ms and loading 2 s | Adjust the two constants in `script::budget`. |
| [0018](../decisions/0018-engine-timings.md) records elapsed nanoseconds in an optional file | Replace the sink in `live` and the two test readers. |

**For the director** — No decision needed. The parser guards author mistakes.
It is conservative about top-level declarations. Indirect writes to frozen
objects can still be caught at execution time.
