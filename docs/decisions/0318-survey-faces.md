# 0318 · Find a drawing feature from a picture

20 December 2026. A dark patch on a vault could have been a lighting
defect, a missing stone or roof geometry entering the room. One model
can hold hundreds of pieces of stone. The owner ID alone left the agent
to guess which piece it was looking at.

## Decision

Ask [the survey](0240-camera-survey.md) for `--faces on` to record the
zero-based triangle in the nearest opaque owner's index list. The
rasterizer carries that index through near clipping. Only the depth
winner changes the index. Projected subjects, opacity, UV derivatives,
colour and the lower-ID rule at equal depth still use the same test.
A separate ray from a guessed lens can disagree at silhouettes, through
dithered surfaces or during movement.

The default and `--faces off` preserve AUTVIS01. AUTVIS02 changes the
magic and appends one little-endian u32 per sample in row-major order.
This costs at most 2 MiB per picture within the existing sample limit.
A background sample has slot and index zero. A visible triangle zero
has a nonzero slot. Reject a truncated or surplus tail, a nonzero index
on background or an index outside the chosen owner's list.

The architecture compiler records a source key for each batch. This
binds its binary data, glTF description, drawing identity and ordered
ranges. It leaves the generated model, recipe and material bytes alone.
The picker checks the entire partition and matches the actual model
revision from the recipe, glTF, buffer and material images in import
order. File names come from bounded drawing names and IDs. A changed
accessor, replaced texture or interrupted rebake can invalidate a result
even if the file names and triangle counts agree. Check only the chosen
model. Reduced meshes have independent index lists. Decline to name a
drawing feature on these, on other geometry types or without a matching
report. Rigid models and rigid mounts are supported.

## Check

```sh
cargo test --locked -p render --lib survey::
cargo test --locked -p cli --test framing
AUTEUR_ENGINE=target/release/eng python3 -m unittest authoring.architecture.test_pick
```

In two 1280 × 720 views of a castle passage, a stride-three survey
found triangle 231 in a slate roof mount from both directions. The
closer request at (803, 471) sampled (802, 472). After trimming the
rear eave the same two cells resolved to vault stone and calcite in
the entrance assembly. All 32 models of the two relevant assemblies
were regenerated and compared byte for byte with the game in each run.

Opacity, decals, reflection, fog and the HUD can affect what the eye
sees. This reports the opaque survey winner underneath. At a boundary
use a stride of one at a supported resolution or check nearby cells.
