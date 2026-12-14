# 0122 · Checked edits

Provisional, chosen unattended. A human or an agent can propose the same narrow JSON change. Read position fields by stable ID from one declared world. The offline viewport is a schematic view for placement. It never writes project files directly. Source text stays authoritative. Keep the edit and undo paths local to the CLI.

Check each original field and the owner's locks, allow unrelated edits made before validation and reject duplicate targets. Preserve line endings, original indentation and comments. Validate a candidate in isolation using the native loader. Reserve the reverse operation in .auteur/edits, then replace the one source file on its own filesystem. Undo has the same checks as a forward edit, including locks and stale values. A successful load still requires replay and director review.

The publishing lock coordinates Auteur writers. A source inventory check catches intervening changes during validation. An arbitrary external writer can still race the final check and rename. Keep the project under version control. The lock directory can be removed after a crash once no publisher is running. Reopen stale editor exports after changing source. Whole-scene serialisation would lose comments and overwrite unrelated edits.
