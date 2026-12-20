# 0133 · Edit a film from recorded gameplay

Provisional, chosen unattended. A director wants to try a shorter opening, show a missed recovery and cut to a different outcome without changing the game. Store the edit as an ordered JSON list of cases and inclusive picture ranges. [Clocktower’s example](../../starters/clocktower/trailer.json) mixes two recordings. Show the cuts in a local player. Identify the source of each picture so a coding agent can inspect the move behind it.

## Time and evidence

Use the recording’s global clock. An exit changes the local level clock but keeps the next picture consecutive. Each output frame lasts one sixtieth of a second and has exactly 800 stereo frames at 48 kHz. A hard cut starts on the selected picture including any sound tails from the same run’s earlier history. Do not mix the previous shot across the boundary. An authored cut can produce an audible discontinuity.

Run the native film on a private project copy. By default render at most 300 pictures per temporary directory. Reconstruct the approach for each chunk. Compare every selected state hash and every byte of the WAV with a separate replay before encoding. The film trace must match the film’s hash log. A second simulation cannot judge the appearance of a frame. Preserve each PNG digest in the output map so a later capture can test it. This keeps only one chunk of temporary PNGs at a time. Replaying a long approach repeatedly costs CPU.

Send ordered PNGs into a single video encoder. Mux one continuous stereo track to avoid introducing AAC priming at each cut. Keep the uncompressed track. Require the selected resolution, decoded frame count, 60 fps, zero start times, stereo AAC at 48 kHz and both stream durations within 1 ms of the intended length. Discard partial exports on failure. The project and engine must still match at publication.

## Boundaries

Allow 1–64 shots and at most 36,000 pictures per edit. Check the plan with `--dry-run` before drawing. The renderer and FFmpeg run locally. A build supporting `film --levels … --movie off` avoids a redundant per-chunk encode. Older engines supporting film and headless mix can still produce reels. The caller chooses whether to share a video externally. Reels are a local CLI export. The player MCP does not gain access to case names, the edit list or the source.

The MP4 is compressed and its playback clock is approximate. Use `frames.tsv` for the precise output frame, case, absolute picture, state hash and uncompressed PNG digest. The offline page links the film to a trace command. Keep the matching editable project and recorded inputs alongside a published film when reproduction matters.

## Recut saved pictures without replay

With `--keep-frames`, publish a numbered lossless PNG for every output frame. With `--reuse PATH`, take selections only from a prior local export at the same resolution. Match the project inventory, engine digest, input digests and 60 Hz clock. Check the original frame map and WAV against the report, including each shot’s range and PCM hash. Verify the selected PNG bytes before sending them to FFmpeg. Use the exact 800 stereo frames indexed by the same source frame. Recheck the report, map and track before publication. Record the parent report digest and zero rendered chunks.

A missing source picture fails the edit. Avoid a hidden GPU fallback or a second generation of lossy media. The retained material can cost gigabytes, so it remains optional. These checks detect local changes against a trusted receipt. Someone who can rewrite the receipt and its contents can manufacture matching hashes.

Use the explicitly selected engine for the private render copy. If the same case and picture occurs twice, require identical states, PNG digests and PCM blocks. There is no unambiguous source for a new edit when the two occurrences disagree. Reject malformed shot lengths and map columns before encoding.

## Retain a long approach in one pass

Provisional. When the director opts into keeping every picture, render under the unpublished destination. Rename the PNGs into output order on that filesystem. Limit each pass to 9,000 pictures and the pixel count of 9,000 720p frames. This allows 1,000 pictures per pass at 3840×2160. The independent replay and PCM comparison still cover every picture. The default temporary storage limit stays at 300. Plan with the same retention flag as the export. For very slow scenes a long pass can reach the renderer’s ten-minute timeout. A director can split a shot into smaller consecutive ranges.

## Return from a cut to the controls

Provisional. Zero-based frame numbers match the first column of `frames.tsv`. An explicit selection keeps its integer across a video seek. Playing the film again resumes clock estimates. Step across a cut using the new shot’s case and absolute picture. Expose a trace and an all-player takeover with a suggested fresh log. Suppress takeover without a known recording bound and play keys, or at the last picture where no subsequent input exists. Gameplay can have stopped earlier. The offline page cannot inspect the current game files. Copied commands assume the matching project revision.

## Verify a reel before a live jump

Provisional. Use the same frame numbers in the offline player and `jump`. Resolve the full edit against the current recorded cases, project inventory, engine digest and media checksums. Read the ordered frame map, replay to the selected picture and compare its state. This works even after the temporary PNGs have been discarded. A note or command can refer to an earlier revision. Stop on mismatch. The report is local evidence and has no external signature.

By default return the source picture, state, trace command and takeover boundary. With `--play` and a fresh recording destination, use the normal takeover route at the original resolution. The last picture remains available for inspection. With `--player` a recorded partner continues on the same clock. A later source edit during live playback is outside this check.

## Pin feedback to one reel frame

Provisional. Capture the selected frame when the reviewer starts a note. Keep the anchor fixed while navigating. Keep the text in the page until discarded or closed. A local download carries the reel report digest, engine and project digests, frame, shot, case and source picture. No executable path is taken from the note. The caller supplies the original reel. Verify the note against the same jump check, then return the comment as text. This verifies the referenced gameplay state. It cannot authenticate the writer, the accuracy of their observation or an approval. A modified comment can still reference a valid frame.

For retained exports, offer the exact source PNG by output index when a frame is selected manually. The browser link alone does not check the PNG digest. Recutting retained footage verifies its bytes.

## Find the pictures a participant actually received

Provisional. A continuous playback can give the reviewer information the player never saw. For an imported take containing observations, match the input digest first. Walk the exported frame map in shot order. Locate returned pictures by case and source picture, including repeated cuts. Preserve just the action type, elapsed ticks and whether the PNG bytes match the historic observation. Flag a different engine or different PNG separately. A difference may be as simple as changing the resolution. A player can receive sound between pictures.

Skip the observation controls for ordinary recordings. A selected retained frame displays its lossless PNG without the browser controls covering the bottom of the picture. Resuming returns to the compressed movie and estimated playback position. The local report describes export time. An untrusted HTML page cannot verify its own contents.

## Inspect the decision leading to a frame

Provisional. A verified `jump` or reel note can include a small `--context` reply. Use the same native replay to check the selected state, read the surrounding trace and observe requests. Compare the trace to the hash log. Show the previous input tick, relevant recording lines, raw edges, requests and source definitions separately from the picture’s controls, events and sound onsets. A level exit can replace the display and input history. Keep prior controls on that boundary and leave the applied input unknown. The initial picture has no prior decision. Cap each list at eight items and each string at 128 characters and mark truncated results. Observing a request alone cannot establish cause.

## Inspect a specific command

Provisional, chosen unattended. The fourth lamp exposed a gap in film inspection. At picture 8,625 the HUD still shows the hold and the issuing rule makes 41 requests. Listing only controls and sounds concealed the award. Show requests for changed values by default with `--context`. Read the adjacent trace rows independently and report the requested number as well as both observations. Skip the comparison at a world boundary. A key can have the same name on both sides with different meaning.

For both `jump` and `notes`, offer `--request OP[:TARGET]` to select the first eight matching commands before compacting the reply. Keep the ordinal across all issuers. Share filtering with the broader `requests` query. This needs one native replay per distinct picture per side. The selected frame’s hash and adjacent trace are checked. The standalone `requests` query still checks every hash in the prefix. Do not equate an issued command with a final state or assume a source span identifies a specific call site.

## Follow a value beyond a cut

Provisional, chosen unattended. An editor may omit the shot that explains a reward. Allow `--history NAME` on a jump, a reel comment or a pair of review notes. Replay the selected case through the requested picture once. Retain the latest two layout rows and the latest eight changes or world entrances. Distinguish an absent key from a zero. Reject a key that has never been observed. Include stage restarts even when the value survives unchanged. The history describes observed data. Inspect the issuing rule separately to understand the transition.

Read the film map in presentation order. Check that repeated pictures of the selected recording agree. Compare every mapped state from that recording through the selected source picture with the native replay, including shots placed later in the edit. Check the streamed trace against the hash log. For each retained entry, collect every occurrence in the edit, which can include zero or multiple frames. An omitted shot has no visual evidence in the cut. For a new film of the missing event, use the same verified game or a retained full capture.

## Revisit a reel note after editing

Provisional, chosen unattended. Use `--against` to name the saved version that produced a reel. Check the original note and reel before inspecting the current source. Require an unchanged recording, case, engine and required tool definitions. Replay each side through the source picture. Check the original against every mapped state for the selected case up to that picture. The revised game has no original film to match. Compare its hash log with its own trace and report the first divergence from the original, the number of differing states and the selected picture’s changed fields and values.

Keep the earlier film mapping on the original side only. A matching state and interface can accompany a different texture or sound recording. Return the changed files and mark image and audio checks explicitly. A trace comparison cannot decide how an edit looks or sounds.

## Verify the picture and sound of a pinned moment

Provisional, chosen unattended. A changed material can preserve the entire state sequence, while a changed WAV can preserve the rule requests and displayed image. Add an explicit `--media FOLDER` option for a reel note with a saved original. Leave the default headless. Run the existing comparison renderer over exactly one picture, using the trusted project engine and reel resolution. Require both rendered states to match the headless observations. Check the original PNG digest against the selected row of the verified frame map. Read the corresponding block of 800 stereo samples from the reel’s uncompressed timeline at the **film frame** offset. Compare that to the original game mix at the **source picture**. Require both to match before publishing anything. The source PNGs can be absent.

Keep both new lossless pictures and WAVs, the states, a review record and a page that accepts paired feedback. Skip encoding a movie for a one-picture review. Distinguish rules, pixels and sound in the interface. Use absolute color differences to locate small edits. CSS blending scales with the viewport. The PNG and sample checks run on the original data.

## Attach one note to project MCP

Provisional, chosen unattended. Pass `--note FILE --reel DIR` to project MCP to expose one additional tool, `director_note`. The host may name a saved version with `--against`. Keep the tool out of unbound sessions and the player interface. Read the selected question at launch and check its reel receipt. Each call checks the original film, recording and game again. Clients can ask for text context, a value history or a request filter. They cannot change the path or saved version or launch a renderer through this tool.

On explicit request, return the original retained picture and up to two seconds of original stereo audio, clipped to the selected shot. Verify reel hashes first. Return the selected sample’s offset in the WAV. The PNG limit is 4 MiB. Source media can reach the connected model if requested. A text-only call carries no image or audio blocks. The game itself makes no service calls.

## Name both sides of a comparison

Provisional, chosen unattended. In a blind trial a model reversed the scores despite quoting the correct lines. Label the original film and edited game explicitly, with outcome, changed values and the saved version of the film. Give the first differing source picture and every reel frame containing it. If the editor omitted that picture, show the nearest earlier and later included pictures from the same recording. Their positions in a recut may be reversed. Repeated frames retain all their positions. Never claim that a reel frame exists for an omitted picture.

## Repeat a question in the same MCP session

Provisional, chosen unattended. A model that asks for a value history after reading a note needs the same recording. Keep the two raw observations in memory for that note, one per side, if the trace, state list and log together fit within 32 MiB of input per side. Key them by project digest, engine digest, recording name and source picture. On every call check the reel files and mapped states again, parse the trace and compute the requested answer. Discard both observations if replay verification fails. Closing the server drops the cache.

Include the first differing line from each of up to three shared enabled TypeScript sources. Limit the combined source read to 4 MiB and each excerpt to 240 characters. Label each side and include its own line number. An edit is a lead for the investigation. The replay and command history establish which behavior changed.

## Keep a session reproducible across edits

Provisional, chosen unattended. A level can reference a world under an excluded directory. Its content would change without changing the source digest. Run each cache miss from a private copy of the inventoried source so such references fail before populating the cache. Retain the state list and log as bytes to bound retained payloads. Check the original reel stamps across both replays so that replacing the movie during the edited run invalidates the comparison.

## Distinguish an award from its duration

Provisional, chosen unattended. Show where the selected value occurs in a reel separately from the frames containing the change itself. Intersect the known intervals with each shot of the same recording. Count repeated pictures every time they appear. Keep the last eight ranges in edit order. Mark how much footage precedes the retained history or follows the verified picture. A value in the world may be invisible on screen.

## Cut a reply from retained footage

Provisional, chosen unattended. A fresh agent located a change outside the edit but directed the reviewer to seek to it in that edit. Provide a local command that can make the missing shot available. Require a pinned comment and a retained reel of the same version. Use the existing note replay, select a change from its retained history, and compare every requested state in the master to the replay through the pin. Reuse the reel encoder and all its checks. The original receipt, pin, question, value transition, source picture and position in the reply stay together. The original pin remains unchanged.

Use only frames between the start of the recording and the question. Skip initial observations and unchanged transfers. Default to the latest retained change. A specific picture can be requested for an earlier change. The caller chooses both local paths and the destination. No write operation is exposed by the MCP note tool.

## Locate a moment in the film

Provisional, chosen unattended. Put a short viewing guide directly after the question on a reel note. Show the pin in film time and the associated source picture in recording time. For a history request, label the last observed change. In comparisons, label a first state difference separately if it falls elsewhere. When a moment is missing, name the cut only if both neighbouring pictures actually occur on adjacent frames in that order. Reordered shots can have the same neighbours in source time without such a cut. The frame numbers are authoritative. Times are rounded to the nearest millisecond.

## Find a second recording to challenge a repair

Provisional, chosen unattended. An agent asked to check a clean delivery and a recovery selected only the clean case. Offer up to three related cases on an edited film note. Look for shared required checks in the current project, within the same level or campaign scope. Distinguish sets of checks, expected outcomes and required exit routes. Ignore transition times. Prefer less common shared checks and choose the closest duration for otherwise equivalent requirements.

A suggestion says what the game author required. It provides no evidence that the route lost a lamp or that a proposed repair works. Rehearse the same change on those cases and inspect the value history. Where the cases share no checks, omit the suggestions.

## Wait for the opening controls at a live handoff

Provisional, chosen unattended. A takeover in the middle of a hold can fail before the player reaches the keyboard. Let a player specify a set of live actions to hold together on the first input tick. Keep the opening picture, incoming audio and replay clocks still until the entire set is present. Consume the matching live sample as the first tick and restart the pacing clock there. Record physical input only. Presses made while waiting do not become earlier game actions.

Validate each numbered action against the actual bindings and live seats. Any nonzero value satisfies a requested action. The prompt shows keyboard names where available. Devices bound to the same actions still work. Leave ordinary takeovers unchanged. An unplayed recorded seat cannot satisfy the wait.

## Choose a live player in a reel

Provisional, chosen unattended. Publish controls on request. Only the edit's frame number identifies the displayed shot. At source picture T a takeover begins with input T, whose result first appears in the native trace at T+1. Replaying a new cut with control hints costs one extra headless replay per distinct recording, even when reusing the pictures. Match every depicted hash before publishing a suggestion. The first input after a picture can fall beyond the shot.

Keep a short list of changes in edit order. Include digital bindings that account for the entire set of named actions on one seat. A physical key can trigger two actions and a player can have alternative bindings. Show a possible chord. The original hardware is unknown. Leave out analog magnitudes, unbound actions, pointer position and text events. Keep the final picture unplayable. Limit the list to 2 MiB. Keep the default all-player recording command, with the option to select a seat, wait for the listed actions or save a verified project.

## Show the remaining controls

Provisional, chosen unattended. A physical key pressed while the window gains focus can fail to appear in the sampled input. While waiting, show only the actions still missing. Recompute the prompt from the current sample. A key held earlier and then released does not make the next sample ready. Keep the prompt out of the replay and the saved input.

## Share a picture without sharing a local path

Provisional, chosen unattended. An editor can share a paused selection on a reel with `#frame=76&player=2`. The number is a zero-based position in the edit. The player is optional and must be listed on that reel. A comparison uses `#tick=486` for the absolute simulation picture, even when the displayed movie begins at picture 438. Keep both audio tracks on the clock of the cut.

Only copy the fragment on request. Leave the local path, query, notes, wait and capture settings out. Visiting a valid reel reference clears the two optional settings. Reject invalid selections as a whole. A reference helps another person find a frame in the same file. The report and replay checks still establish which source produced it.

## Return control while the game keeps running

Provisional, chosen unattended. Let a player try a single action or a few seconds of one role. Resume every recorded control at the specified global input tick, even across a level exit. Keep the world reached through the intervention. Do not seek to a saved state or insert a neutral tick. A single render frame can include both kinds of input. Decide on each simulation step. While replaying the suffix ignore physical gameplay input. Keep the window controls for exit and notes.

A wait prompt consumes no ticks. The first accepted sample counts as live. The native engine requires an explicit playback length in this mode because input logs can end in a hold. The project command can derive the limit from the case. Show the option only on control-enabled reels whose pinned engine advertises it. Keep the interval off by default. Share only the paused picture and role.
