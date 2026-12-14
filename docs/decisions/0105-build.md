# 0105. Make a relocatable game from two native runners

**provisional, chosen unattended**

A game build starts with the same checked native engine on each
platform. Use the existing read-only build jobs for Linux and Windows.
Use the pair from one revision. One `eng build` command should give
a director two ordinary folders. Use `--target native` to test one
platform with the same code. A release upload or an installer would
need a separate decision.

Compile and check the rules at build time, including their references.
Keep the exact JS and the binding list together inside each executable.
The trusted code is what was built into the program. There is no
option to load a different unchecked script from a path. Run it with
the same V8 host, deterministic math and per-rule deadline. Keep
the authoring checks intact on every source path. Do not copy Rust,
source trees, Node, TypeScript or an entire project directory.

Copy the game data that playback actually consumes. Include the
director, keys and optional story files. Validate the copy before
returning it. Use relative paths inside a data directory and start
relative to the executable from any working directory. Reject missing,
extra or damaged files at boot. Checksums catch accidental damage.
They do not authenticate the executable or a download. The user must
trust the native binaries. Output needs a new directory so an earlier
build cannot be lost.

## Before claiming success

- Run native Linux and Windows games from relocated folders without
  the checkout or a compiler on their search paths. Require 20 or
  more distinct seeded inputs including wins and losses and compare
  the full hashes against normal source runs.
- Start the real window from the resulting game on the local machine.
  Exercise a textured scene, audio, dialogue and motor animation. Try
  unrelated data, broken assets, bad rules and the wrong runner.
- Keep CI artifacts private to the repository's existing runs. Use
  only the existing runners and tools, without a new dependency.

Undo by omitting the packaging command, embedded startup and supporting
modules and removing the game checks from the engine artifact jobs.
The ordinary authoring and play commands remain independent.

## Validate the actual executable image

**provisional, chosen unattended**

A truncated file can still have a real header and format marker.
The [round three critic](../milestones/night-5/round-3/critique/README.md)
showed 20 that retained the marker and lost the entire executable
segment. Check the ELF program headers or PE sections, their stated
file ranges and the entry point. Search for the marker inside the
loaded image. Validate the copy about to be used before appending
the game. This detects a class of incomplete copies. The native
program must still come from a trusted source.

Undo by restoring the runner reader from `c55b3cb`. No new library.

## Connect the native tests to the delivered folders

**provisional, chosen unattended**

A native build on each host can work even if another computer
packages a different game for that host. Add the SHA-256 of every
file before and after each native test to the verification process.
Write the file names, initial digests and a single digest of all
labelled state sequences to the job log. Use the same two runners
from the repository's existing engine artifacts to recreate both
folders in one command and compare them with those digests. The game
folders stay in the build workspace. No additional CI artifact.

Undo by omitting the receipt lines and the paired comparison.
No dependency.
