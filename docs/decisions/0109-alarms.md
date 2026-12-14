# 0109. Reuse an earlier alarm on the rule watchdog

**provisional, chosen unattended**

A macOS job stopped during a character cue after 15 complete
performances. Another host stopped on small sound and script cases.
The error identified the rule and budget. It could not distinguish
time spent executing, time waiting for the host, or a late check.

In [the watchdog](../../crates/script/src/budget.rs), keep a record of
when the worker plans to wake. When arming a deadline, wake an idle
worker or bring forward a later alarm. Otherwise leave the timer
alone. At each wake, read the live deadline again. Disarming and
termination still take the same lock. Always wake on shutdown.

The engine measures elapsed wall time as before. Neither guard gets
extra time. The rule has 250 ms, the host guard has 2 s. The last
rule still covers collection of commands and the return to Rust.
On failure give the name, budget, measured interval up to the first
observed expiry and whether it happened on the worker, at rearm or
at completion. These measurements include host scheduling delays.
They do not assign blame.

Test the exact boundary through all three paths. Give the worker
a sequence of later deadlines, disarm between them and let an old
alarm fire. Exercise actual infinite loops at 20 different positions
in a seeded order. Verify the whole good response after each, then
force the longer host deadline and recover. Rerun the same 20
direction trials that macOS attempted.

Undo by restoring the previous notification and diagnostic logic in
the watchdog. Keep the deadline and interruption tests. No new
dependency.
