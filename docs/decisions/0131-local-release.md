# 0131. Verify the archives a creator hands off

Status is provisional, chosen unattended.

A local export should never reuse an output folder. During a manual packaging run, a reused path let one game's preparation overwrite another game's local logs. The archives survived. A creator should also be able to check the extracted files without maintaining a private script.

`release` snapshots the same source inventory as `save`. It refuses hidden files except the root .gitignore after the usual local directories have been excluded. Each ZIP uses normalized permissions and timestamps and is read back in full. Compile the extracted source, then relocate the extracted standalone runner and data. Compare fresh reference and shipped states for each full campaign by default. A caller can narrow that set. Report every omitted case including stage fixtures. Optional resume testing requires a save along every route selected for a restart.

The release appears in a new directory only after all selected checks pass and the engine, editable source and archive hashes still match. A failed gameplay expectation returns the case report without a release. Never update an earlier release in place. Use `build` separately to inspect a failing game.

The report covers the native target on the build machine. Playback, accessibility, device support, visual and audio quality, other operating systems and redistribution rights need separate review. This operation never signs, uploads or publishes anything.

Some tools extract every member without execute permission. Restore that bit on the editable ZIP's root game script only if its bytes match the installed launcher. A custom script without execute permission needs inspection before export. The source tree remains untouched.

## Locate a failed verification run

Provisional. A native deadline can expire in a long release run. Preserve the subprocess exception and report the case and phase on the CLI. Use the resume anchor for prefix and resumed playback. On a failed source replay, read only the trace header and last MiB. Report the last complete, valid row when available. It tells us what was observed before the failure. It cannot establish when a rule caused it. Shipped playback has no corresponding source trace in progress, so never report an earlier phase's picture. Keep the existing deadlines.

## Reopen the editable source

Provisional. Save SHA-256 of the entire ordered source state log for each campaign. A collaborator can use a trusted checkout, engine and release report to run `verify-source` on an extracted project without invoking either archive's launcher. Recheck the file inventory, engine digest, recorded inputs and case selection before replay. Compare the result, score, required tool observations, count and digest of all states. A report without state digests gives incomplete evidence and a nonzero exit. List untested cases even on a successful subset.

Use SHA256SUMS to check archive bytes and the report against a trusted copy. Neither the file nor the report authenticates its own origin. Inspect the game before running its rules. Source replay uses a temporary copy. It does not certify the shipped executable or its save handling. For those checks qualify a trusted native package with `verify-build`.

## Restart a package at every save

Provisional, chosen unattended. Use `--resume-all` with `release` or `verify-build` for games where a later checkpoint matters. The first-save check takes another path through all later saves without reopening them. A stage transition can also persist progress. Include both checkpoints and exits. Compare the package's complete save event sequence with the source even without restart checks. Two programs can give equal hashes at every step and disagree about which saves exist.

For a chain, require a contiguous source trace through the last picture and the same save events as the source log. Play to the first anchor in a private folder. Restart with the resulting file, advance only as far as the next save, and continue until the end. Split the raw input stream after the step that earned the save. Start each segment by reasserting held keys and axes. Keep the digest of each actual save and compare the resumed picture numbers, hashes and combined event sequence. The boundary state is observed at the end of one process and again at the start of the next. Count each observation in the segment totals. A save on the final picture is compared as an event and has no subsequent step to test.

Each restart can require the native runner to replay an earlier prefix. Limit this mode to 64 campaigns at a time and 32 restarts per case. Refuse an over-budget chain before launching its first restart. Retain the five-minute deadline on each native process. The default `--resume` shorthand for one restart remains available. A chain verifies continuation from earlier restarts. It does not prove that the bytes of every save match a separate uninterrupted run or that a save transfers across builds.

## Select which recordings must restart

Provisional, chosen unattended. Short recordings can finish before a checkpoint. Excluding them with `--cases` also removes their state and save-event comparisons. Automatically skipping campaigns without saves would let a missing checkpoint pass unnoticed. Instead, `release` and `verify-build` accept `--resume-cases` alongside `--resume` or `--resume-all`. Require distinct exact names from the full replay set. Without that option, the restart requirement still applies to every replay. The 64-campaign limit for `--resume-all` counts the requested restart chains.

A scoped report records `resume_plan` with the mode (`first` or `all`) and case names in replay order. Before accepting a successful report, check that its restart evidence matches the plan. `verify-source` checks this consistency even when reviewing a subset of the source recordings. Only a native replay can establish save behavior. Keep the executable and archive commands local to the CLI.

## Verify multiple campaigns at once

Provisional, chosen unattended. Release, verify-build and verify-source can run one to four independent campaign checks concurrently. Default to one worker. Start longer campaigns first when parallel. Each campaign owns a trace folder, input suffixes and a save slot. Complete a chain in order. Never restart two segments of one campaign concurrently. Report in the requested order and preserve the original exception context. Wait for active checks before removing shared temporary files. Job count and timing must have no effect on archive contents.

## Include a player guide

Provisional, chosen unattended. A binding list alone did not explain how to choose the long route with one person at the keyboard. An optional local UTF-8 Markdown file can travel in the native ZIP as PLAYER.md. Preserve the original bytes, link it from the standalone README, and record its digest. Require a regular file up to 64 KiB with text, no NUL and no symlink. Verify it again before publication. Leave development-only instructions in the editable project.

## Verify all package data and portable archive names

Provisional, chosen unattended. A test added a file in data/review during verification and the earlier verifier skipped it. The game runtime checks every supplied data file. Use the same complete file set for both the original and the relocated package and repeat the engine, executable and data checks at the end. Keep the existing local exclusions for editable projects only.

Check paths before creating the ZIP. Reject reserved device names, unsafe characters, invalid endings, and conflicting spellings of a file or directory under case folding and canonical Unicode normalization. An archive can be valid on Linux and still lose one of two files on extraction to a case-insensitive volume. This check is a compatibility guard. It cannot certify a game on a second operating system.
