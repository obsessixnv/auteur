# 0017. Reject outside state and interrupt overdue rules

12 December 2026. The director decided to refuse stateful rules at load,
remove Date and stop a rule over budget. The implementation and limits
are **provisional, chosen unattended**. This updates 0006 and 0007.

* The pinned TypeScript 7 compiler receives a private copy of its ES2023
  declarations without Date or its constructor. The installed files are
  untouched. The test checks both use as a type and use as a value.
* Before V8 runs any file, the TypeScript parser inspects the emitted
  JavaScript of the whole rule set, including shared files. The parser
  bridge uses the already installed Node and TypeScript packages in a
  development checkout. It sends source over stdin to a virtual project.
  A text search would misclassify comments and local variables. Running a
  rule twice would miss a conditional write and could itself hang.
* Direct registrations, synchronous helpers and literal constants can
  live at file scope. Mutable variables belong inside a callback. Keep
  cross-tick state in the world. The check rejects direct writes to
  outside data and factory closures. V8 also freezes constant data at
  load. This is a conservative authoring check. Computed or indirect
  writes may fail at execution time. It is not a security sandbox.
* A failed reload keeps both the previous rules and the previous world.
  A single sleeping worker per V8 isolate can interrupt an execution.
  Each rule has 250 ms, about fifteen 60 Hz ticks. Script loading and the
  host entry point have a separate two-second guard. Neither deadline
  advances the world. A timeout is an error, all commands from that tick
  are discarded, and the isolate can run again. These elapsed-time
  limits can fire under heavy scheduling delays. V8 exposes an interrupt
  handle, with no portable instruction counter in this API.

To undo the parser choice, replace `script::check` and its embedded
`rule_check.mjs`, keeping the load-time tests. To replace the declaration
filter, change `script::standard_library`. To retune the watchdog, change
`RULE` or `LOAD` in `script::budget`.

## Windows shutdown

**provisional, chosen unattended** after the first native Windows build.
The Topple replay returned the expected hash and then aborted while
joining the timer worker. A worker owned by a thread-local variable
can survive until Windows has stopped the process's other threads.

The V8 contexts on a thread now share ownership of the worker. The
thread-local callback lookup holds a weak reference. Dropping the
last context stops and joins the worker while the caller still owns
the session. Overlapping reloads use the same worker. A later load
can start a fresh one. Both time limits and the interrupt path stay
the same. The lifetime test checks reload, shutdown and restart.

To replace this choice, change watchdog ownership in `script::budget`
and `V8`, retaining cleanup before thread teardown.

## Locate a timeout across parallel replays

Provisional, chosen unattended. A failure during one of several parallel game runs needs a process and a time to correlate with a system trace. Capture wall time only after the monotonic deadline has failed. Keep the first detector, elapsed duration and rule. Report the process ID and detection time in Unix milliseconds. Add the stage and both input tick numbers to campaign step errors. The diagnostic timestamp never enters the simulation, a save or a replay.
