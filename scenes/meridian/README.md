# Meridian Hall

Three fluted columns share a mesh and bronze finish. The central column stands between the lens and a blue armillary sphere. A single TypeScript rule varies its camera coverage. No camera, prop or lamp moves. The two outer columns are controls.

From this directory, supply an absolute path to the release engine and a fresh output directory. The generator needs only Python 3.9 or newer. The check uses the engine's usual TypeScript setup, FFmpeg and a graphics adapter on a native build host.

```sh
python3 -B check.py /path/to/eng /tmp/meridian
```

Append `--rays` on an adapter with ray queries. To make only the editable world, rule, meshes and recipes, use `python3 -B make.py /tmp/meridian-source`.

## What to inspect

Open the PBR PNGs in the output folder. Tick 0 shows the original pillar. Tick 14 opens half the samples. Tick 30 reveals the sphere. Ticks 46 and 60 restore the matching partial and full pictures. Film includes both endpoints and runs for 61 pictures at 960×540.

* Each of the 17 steps must reveal more blue pixels than the preceding step. The check counts pixels whose blue exceeds red by over 30 in a 32×32 patch centred on the sphere. It requires zero at full coverage, 381–679 at half and at least 1,000 in the clear. Antialiasing and bloom influence this colour count. The renderer test separately counts exact coverage with flat colours.
* At every distinct step both 64×224 side patches must keep their original bytes. Every returning PNG must match its outward partner. The holds must stay still.
* The centre framing ray must meet column 20 on 44 pictures and reach the sphere on the 17 fully clear pictures, ticks 22–38 inclusive. Framing uses the conservative mesh test at every partial step.
* All 61 state hashes must match the unbound control, every film and an independent verification by the relocated native build with an empty executable search path. All native film PNGs must also match the source PBR PNGs on this device.
* The PBR profile measures 240 simulation ticks and 60 warm draws. The minimum median simulation rate is 60 ticks per second. The 95th percentile of warm draws must be at most 40 ms. The film log separately reports the cost including warmup, settling and PNG output.

The output includes per-command logs, the source project, `framing.tsv`, renderer folders, `*.hashes`, the relocated game and the native film in `shipped`.
