# 0121 · Review a recorded moment

Provisional, chosen unattended. Ship a local HTML viewer next to A/B reviews. Embed escaped, bounded observation data in the page and use the native PNGs for still pictures. Use the selected WAV clock for real-time playback. This works over a file URL without an account, model, web server, server-side writes or browser storage. At playback speed the browser may skip pictures. Pausing and stepping addresses the original frame.

A browser cannot safely overwrite the game or its director's decisions. A reviewer explicitly exports JSON containing the case, engine, source, baseline and recording digests, the two frame hashes, the comment and an optional normalised point. The project tool verifies the revisions and replay hashes before joining observations to a note. These checks cover state correspondence. They do not authenticate the reviewer or attest to unaltered image files. No comment is a formal director approval.

Test with `python3 -B -m unittest authoring.test_media`. For the browser, open a real review folder and try seek, step, both audio mixes, a pinned comment and an export. Keep the downloaded file outside active source.

Compare player choices separately using `review-takes`. This renders the same current source twice, using two distinct named recordings from a common starting stage. Keep the two input digests and case names in exported notes. Verify both histories and report both sets of controls. The original `review` command still refuses any change to a recording across source versions. A first difference in the cut need not be the first in the entire game.

## Inspect selected pictures

Provisional, chosen unattended. The participant and the author need the same camera and presentation. A campaign replay can request one to six strictly increasing absolute picture numbers with `eng run --pictures 0,48,93 --out NEW_DIR`. Use the same settled picture renderer as the participant. Keep the simulation, input, hash and cue sequence intact between those draws. Do not initialize a renderer on ordinary text or audio queries. The selection is independent of the film encoder.

The [project tool](../../authoring/AGENT.md#see-selected-replay-pictures) draws at 960×540 and verifies every state through the last selected picture on an isolated source copy. A saved project can supply the reference. Expose JSON plus image blocks to a connected client only on explicit request. An isolated picture can show clipping, framing or a stale prompt. It cannot establish how the action between pictures felt.

Run `python3 -B -m unittest -v authoring.test_screens authoring.test_media` with a graphics adapter and FFmpeg for the separate film test.

## Trace both sides of a pinned comparison

Provisional. A person can ask why a card preview or sound changed on one picture. Share the verified frame replay with the reel inspector. With `notes --context`, replay each unique picture once per side, check its state against the note and show the preceding decision. Limit the expanded query to six notes. Test the selected point against every UI rectangle before shortening the report. List matching controls and use their IDs to look up corresponding rectangles in the other revision. IDs can be reused in different stages. A match does not establish that the object is the cause of the change. Control content follows the existing redaction rules for text entry fields. An asset-only edit can change the mix without changing any issued sound command.
