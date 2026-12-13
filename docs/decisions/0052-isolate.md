# 0052. Dispose the native isolate while V8 workers can still run

**provisional, chosen unattended**

The original Windows spread tests got the expected final lines from
Grid and Menu but timed out waiting for the child processes. Night 3
moved the watchdog join out of thread-local cleanup. The V8 isolate
itself still lived until that cleanup. V8 158.1.0 calls into the
platform during `OwnedIsolate::drop`. Worker availability at that
point in process shutdown is uncertain. We have no stack trace of
the original hang.

Give simultaneous rule contexts on one thread joint ownership of one
native isolate. Keep a weak lookup on that thread. Drop the global
context handle first, then the timer, then the native isolate before
returning control to the caller. Old and replacement contexts can
still close in either order. The last native handle must already be
invalid at that point. A subsequent load gets a fresh isolate.

The [lifetime test](../../crates/script/src/budget.rs) observes V8's
own handle both before and after disposal. The [process check](../../crates/cli/tests/shutdown.py)
starts four independent processes at a time and requires their final
answers, closed pipes and successful exits. Run it on both debug and
packaged builds. The 250 ms rule deadline, 120 s process deadline and
CI time limits are unchanged.

Undo by restoring the strong thread-local isolate in
`crates/script/src/v8_runtime.rs` and the matching watchdog lookup
from `a6b6256`. The lifetime regression would fail again.
