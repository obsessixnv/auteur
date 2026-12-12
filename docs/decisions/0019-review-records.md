# 0019. Give the director a local page and keep the evidence

12 December 2026. **provisional, chosen unattended**. The director asked
for review in MCP and live sessions and for decisions saved in the project.

`review 120` in a live session and `review` with `{"ticks":120}` over
MCP use the same code. The comparison is between the world on opening
the session and the file on disk now. That baseline survives a sync.
It includes the original director settings. Fixed edits and director
drift are refused. Both sides start at zero and use the same inputs and
current rules. This compares world edits. Reviewing changes to rule code
itself would require keeping a second version of the rules.

The agent receives an ID, an HTML path and a URL for the director. The
session keeps one page available at a time. A new review or the end of
the process closes the previous URL. All pictures and styling are local.
A static file cannot write to the project from a browser. The live page
can, via a listener restricted to 127.0.0.1 and the current page. An
explicit browser choice posts to that origin with the review ID. The
agent tool list has no power to approve. Anyone with local command or
file access is trusted. The ID detects mismatched evidence, not identity.

For a saved film, the director runs `eng decide ID approve` or
`eng decide ID reject` in the same project. Keep the pending evidence
in `target/reviews` until deciding. A choice creates
`review/records/ID.json` once. The record includes both complete lines
of every change, the view, tick range, both hashes, hashes of the images
and the judges' readings. Changing the world while watching cannot
change the evidence being approved. A second choice cannot overwrite it.
The project root is the nearest Git root above the working directory,
or the working directory in an unpacked project. Nothing is auto-committed.

To undo the baseline choice change the opening world in `mcp::Session`.
To replace the listener change `review::local` and the page's click handler.
To change where decisions live, replace `review::record`.
