# 0286. Seal the runner on the copy handle

Provisional, chosen unattended. Extends [0105](0105-build.md).

In [job 155782464886](https://github.com/obsessixnv/auteur/actions/runs/50487442696/job/155782464886)
the copied runner test failed with Windows sharing violation 32. The log
did not distinguish launching, cleanup and opening for append. Production
used three handles to the same destination in succession. A reader taking
a sharing lock after a close could prevent the builder from reopening the
new executable for writing.

Keep the private read/write handle from exclusive creation through copy,
compatibility checks, the check for an existing game, appending rules and
manifest, sync and mode change. The file cursor is arbitrary after a
compatibility check. Seek to the end before appending. The path API still
supports callers with an existing private copy and delegates to the same
writer. There is no change in runner format or loader validation.

Exercise the handle with an empty file, a nonzero cursor in a copied
prefix, a second append, and a verified manifest. The integration test
still removes the input sources, clears the tool search path and checks 20
independent sessions. It now distinguishes launch and cleanup errors in
case another sharing conflict remains. Keep Windows CI as the platform
check. Run the package unit and integration tests and the CLI runner and
level relocation tests on Linux too.

The Windows packaging tests subsequently passed at 60172aa7. An
[earlier level build](https://github.com/obsessixnv/auteur/actions/runs/50490204779/job/155790985004)
identified a separate error 32 on the final removal of the temporary
directory, after all child process and verification checks. Limit the
wait there to two seconds and only to a Windows sharing violation. No
builder, playback or assertion runs twice. The audio comparison also
prints the exit status and diagnostics from the reference mix, which a
failed Linux run previously discarded.
