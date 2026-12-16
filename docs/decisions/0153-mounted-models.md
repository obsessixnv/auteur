# 0153 · Place a visual part in the current physical frame

Provisional, chosen unattended.

At 14.37 m/s, a wheel placed by a rule from the start-of-tick chassis position would trail a truck by about 24 cm in the next picture. Extrapolation can still be wrong after a collision. A visual part needs the actual result of the physics step. The parent might also be an elevator, a door or a robot carrying tools.

## Contract

The [world file](../game-author.md#moving-parts-on-a-physical-body) declares the physical parent, rigid glTF model and optional named controls. The parent must exist in the file. A mount cannot parent another mount. It occupies an authored ID and adds no kernel body. Its motion controls are ordinary world values, subject to the same hashing, recording and save rules as other values. Adding just a mount to a scene with existing controls leaves the kernel scene unchanged.

For each visible part, the renderer adds linear travel to its local origin in parent space. It then composes the parent orientation with the ordered local rotations. The resulting world position and XYZW rotation are computed afresh on every view, including backward seeks. A missing parent, missing control or a zero visibility switch hides the part. The renderer keeps mesh handles across visibility changes. Lighting and material maps follow the normal rigid model rules. Pin the model and motion bindings in the director file as needed. Pin their initial values separately.

## What an agent sees

`./game dependencies mount:coast:10` traces the level, parent body, model and motion inputs. `./game assets --query wheel.gltf` lists the mounts using the model. `./game moment --case rescue --at 510 --query 10` reports its projected centre and pose from the native renderer's placement calculation. The native `--details mounted` trace adds visible part poses to the spatial observations. No parts are added to contact or ray queries.

The 3D editor reads the initial local transforms and moves them with the parent. Playback takes the native world transforms for every picture from the checked trace. The compact geometry exchange uses version 2 when parts are present. Collider-only exports and scenes without parts retain version 1. The viewport approximates material lighting. Use a rendered frame to judge paint, shadows and reflections.

## Evidence

Run `cargo test --locked --release -p store --test textures`, `cargo test --locked --release -p render --test mount -- --nocapture` and `python3 -B -m unittest authoring.test_project.Workflow.test_mounted_preview_and_replay`. Require no missing GPU adapter. Translation and orientation components must match the independent rigid-transform example within 0.00001. Moving or hiding the part must change over 1,000 pixels at 320 × 180. Removing the parent must restore the empty view exactly. Reinstating the original scene must restore every pixel.

One 1,935-tick rescue drive with eight wheels completed with the same input log and score of 6,270 as the unadorned drive. The extra world values change state hashes across those two projects. A second execution of the mounted drive reproduced every hash. At picture 510, the truck had no tyre contact. The front left hub was at (6.2044, 5.8614, −88.5716) metres. A browser check moved forward and back over the jump, compared all eight poses exactly and switched between models and colliders. Moving the truck two metres in the editor moved its wheel two metres with error under 0.00001 m.
