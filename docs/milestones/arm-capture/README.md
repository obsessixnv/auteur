# Beacon · A synthetic arm capture

Open [index.html](index.html) locally with [draw.js](draw.js) beside it. In Chromium with VP9 WebCodecs support, press **Save arm.webm**. The browser draws two waves and saves a 720 × 960 video with 162 pictures at 60 Hz. No camera, model, server or download of dependencies is involved. To try the replay without encoding, use [tracked.json](tracked.json).

## Prepare the tracker

From the checkout root, use a fresh folder and the normal Auteur toolchain. The empty project below supplies two digital controls and the 162-tick duration.

```sh
demo=docs/milestones/arm-capture
work=$(mktemp -d)
./auteur new "$work/game" --template empty
python3 - "$work/game" <<'PY'
from pathlib import Path
import json, sys
root = Path(sys.argv[1])
(root / "play.keys").write_text("w wave\nd reach\n")
path = root / "auteur.json"
data = json.loads(path.read_text())
data["cases"]["smoke"]["ticks"] = 162
path.write_text(json.dumps(data, indent=2) + "\n")
PY
./auteur annotate "$work/game" "$demo/mapping.json" --case smoke --out "$work/page"
```

Open the printed page locally and select the video. At 0 ms, expand **Track colored markers** and enable **Pick colors**. Select each joint before clicking its marker. Use cyan for the shoulder, pink for the elbow and green for the wrist. Choose **Scan**, review the detections, then **Add samples** and **Export poses.json**.

## Check the recording

Replace the first line with the path to your export to test a new scan.

```sh
poses="$demo/tracked.json"
./auteur calibrate "$work/game" "$poses" --case smoke
./auteur gestures "$work/game" "$poses" --case smoke --out "$work/review"
cat "$work/review/take.log"
```

The example has 81 timestamped samples and 243 accepted points. Reach starts on tick 18 and ends before 150. The two waves cover ticks 32–70 and 95–133. The empty game has no goal and finishes with the expected result `unfinished`. Open the review’s index.html to scrub through the digital controls.

The raw example is an unedited browser export from the same geometry encoded with FFmpeg VP9. The browser encoder reproduced all six control changes in the local test. Compression and browser seek timing can change individual coordinates. Confidence 1 indicates an accepted patch of color.

For the planar angles, scale normalized x by 720 and y by 960. With x increasing rightward and y downward, use atan2(dx, dy) on each link. Subtract the shoulder direction from the forearm direction and wrap to ±180° for relative elbow flexion. The links measure 190 and 170 pixels.

## Use the same clip to act out a wave

The two digital controls above are optional. To drive the physical shoulder and elbow in the opening of Two Bells Home, use the [retargeting and measurement commands](measurements.md#reproduce). The clip is authoring input. A game built from the rehearsal needs only the new TypeScript rule and angle table. The film and original joint coordinates can stay with the artist.
