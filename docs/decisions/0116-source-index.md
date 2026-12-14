# 0116 · Source queries

Provisional, chosen unattended. Build an ephemeral graph at each request from the resolved project. This avoids migrations, stale editor data and saved versions containing a second source of truth. Reconsider caching only after measuring larger projects.

Use the engine's pinned TypeScript symbol checker in a virtual file system. String searches also find comments, cannot tell which kind of value is read and miss local accessors. Match direct calls and simple one-argument forwarding readers. Preserve line and column and show computed arguments separately. Unrecognised constructs, callbacks, aliases and type errors may hide dependencies. This is navigation, never proof that a path ran. The engine's checker remains authoritative.

Use level-qualified keys for objects and connect each to the unqualified numeric reference a rule can use. Keep optional named groups in the game manifest so the author can describe concepts unknown to the engine. A reference can exist without a definition. Search descriptions too. Bound graph traversal by distance and link count. A single argument schema drives CLI and project MCP.

Test with `python3 -B -m unittest authoring.test_project.Workflow.test_project_index`.

## Reading evidence without a shell

Provisional, chosen unattended. Expose bounded source excerpts by indexed key. Resolve the locations from the same symbol graph used for navigation. Use the TypeScript parser's end positions for named functions, arrow functions and rule registrations. Coalesce overlapping line ranges, give each file its content hash, distinguish definitions from references and verify the full source inventory before returning. Saved versions retain their own line numbers. A filesystem path supplied as a symbol does not grant file access. The project server still makes no edits. Source lines contain project data and describe potential execution.

For a sound or write that appeared in a trace, attach a few lines around each candidate source directly. Bound this to twelve contexts per query, four lines each, with long lines marked. Keep the candidate label. A shared helper, computed cue name or inactive branch can make a static location ambiguous.

Index the words in dialogue banks as searchable text. Carry each observed message, speaker and reply back to a named source on the matching game revision. An alternate stage file can select a different script, so expose its location without a misleading index key. Compare displayed words separately from their file names and line numbers. Moving a sentence by one source line should not count as a presentation change.

## Reusing a parser result

Provisional, chosen unattended after profiling repeated MCP requests. Keep the last serialized TypeScript result in memory for one process. Compare the full ordered file names and texts, the engine declarations and the parser script contents. Always decode a fresh result and rebuild the graph from the current project. Worlds, recordings, engine digests and traces retain their own checks. Closing the server discards the memo. Restart it after replacing the installed compiler or runtime.

Run `python3 -B -m unittest authoring.test_project.Workflow.test_repeated_symbol_queries` to check reuse and a same-length edit with the old timestamp.
