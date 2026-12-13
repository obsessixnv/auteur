# 0016. The director owns the entire check

12 December 2026. The director decided ownership, distinct bodies and the
required end marker. Marker spelling is **provisional, chosen unattended**.
This updates 0004, 0008 and 0009.

Move each intent, both its local anchors and its tolerance together into
the adjacent `.director` file. The world still owns the anchors of joints.
An intent needs two distinct, existing bodies. Each ID denotes one thing
across both files. The session takes one approved copy at open, and checks
for drift on each judge run. A new process still trusts the director's file
it opens. Git review of that file remains important.

The last nonblank line of a world is `world.complete`. A marker by itself
deliberately declares an empty world. A zero-byte file or an otherwise
valid prefix without the marker fails before any transaction. A second
marker or data after the marker also fails. Snapshot and M1 scene syntax
are unchanged. A checksum would also detect edits in the middle, but
would add a change to every single-value diff. To change the spelling,
update the reader and writer in `store::format` and migrate the examples.

The old public mixed-text helper has been retired. Judge test fixtures
split the two texts before calling the same reader as a live session.
The audit's two forged lines are tried in both files in the M4 MCP test.
