# 0100. Pause to leave a director note

**provisional, chosen unattended**

In local `eng play`, F8 freezes the current picture. Type a short
line, edit with Backspace, press Enter to keep it or Escape to
discard it. F8 a second time also discards. Limit the line to
160 characters. Leave host and guest clocks alone. Game inputs
and rules have no channel for writing a director note. Typing
while paused must have no effect on a replay.

Store a note as a separate record under `review/notes` in the
current project. Include the exact replay snapshot, the input
prefix, a PNG of the game before adding any note overlay, the
world path, absolute tick, state hash, current view and renderer.
Use the game's actual state, in-memory assets, current camera
and on-screen text at the requested play size to render the
PNG. Never read the desktop. Match the fixed film renderer and
check its settling criterion. The first save can take longer
than later ones. Keep that time outside the game clock.

Record a rehearsal supplied to `eng play --rehearse-notes` as
a rehearsal in the files, review and agent interface. Exercise
the same editor, clock, capture and store for these inputs.
No event in an ordinary game log should enter that path.
Keep the test projects disposable. No fabricated director notes
in the real review directory.

Expose matching notes with `notes` and `note ID` in live and
MCP. List the notes from both world paths on a newly generated
review page. Past observations are independent of approval.
The game may have changed since that moment. Show the actual
paused picture even when the comparison ends before its tick.
Include evidence for detecting corruption. Anyone with local
write access can still change a project and recompute a checksum.

## Checks fixed before the first full run

- At least 20 seeded keyboard sequences with typing, cancellation,
  release and empty-line checks. Confirm the editor does not also
  send actions to the game. Check full-size lines for clipping.
- Save at least 20 varied paused ticks in real game windows.
  Verify the exact tick, state, picture bytes and text. Restore
  each snapshot in a fresh process and compare at the saved tick.
  Compare the continued play against an uninterrupted recording.
  Match each saved PNG to that tick of a separate film.
- Retrieve through both agent interfaces and the review page.
  Include special characters, unrelated files, old notes and
  corrupt evidence. A note must never gain the right to make
  an approval or become markup.
- Use at most 180 seconds per test window, film or agent session
  and 30 seconds per short snapshot check. Record the time taken
  for saves, including the first one.

For restoring a picture with many moving parts, group consecutive
pure pose edits for one tick in increasing body ID order. Keep
structural changes and repeated IDs separate. Preserve every edit
in the serialized history. Check against applying edits one at a
time for 24 varied starts, including sleeping bodies. Refuse all
invalid masses and missing bodies. On the train require exact
hashes on restore and for six more ticks across at least 20
different starts, each command within the same 30 second limit.
Undo that optimisation by replaying each edit separately in
`Kernel::restore`.

Reserve the scrollbar gutter of the picture at 1× and 2× so that
adding a scrollbar cannot shrink the larger image. Keep 40 checks
of the real browser layout and controls at 20 pairs of seeded
widths, within 1% of the original width for the 2× zoom. Use the
machine's existing browser and bubblewrap only as optional local
test tools, with an empty profile and no network. Remove the
`scrollbar-gutter` setting and the optional check to undo.

Undo by removing the optional editor and capture in play, the
read-only page section and the two read-only commands. Existing
records remain plain files. No new dependency.

## Keep damaged notes local to their world

A damaged manifest denied access to the director's notes for every
game. Keep a disposable fingerprint of the project-relative world
under `review/note-worlds/ID`, checked against that specific ID.
Publish the small hint before the four evidence files. An orphaned
hint never creates a note. Read the hint only for a failed manifest.
When it identifies another world, report the offending ID on stderr
and continue. A bad note for this world still stops the read. A
damaged old manifest without a valid hint also stops the read.
Checksums cannot authenticate a local writer.

[Rehearse](../milestones/night-5/round-2/notes/isolation.py) two
byte-identical worlds at different paths. Break 20 manifests.
Require the correct note ID in the error, identical valid results
in the other game, and no new decision. Use the same session budgets.
Undo by removing the hint write and the exception for unrelated
damage. The four original files and IDs remain unchanged.
