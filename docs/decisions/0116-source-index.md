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

## Find a prompt by its words

Provisional, chosen unattended. Collect string literals and individual template fragments from the TypeScript syntax tree. Associate each with its enclosing indexed rule, function or file. Search within each fragment, ignoring letter case and repeated space. Return up to three source locations per owner, with 160 characters of text each. Keep these out of dependency edges. Include top-level strings when requesting source for their file.

A syntax tree excludes comments. It cannot establish that a string was displayed. It also cannot match a complete label assembled from several expressions. Use a short fixed phrase to find a candidate and inspect the surrounding source alongside the observed picture.

## Follow a rule to its data

Index an initialized top-level TypeScript `const` with a simple name as `const:NAME`. Give directly assigned arrows and function expressions `function:` keys so calls remain separate from data reads. Keep literal searches in top-level data anchored to the file. Destructuring and indirect function aliases remain outside this check.

Link each direct use by compiler symbol identity, resolving the value of shorthand object properties separately. This keeps local shadows and unrelated property names out of the result. Skip type queries. A read identifies a possible dependency. Use a recorded run to check execution.

Run `python3 -B -m unittest authoring.test_project.Workflow.test_constant_index` for CLI and MCP coverage.

## Read a referenced rule line

Provisional, chosen unattended. A fresh agent passed the file name straight from a reel comparison to the source tool. An indexed symbol lookup could return only the declaration, with the referenced line on a later page. Accept exact project-relative paths from the inventory of enabled TypeScript sources. A path followed by a colon and one-based line number selects just that line by default. Keep the existing symbol lookups, context limits, result offsets and saved-version checks.
