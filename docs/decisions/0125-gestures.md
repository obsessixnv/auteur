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
