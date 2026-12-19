# 0274 · Identify the engine before starting a project

Provisional, chosen unattended on 19 December 2026.

The first Harrow Saltern trial inherited an engine pinned for an earlier
equipment check. The author read the latest declarations but could use
neither spot lights, camera clearance nor a stain call. The binary and
current runtime both played the recorded win through 3,661 equal states.
Even six native frames matched byte for byte. The author needed to know
about the mismatch before choosing how to build the scene.

## What to check

Run `./auteur doctor` from the checkout, or `./game doctor` in a game.
The latter is also a read-only project MCP tool. It returns the selected
path, the presence of an explicit pin, the executable SHA-256, native
revision, build profile and target, compiler and declaration status.
A caller can inspect `engine.status` for `current`, `different`,
`unidentified` or `missing`. The process returns 1 for a failed check.
A current revision only establishes agreement on the tracked native inputs.
Check the actual project and its recorded outcomes too.

* The [build script](../../crates/cli/build.rs) and `eng --version --source PATH`
  share a [reader](../../crates/cli/native.rs). It visits the workspace
  manifests, lock, toolchain, embedded review page and rule API, plus
  native sources and shaders in stable path order. LF and CRLF give
  the same result. It also covers uncommitted changes. A copied
  `eng --version` works without a checkout.
* The 64-bit FNV identifier is a change detector. Replay and packaging
  retain exact binary hashes. Varying build flags or toolchains can
  change the executable without changing its native source identifier.
* The compiler check needs the pinned TypeScript version and its
  adjacent library. A JavaScript launcher can report the right version
  while failing the native declaration lookup. Node must be on PATH.
* A game's `engine.d.ts` might be an older copy or locally edited.
  Compare it with the checkout before editing. The doctor never writes
  to the project, reinstalls tools or overrides an explicit pin.

The package version alone stayed at 0.1.0 through incompatible changes.
A Git revision would miss local edits and require metadata in source
archives. Automatic rebuilding risks switching a recorded campaign to a
different simulation. Keep the diagnostic explicit.

## Checks

Run `python3 -B -m unittest -v authoring.test_doctor` with the freshly
built launcher. A second checkout in another directory must match,
including after a newline conversion. A shader edit must change the
comparison while preserving the original identifier. CLI and MCP must
agree, stale declarations must survive intact and a legacy pin with a
missing compiler library must be reported without replacement.
