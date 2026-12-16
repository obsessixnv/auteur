# 0146 · Replay a motion failure with one static collider disabled

Provisional, chosen unattended.

Breakwater exposed a blind spot in the [motion trace](0143-motion-limits.md). A cable exceeded its limit while the sampled contact list was empty. A contact can affect motion between recorded poses. A nearby object is worth testing even when the end-of-tick contact list omits it.

## What the agent can ask

Run `./auteur collisions PROJECT --case CASE --metric anchor_error --budget 3` or call `collisions` through the project MCP server. The case needs a physics limit. The default metric is the earliest breach, breaking ties by metric name. An empty trial list can mean the limit passed, measurements were missing, or no editable static shapes were available. Check the control report.

The tool copies the source, runs the whole case and verifies the poses from a second spatial replay against the control. It examines the first breach and up to two previous pictures in the same visit. For joint failures it looks at both dynamic endpoints. It ranks static objects by an estimate of separation from the affected body, breaking ties by stable ID. A body's centre and enclosing radius give a lower bound against the other body's oriented primitive. The larger of the two bounds improves the estimate for long shapes. The estimate uses the recorded poses and cannot establish contact or account for motion between samples.

Each trial starts from the same world text and switches one static body's [collision field](0145-scenery-collision.md) off. Disabled and director-fixed colliders are excluded. The default budget allows three trials and the maximum is eight. The source world can serve several levels. The report names those levels because a change applies to every visit, including earlier ones.

Read `first` for the first changed state and `different_states` for how many differed. Compare `at_breach` at the original picture, checking the level, local tick and subject before attributing a difference. A trial can change the route or which joint has the largest error. `restored_check` only covers the selected limit. Inspect the complete `result`, the score and the other cases before proposing any change. Removing a supporting floor might fix a spin check by letting the player fall out of the level. The tool leaves the actual world untouched.

## Geometry budget

The full 3D editor export of Breakwater exceeded the 128 MiB limit. `eng geometry scene.world --out shapes.bin --meshes off` keeps the engine's fitted dimensions, rotations and stable IDs. It writes the 16-byte header and one 84-byte record per body. Mesh references and the mesh count are zero. The engine still loads and validates the source assets. Both the collision trials and the sightline check use this export. The normal editor still needs its full preview. Older engines can fall back to the full export if they reject the new flag.

## Verification

Run `python3 -B -m unittest authoring.test_collisions authoring.test_project.Workflow.test_editor_geometry`. In the small test a box clips a ball at picture three. Disabling that ball removes the spin. A distant control preserves all seven states. The tests also cover the project MCP command, a pinned version, the candidate budget, a disabled shape, a fixed shape and both implied and explicit collision settings.

## Reproduce the crane incident

From the repository root with a release engine and Git history available, generate the old yard in a temporary directory. The old builder uses the current CLI and shared art utilities. The stress command should exit with status 1 and name `rough13`. Keep that failed run as the input to the investigation.

```sh
lab="$(mktemp -d)"
git archive f18fd58 games/breakwater | tar -x -C "$lab"
ln -s "$PWD/auteur" "$PWD/scenes" "$lab/"
ln -s "$PWD/games/rift" "$lab/games/"
python3 -B "$lab/games/breakwater/make.py" "$lab/quay"
python3 -B games/breakwater/stress.py "$lab/quay" --rough 13 --count 1 --out "$lab/incident"
./auteur collisions "$lab/incident" --case rough13 --budget 4
./auteur studio "$lab/incident" "$lab/incident.html" --case rough13 --at 575 --radius 60 --view colliders
```

The compact export measured 9,760 bytes for 116 bodies. The command ranked 54 static objects without a supplied suspect ID. Control joint 53 measured 130.54 mm at tick 575 against a 120 mm limit. The largest number of cleared modules in the control was 10.

| Collider disabled | First changed picture | Peak joint error | Peak cleared modules |
| --- | ---: | ---: | ---: |
| 24 · lamp | 575 | 16.65 mm | 10 |
| 1 · deck | 1 | 7.38 mm | 32 |
| 20 · post | None | 130.54 mm | 10 |
| 33 · edge | None | 130.54 mm | 10 |

The `divergence` field labels the lamp trial `at_breach` and the deck trial `before_breach`. The latter also changes the end state and clearance count in `changed_peaks`. The post and edge trials give `none` across 1,081 pictures. Only the lamp trial both removes the breach and preserves the entire preceding sequence. These conclusions apply to this recording and controller.


The offline 3D replay above covers 121 pictures and occupies about 1.1 MB. The motion badges read the control trace and the spatial replay verifies the matching hashes, levels, local ticks and views. The orange bodies at picture 575 are cable 42 and ball 3. Clicking the joint measurement cycles between them. Stepping back one picture clears the warning. The colliders view hides static bodies with collision disabled. They remain available in the top view and the model view of a full export.
