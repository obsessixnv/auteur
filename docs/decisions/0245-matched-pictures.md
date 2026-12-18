# 0245 · Inspect two native passes at the same camera

Provisional, chosen unattended on 18 December 2026.

Use two directories from [eng survey](0240-camera-survey.md) or the paired directories from an [architecture comparison](0237-architecture.md). Keep the original PNGs. Open the resulting `index.html` on the local machine. The divider, arrow keys and frame strip work offline. Select a PNG link to inspect the full resolution.

```sh
python3 -B -m authoring.art_direction.pairs pictures \
  --title "Two structures" --labels Blockout Detailed \
  --pair "The gate" first/blockout first/finished \
  --pair "The observatory" second/blockout second/finished
```

Nested surveys must have the same relative names, camera identifiers, exact eye and target, lens, resolution, sample spacing and global and local picture numbers. A new stage name or rendering profile may be intentional. The report retains both. A different set of parts can change the state hash in a blockout comparison. For a lighting change or new surface on the same poses, require identical states with `--same-state`. This checks the recorded states at the selected pictures. Compare the complete `states.log` files separately.

Validate the native PNG structure, chunk checksums and the RGBA bytes at **every** recorded sample before writing the page. Hash each PNG and binary survey with SHA-256. No resampling, grading or cropping is applied to the exported originals. Count sample positions where encoded luma changed by eight or more byte values. This fraction measures how much changed. It cannot say which picture is better. A change between sample positions can escape the comparison. A damaged PNG or a survey without colour cannot qualify. Keep up to 64 pairs and 16 named groups per export.

```sh
python3 -B -m unittest authoring.art_direction.test_pairs authoring.test_margins
```

Tested two different hash policies, a changed lens, missing pictures, an exchanged PNG, a non-divisible sample grid and an unsafe title. On the first two drawings 18 original 1920 × 1080 frames passed. In a separate light study all six pairs shared their state hashes. Chromium loaded all the images with no network requests and moved between frames at 1440 × 960 and 375 × 760. Remove the export directory to discard the review. The engine and the source scenes are unchanged.
