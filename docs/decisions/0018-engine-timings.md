# 0018. Measure the one-second budgets inside eng

12 December 2026. The director kept both one-second thresholds and moved
the measurements inside the engine. The file format is **provisional, chosen unattended**.

`eng live --timings FILE` records one line per command, with the elapsed
nanoseconds followed by the command. The interval starts after the command
is read and ends after the answer, including the state hash, is computed.
For `step 1` this includes file reads, validation, compilation, reload and
the first tick. It excludes the editor, test scheduling and transport.
OS preemption during that interval still counts. The clock never enters
the simulation. A separate file keeps live and MCP answers identical.

To replace the file with a different sink, change `live` in the CLI and
the two M2 and M3 test readers. The threshold stays one second.
