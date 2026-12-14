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
