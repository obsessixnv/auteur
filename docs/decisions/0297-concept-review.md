# 0297 · Review a concept alongside a journey

20 December 2026. Extends the offline [picture viewer](0245-matched-pictures.md).

Use a concept to judge composition, light and silhouette. A painting has no player state, tick, measured camera or native survey cells. The observer chooses a frame, then drags the divider or switches between the originals. The concept keeps its aspect ratio. Open either PNG link for the complete original. Use the existing paired surveys to measure changes at identical cameras.

```sh
python3 -B -m authoring.art_direction.reference concept.png gate-stills study \
  --title "The Graft Stair" --pictures 0,32,89,174
```

Generate `gate-stills` with `./game journey-stills` in the project. Omit the selection to show all exported frames in order, up to 64. Use `--hashes` when capturing to compare every simulated state with a prior run. The viewer reads existing evidence and does no simulation.

The concept must be a noninterlaced RGB8 or RGBA8 PNG. Validate dimensions, chunk checksums and bounded inflation. For each selected native still also validate its canonical tick filename, camera and level timing, the PNG digest and every decoded RGBA byte against its recorded digest. Copy the original files unchanged. Keep the artwork digest separate from game provenance in `pairs.json`. The report records fingerprints of the game sources, engine, recording, controls, events, states and original report. These checks detect inconsistent files. They cannot establish who recorded the session.

```sh
python3 -B -m unittest authoring.art_direction.test_pairs authoring.art_direction.test_reference \
  authoring.test_margins authoring.test_journey_stills
```

The tests cover mismatched aspect ratios, original bytes, damaged art, changing camera data, invalid selections, filename traversal, altered frame digests and the unchanged matched-survey checks. The local study used twelve 1920 × 1080 frames. Chromium exercised switching sources, dragging by keyboard, selecting thumbnails and wrapping around the sequence at 1440 × 900 and 390 × 810. Remove the export directory to discard it.
