# 0036. Keep native eng programs with their CI run

**provisional, chosen unattended**

The director requested Linux and Windows builds with no publication.
The [workflow](../../.github/workflows/ci.yml) builds `cli` in release
mode with the locked dependencies and pinned Rust on two native x86-64
runners. The build jobs have read-only repository access. Each can
finish even if a test job or the other platform fails. Test failures
still fail the workflow.

Each runner starts the program it will upload. It must reproduce all
601 hashes of the M1 trace and load the Topple rules, win with three
boxes and match the recorded tick 400 hash. These checks use no display.
The Windows controller imports XInputGetState directly from the system
`xinput1_4.dll`. The library filename follows the Windows bindings in
the pinned crate sources. The program needs no additional controller DLL
in its artifact.

The Linux artifact contains an inner tarball to preserve execute
permission through ZIP extraction. CI tests the unpacked file.
The Windows artifact contains `eng.exe`. Both use the repository's
normal artifact retention. Worlds, rules and the TypeScript compiler
stay in the matching checkout. There is no release or publishing step.

Undo by removing the `build-eng` job. This leaves both test jobs intact.
The XInput import is confined to `play::controller`.
