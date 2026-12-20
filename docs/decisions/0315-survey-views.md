# 0315 · Measure several cameras from one replay

20 December 2026. A castle lighting change exposed a problem with
inspection cost. An agent has to look from the street, across the
court and back at the tree from the garden. Running the same
[survey](0240-camera-survey.md) once per angle prepared the world and
its textures six times. Moving a camera between ticks would introduce
changes in the subjects and the weather.

## Decision

```sh
eng survey scene.world --pictures 0,48 --views 3,8,4 --size 1280x720 \
  --step 9 --render pbr --out eyes
```

Record one `eyes/states.log`. At each requested tick keep the same
body poses and resolve the selected views from the current scene,
in caller order. Each camera gets a folder such as `eyes/view_8`
containing the usual `.survey` and optional `.png` files. The existing
single-view command keeps its original output layout.

The product of ticks and cameras must fit the existing six-picture
limit. Refuse missing, duplicate and malformed IDs before opening the
output. `--view`, `--views` and `--levels` are mutually exclusive.
A campaign determines its current lens and can replace all its camera
IDs on the next tick.

The architecture authoring library groups still views in sixes.
Check that all groups recorded the same state and publish the named
folders with their individual state logs. An older executable can
reject `--views` before creating output. Only that specific rejection
switches to single-view calls. Keep native errors and incomplete
results visible. The drawing comparison continues to check camera
headers, model ownership, assembly coverage and brightness deltas.

## Checks

Run `cargo test --release --locked -p cli --test framing` and
`python3 -B -m unittest authoring.architecture.test_views`. The
moving-camera test compares every geometry file and state against
individual surveys at three ticks. Try a missing camera, a repeated
ID with leading zeros, excess pictures and an existing destination.
Run `python3 -B -m unittest authoring.architecture.picture_tests`
on a machine with a graphics adapter.

An RTX 3060 rendered six Castle Ilex lenses at 1280 × 720, stride
nine. Each image carried 11,440 samples and a table of 3,206 surfaces.
The batch took 41.654 seconds. The six separate commands totalled
130.233 seconds on the same machine. These are elapsed times on a
shared development PC, excluding waits for other render jobs. All
six PNGs, survey files and state logs matched byte for byte. The
architecture picture test also passed with the previous executable.
