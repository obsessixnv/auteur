# 0127 · A participant sees the screen

Provisional, chosen unattended. A fresh playthrough and a replay have different questions to answer. Replaying a recording measures what a change did on one fixed input. A playtest asks whether a person or agent with an objective can find a route. A win does not prove that the instructions, pacing or design work for other players.

## Two audiences

Run a separate [participant server](../../authoring/AGENT.md#watch-a-fresh-player). The participant gets a native 960×540 picture after each command, the clock and remaining budget. The project tools, source, recordings, keyboard map, status and state values stay off this server. Use a fresh client with no other project or shell access. This boundary governs the tools a client receives. It cannot remove knowledge already in that client. Images go to the connected client. Check its provider settings before exposing game content.

A persistent native process holds one ordinary campaign, one input stream and one renderer. Start at zero, ignore saves and pause between commands. Advance 1–600 ticks per wait. A click lasts at least three ticks, including pointer arrival, a one-tick press and release. Keep the pointer at that location. Map requested picture pixels to the game's 640×360 logical screen with integer division. Each draw uses the camera, local animation time, dialogue and interface after those ticks. Suppress campaign transition messages. Audio and events between observations are unavailable to this player. The first version serves turn-based pointer games.

The launcher sets a ceiling of 1–36,000 ticks. Allow 120 steps by default, two minutes of wall time for a native response and five minutes for an independent replay. Invalid MCP requests consume no ticks. End a failed native session and discard partial output. A closed or abandoned session without `finish` publishes nothing. On finish require a second, fresh native process to reproduce every state hash, including tick zero. Check the original source, copy and engine digest. Publish PNGs, raw inputs, hashes and a report together in a new local directory. Only the local launcher selects that directory.

## Turn the discovery into a case

The developer can explicitly import a playtest into another copy with a named expectation. Never replace a case, change a recording in place or infer approval. Check source, executable, recording digests and every previously measured state on another replay. Allow up to 600 additional ticks holding the last pointer position to see whether a displayed outcome settles. Report those separately from observed play. The export can retain a failed expectation. A provenance or replay failure prevents export. The checks detect inconsistency, not the identity of the participant or the authenticity of untrusted images.

Run `python3 -B -m unittest -v authoring.test_player` with a graphics adapter and the matching release build, plus the native CLI player tests.

## Optional shared keyboard

Provisional, chosen unattended. Pass `--keyboard` to the participant launcher to expose ordinary physical key names. Bind them with play.keys from the frozen project using the window's own parser and conflict order. This can operate multiple seats on the same keyboard. Keep the table, action names and whether an individual key is bound private. The original pointer mode remains available on its own.

A hold provides all keys for its duration. Consecutive holds of a key form one press. A tap starts with a release, presses for one tick, then releases for the rest of the move. This makes a second choice on the same button possible even after a hold. A click or wait clears held keys. Remember mouse position through keyboard actions. Each command returns one picture. Use a recorder or finer observation cadence when intermediate motion matters. The player cannot listen or operate analog sticks.

## Continuation starts at the last observed controls

An import can add a case to a project that stores its other recordings outside takes/. Create that directory only on the exported copy. Reject any input row at or after the observed tick count. A matching prefix cannot verify future changes, even when the input file checksum in the report has been updated. A continuation uses the final held keys and pointer position. Use a final one-tick wait to release keyboard keys before ending a trial.

## Take control at a recorded picture

Provisional, chosen unattended. A participant can now try a particular decision in a campaign without repeating the approach. The launcher picks a recording and picture N. Replay input ticks zero through N−1 in a fresh campaign. Preserve the active pointer and keys, including held inputs for other seats. Render just picture N, then pause. An initial `observe` consumes one observation and zero simulated ticks. Require a move before finishing. A keyboard hold can continue a press exactly. A wait releases held keys. Subsequent original inputs have no effect.

The end tick is measured from the opening. A recording starts at zero and includes every input and state from the approach. Keep the parent case name and input digest in the local report. On import verify the parent prefix again and retain its named result flags. Leave the old expectation, mandatory events and score behind. The participant receives no access to the recording or review page. A late start runs the complete prefix before returning the first picture. Give it the five-minute replay budget. The two-minute budget still applies to every move and to launches at zero. One 2,490-tick approach exhausted two minutes under heavy CPU contention. This mode transfers all seats together. It cannot measure whether a player learned the controls during the opening.

## Replay one partner

Provisional, chosen unattended. A launcher may select one bound keyboard seat from 1 through 4 at the handoff. Reuse the window's input merge. Each live command replaces just that seat's actions. Keep the others on the recording, including the first player's pointer when someone else takes over. The participant sees the number of the controlled seat. Only seat one gets a click tool. Exclude moves beyond the recorded partner's duration to avoid guessing how a partner would continue.

Import verifies all raw partner inputs from tick zero through the participant's finish in addition to the prefix and new state hashes. The extra ticks requested by an importer hold the final controls as usual. A partner repeats actions on the same global clock even if the participant has changed the situation or the stage. Use both seats for an adaptive partner.

## Keep observation times with the playtest

Provisional, chosen unattended. Native replays can explain a lost point even when the participant never saw the judgment picture. Import the original request types, durations, picture numbers and image hashes as case data. Verify the observation order, interval boundaries and image files at import. Pin the resulting file to its case. Do not copy the screenshot collection into each project revision. A modified input log breaks the historical alignment. An edited game may still be replayed against the original timing. Compare simulation hashes only through the observed interval, including the approach and excluding additional settling ticks. A fresh rendering can check the exact PNG on a shown picture. These checks do not prove that a person noticed a prompt or authenticate the original recording.

## Score feedback in Clocktower

Provisional, chosen unattended. The participant who took over at the dock could recall one early strike and could not explain two missing points. A separate missed call occurred entirely between observations. Persist the number of misses and their point cost through the next prompts. Distinguish silence from an early press. At the ending display the score actually awarded and the missed points. Keep the existing judgment times and scoring rule. The game has its own prompts and score. Only the observation timings and case requirements are reusable engine features.

## Bound a local window check

Provisional, chosen unattended. Expose the native window's existing audio switch in project play and demo. Let an author close a live game after a positive number of ticks for an unattended launch test. The demo keeps the duration of its case. Launching with no options still uses the local save and normal sound. A bounded play session can write progress. Use `--fresh` when testing a distribution.

A follow-up participant could explain the three deductions but did not know the source of the 160 points. Have the hints variant compute the gross award and the caption together from delivered items and completed calls. Keep the final score on its own row. Require the breakdown on the handover case, in addition to the miss and width checks.

## Inspect a picture's side margins

Provisional, chosen unattended. An apparent sliver of empty space appeared only during a camera pan. Add an optional measurement to sparse pictures. Count rows in which a short strip at the edge ends abruptly, and group similar widths. This reuses the native PNG, so both a client and a reviewer can check the same pixels. Leave it off by default. Decoding the right edge requires reconstructing all preceding pixels on each filtered row. The count is a reason to look at the frame. An intentional sidebar can produce exactly this result. A gradual transition or a very small gap can escape it. A general image classifier would cost more and still need examples of intentional art direction.

## Count the chances a participant had to see a cue

Provisional, chosen unattended. An agent may sample a running sequence too sparsely to receive an entire warning. Intersect consecutive matching pictures with the requested picture numbers in the original playtest. Compute totals before truncating the detailed match list. Count groups outside the participant's time separately. Refuse to align after an input change.

This measures timing. A match for a named control establishes that the control was present on that replay. Changes in its wording do not split the group. A revised game can put a different control at the original observation times. Even a matching PNG does not prove that the player noticed it.

## Choose a lighter window

Provisional, chosen unattended. Expose the native judge view through project play and demo for inspecting a simulation on a busy machine. PBR remains the default. Keep the renderer for packaged games and films unchanged. A change of viewing mode must preserve the state trace. Do not infer frame timing from simulation speed.

## Send continuous audio with sampled pictures

Provisional, chosen unattended. A buoy may ring and fade before the participant asks for the next picture. With explicit `player-mcp --audio`, include a stereo WAV with each move. Keep the default silent. A camera sample, a continuous soundtrack and the list of internal cue names provide different information. Only the first two belong on the participant server.

Use the native mixer at 48 kHz, with 800 stereo frames per simulation picture. Start at picture zero or the handoff picture, including tails from earlier cues. The first movement includes that starting block. Each later movement begins after the previous picture. Neither `observe` nor `finish` consumes or repeats sound. Bound the soundtrack to 36,000 pictures, including the approach and any extra ticks requested at import. At most 601 blocks fit in a single reply, before base64 encoding.

On finish and import, compare every WAV digest, format, length and sample to an independent replay. Publish only verified recordings. Keep the audio alongside the pictures and a digest per move in the imported observation file. Match a fresh soundcheck to an exact historical clip only when the input digest agrees. The report can establish which audio the server sent and whether it changed. Playback, comprehension and hardware settings remain unknown.

## Pause a participant at a room change

Provisional, chosen unattended. A fresh player kept a key held as instructed. A room change and two missed calls occurred before the next observation. Offer `--pause-at-exit` when coaching a player through a campaign. Without this option, keep the original sampling behavior. Record the choice because a participant can now infer when a level boundary occurs.

An exit resets local time, including a retry of the current level. A checkpoint leaves the clock running. Advance only through the first exit in a move, with a minimum of three ticks for a tap or click to complete the release. Preserve the requested length on shortened moves. Count the ticks actually played against the session budget, audio and input log. Verify the stopping point against independent campaign events at finish and on import. Do not send level names or internal controls to the player. A first picture of a new level may precede the first authored prompt.

## Take every local seat

Provisional, chosen unattended. A pair of players may want to rehearse the same room from a recorded start. With `takeover --player all`, run the recorded approach up to the handoff picture and use live controls for every seat from there. A numbered takeover still keeps the other seats recorded. An ordinary demo continues to use its original recording. Share the existing recording path and leave regular progress alone.

## Keep a keyboard visit as a regression case

Provisional, chosen unattended. A player can send a native recording after closing the game. Use its recorded duration even if the player stopped pressing keys long before the final score. A resumed window or a takeover supplies an absolute input history from zero. Do not splice a second prefix onto that history. A level-only take needs an explicit stage.

Add the take to an independent project with a new case and a saved baseline. Leave the original project and progress alone. Strip path-bearing comments from the new case. Reject commands after the recorded interval, duplicate headers, unbounded durations and malformed native controls. Repeat the simulation with the final case definition and require identical ordered state hashes, outcome and score. Record how many states were checked against supplied evidence. A plain log supplies none. A final hash checks one. A complete list checks every state starting at zero. Neither proves authorship. An explicit gameplay expectation can fail while the recording still reproduces correctly. Keep that failure editable.

## Compare the played states to replay

Provisional, chosen unattended. A window can simulate several ticks between drawings. Capture the state at zero, at each step of a reconstructed checkpoint or seek, and after every new input tick. Check that the last state is the one the game prints. Write the ordered history in the same format as a headless run. Require a matching input log and distinct new files, including any optional trace. A trace can cover just the live portion. Progress may point to a prior save.

Keep capture opt-in for project and packaged windows. Use the existing campaign hashes. In a single world, avoid the extra hash calculation when the option is absent. A match says which states the game reached. It cannot verify missed physical key taps, displayed pixels, audible samples or the identity of the participant.

## Capture a visit in one command

Provisional, chosen unattended. A player should be able to give an agent the attempt they just played without editing a manifest. Let a fresh or resumed window, a takeover and a playable reel jump share the same capture option. Require a new folder outside the game. Reserve a fresh case name even if an unreferenced log already occupies the preferred path. Preserve the two raw files when verification fails. Check the source inventory and engine digest around play and replay. Publish the editable project with its baseline only after every recorded state agrees.

For direct captures, the running game already gives us one observation of every state and an independent final status. Read that status from this child process. Replay once from a clean start and compare every hash, tick count, result and score. This removes one full simulation after closing the window. Keep two independent replays for logs imported from disk, even when the owner supplied hashes. A file alone cannot replace the original window process.

Show the latest native import's case name in the project brief even when its recording lies beyond the current page. Require a matching manifest entry and input digest. Keep the default case unchanged. Treat the local receipt solely as a navigation hint. A source change can still change gameplay. Release an empty capture folder after a failed launch when the original reservation is still in place. Preserve partial recording files.

## Reopen a captured project

Provisional, chosen unattended. A capture from `projects/NAME` can put the editable copy at `projects/VISIT/project`, one directory deeper than the original. The generated launcher honors an explicit `AUTEUR` first. Keep the existing two-level checkout lookup for direct projects. Try one extra level only for `projects/NAME/project` and `projects/NAME/game`. Use the physical project directory and stop at those locations.

A copied launcher previously ran an unrelated executable named `auteur` two directories above the copy. For automatic lookup require a regular executable without a symlink plus `authoring/cli.py` and `authoring/game` in the same checkout. These markers identify the expected layout. They cannot establish trust. Keep the existing PATH fallback. Older launchers, other layouts and explicit tool links can use an absolute `AUTEUR`.

## Start a visit at a specific stage

Provisional, chosen unattended. Use `./game play --stage NAME` to open a project's NAME.levels at tick zero with the ordinary play keys. It has its own initial values and can include later stages. Omit the campaign save entirely. Do not silently fall back to the full campaign if the named level list is missing. A capture from this start must retain its stage on the new case. Use takeover instead when the exact journey into that stage matters, including earlier choices or a partner's recorded inputs.

Show the available stage names and entry files in `stage_starts` on every page of the brief. Discovery must work before the engine is installed. Ignore optional level lists over 1 MiB, linked assets, missing files, bad record shapes and lists that start with a different world. This is a list of candidate starts. Loading a stage still checks the graph, world data and rules. A stage may have a different local label in its own list.

## Choose how often a visual player can look

Provisional, chosen unattended. A six-minute campaign played one second at a time can exhaust 120 observations before the halfway mark. Only the launcher can opt into a different picture budget with `player-mcp --moves N`. Allow 1–600 replies, including an initial handoff picture when present. A handoff needs at least two replies so that the participant can move before finishing. Keep the tick ceiling, per-command durations, audio bounds and independent replay checks. Instrumented sessions keep their own per-tick allowance.

Keep a nondefault `move_limit` in the verified report, imported observation file and import receipt. Check it when reading the observations. An absent field retains the original ceiling of 120. A larger allowance can produce hundreds of PNG files, each up to 4 MiB. The participant sees the remaining budget and cannot increase it.
