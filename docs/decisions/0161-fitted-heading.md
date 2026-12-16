# 0161. Turn a fitted figure at spawn

Provisional, chosen unattended.

A character coming out of the station should face down the pier on the first frame. Reusing the same fitted actor for a person coming back should require only a change of position and heading.

Give the pelvis of a file-bound figure a unit yaw quaternion. For a character whose pelvis is 12, `12.rotation 0 1 0 0` turns the entire rig through half a turn around its own centre. The loader rotates all thirteen body centres about the pelvis and applies the same orientation to every collider. The joint anchors, bind centres, clothing and rigid equipment keep their local coordinates. Existing figures without a heading follow the original fitting path.

A heading works with a measured pelvis height or a separately placed pelvis. Saving retains the root transform. Generated rotations stay visible to physical diffs and locks. Conflicting limb headings and tilted rest poses fail during loading. This is a spawn setting. Motor goals and the camera remain the responsibility of the character controller.

## Checks

Run `cargo test --locked --release -p store --test porter`. Four resized skeletons with different headings check all bodies, the unchanged local joint data, the saved representation and 30 simulated steps after reload. The tests cover unit length, upright placement, duplicate control of a limb and the identity rotations used by older files.
