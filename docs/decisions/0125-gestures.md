# 0125 · Offline gesture input

Provisional, chosen unattended. Accept time-stamped 2D joint observations from a person or a separate pose estimator. The engine never opens a camera, reads a video or calls a provider in this workflow. Position recognition is optional at authoring time. The recorded digital input remains usable offline with the same keyboard, controller and replay systems.

Use the [pose format and threshold rules](../../authoring/AGENT.md#convert-poses-to-controls) to map 1–16 distinct digital controls declared in play.keys. At 60 Hz a frame becomes visible on the first input tick at or after its timestamp. The latest frame assigned to that tick wins. Do not interpolate from the future. Require at least one reliable observation per mapped control, at least one press overall and all controls released by the final sample. Keep missing, weak and timed-out inputs visible in the exported evidence.

Limit a file to 16 MiB, 72,000 frames and 128 joints per frame. Use a new external directory. The optional inspector plots selected inputs and the verified control states. Keep unselected points and any original footage outside the export. This is a local CLI operation because the user selects an arbitrary input file. No application of the generated take to the original project is implied.

From the repository root with a built engine, use new destination folders.

```sh
python3 -B games/moonwell/make.py projects/motion-garden
./auteur gestures projects/motion-garden authoring/gestures/moonwell.json --case orchid --out projects/inspection
python3 -B -m unittest -v authoring.test_gestures
```

The [fixture](../../authoring/gestures/moonwell.json) is synthetic. Timing and recognition quality on footage of people, gesture ergonomics, live latency, motion retargeting and animation quality require separate evidence.

## Local video annotation

Provisional, chosen unattended. A separate browser page can read a developer-selected video. The project launcher includes only the gesture mappings, case name, title and tick budget. It ignores any existing frames in the supplied mapping file. The video is never copied into the game or sent to the CLI. Select a paused instant in milliseconds and mark visible joints in image coordinates. Manual points receive confidence 1. An omitted joint stays missing. The checker remains responsible for thresholds, timing, valid controls, replay and the result.

The browser needs a supported video with a known duration. Requested times can select the same decoded picture. A manual timestamp describes the playhead, with no claim about exposure time or camera synchronization. The page has no pose inference or skeleton fitting.

```sh
./auteur annotate projects/motion-garden authoring/gestures/moonwell.json --case orchid --out projects/mark
# Open projects/mark/index.html, choose a local video, mark poses and export poses.json.
./auteur gestures projects/motion-garden ~/Downloads/poses.json --case orchid --out projects/from-video
```

## Optional color markers

Provisional, chosen unattended. Use local browser decoding to find up to eight bright, distinct marker colors on one person or prop. The page seeks at 30 samples per second for up to 15 seconds, bounded by the recording length. It samples a canvas at most 384 pixels on its longest side. It accepts a single compact interior region near the chosen RGB color and rejects competing patches, very small or large regions and cropped edges. Missing and ambiguous markers stay absent. Scan time is independent of play speed. Add samples explicitly. Skip all previously annotated input ticks and undo a scan as a batch.

A matching region receives confidence 1, the same as a manual click. This is a threshold decision. It does not estimate the probability that the marker belongs to a joint. A similar color elsewhere in the scene can produce a false match if the original disappears. Review the coordinates and use the gesture inspector to check timing. Browser seeks are approximate and the detector has no temporal identity, depth or body model.

[Calibration exercise](../../fixtures/moonwell/README.md#drive-the-cards-from-a-video).

Use the optional [browser test](../../fixtures/moonwell/README.md#test-the-browser-workflow) to exercise actual selections, clicks, downloads and replay. Use a private browser pipe and temporary profile. Assert omitted ambiguous and missing joints, the full clean recording and the result. Report total sample count separately because repeated neutral images can add redundant samples without changing inputs.

## Checking a scan

Provisional, chosen unattended. A color can belong to a second object. After adding a scan, show unresolved ambiguous samples for all joints and any accepted point immediately following ambiguity for that joint. Selecting a flag seeks to the sample, selects the joint and leaves the exported data unchanged. A manual correction removes the flag and undo restores it. A false match with no preceding ambiguity can still go unflagged.

Allow a browser rendering opportunity between the seeked event and canvas readback. The paused decoder can expose the previous frame at the event itself. This reduces stale reads in Chromium. It does not provide exact timestamps for every decoder or rate.

## A recorded partner and horizontal movement

Provisional, chosen unattended. A passenger may lean while the other player drives. Permit a pose file to replace one seat using `--player`. Preserve the other players' raw controls at every input tick of the recorded case. The selected seat starts neutral and receives only mapped controls. Reject mixed seat mappings. Keep the existing whole-input replacement when the switch is absent. Report the original input digest, outcome, number of changed input ticks and first changed picture. Verify the complete proposed stream and still run the case's own requirements.

Allow a point to move above, below, left or right of a second joint, using the existing thresholds along the selected normalized image axis. Left and right refer to the displayed image. This is a relative pose test. It does not identify a person, infer mirrored anatomy, or retarget animation. Keep the annotation and inspection pages on the same mapping contract.

## Rehearse mapped controls

Provisional, chosen unattended. Use a separate local `calibrate` command to check camera framing and joint visibility before a full performance. This is a rehearsal of the mappings. It does not estimate camera parameters, adjust thresholds or infer the user's intended actions. The operator demonstrates each mapping at least once and releases every press explicitly. Normal `gestures` imports can intentionally leave a binding unused or allow a timeout.

Share timestamp selection, confidence, direction, hysteresis and timeout decisions with the importer. Keep malformed input errors distinct from a well-formed rehearsal that misses a press, times out or ends with a held control. Return the pose digest, counts, thresholds, strongest reliable separation and first timeout per control when available. Bound the list of weak or incomplete pairs to eight examples per control. Leave coordinates out of the report. No native engine or video decoder is required for this step.

From the repository root, choose a fresh project directory. The [written joint example](../../authoring/gestures/moonwell.json) should produce five, two and six presses in slots zero through two, with no timeouts.

```sh
python3 -B games/moonwell/make.py projects/calibration-garden
./auteur calibrate projects/calibration-garden authoring/gestures/moonwell.json --case orchid
python3 -B -m unittest -v authoring.test_calibration
```

See the [two-frame example and report fields](../../authoring/AGENT.md#rehearse-the-camera-setup). A fully unobserved pair has no measured distance. Only reliable observations surviving input tick selection can set a peak. Keep the case duration visible because a last press may still be held at the boundary, or time out after the final observation.

## Rehearse a bounded handoff

Provisional. A gesture segment can end while the next recorded sample keeps a button down. Limit calibration to the replacement interval with `--at` and `--for`. Timestamps remain relative to the beginning of the segment. Report held actions and whether recorded inputs resume. Keep a hold at the end of the entire case as an error. Distinguish a missing sample inside the clip from a timeout beyond the handoff. Calibration works without native playback and cannot certify the continuation in the game. Replay the combined input to check that.

## Use sound peaks as digital input

Provisional, chosen unattended. A short mono or stereo PCM track can trigger one button per channel. Preview the threshold crossings without starting a game. Map sample indices to the 60 Hz simulation using integer arithmetic, even at fractional samples per tick. Trigger on the first above-threshold sample in a block. Require a quiet interval to separate peaks on that channel. A sustained loud note should produce a single press. Stereo can express a chord.

Keep the clip short, offline and optional. Reuse the [one-choice comparison](0118-trials.md#test-a-different-choice-on-one-revision) for every verified take. Substitute only named digital controls inside the clip. Preserve the recorded keyboard or controller input elsewhere. Save the input digest, exact detection parameters, source sample positions and applied press times. Exclude the external audio file from the generated game. No live microphone input or speech recognition is involved.
