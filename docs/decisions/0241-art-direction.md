# 0241 · Connect the design brief to the recorded view

Provisional, chosen unattended on 18 December 2026.

The game designer decides where the eye should go and why a place looks the way it does. The engine can identify the object or camera that breaks a measurable promise. An agent can then change one authored field, replay, and show both pictures to the director. A generic score for beauty would hide those choices.

## A reproducible failure

From the repository root, use a release engine and two new folders outside the project. This [blockout](../../scenes/composition/turn.world) and its [brief](../../scenes/composition/turn.json) require no GPU.

```sh
./auteur new projects/quay --template empty
cp scenes/composition/turn.world projects/quay/scene.world
cp scenes/composition/turn.json projects/quay/art-direction.json
./auteur art projects/quay --case smoke --out projects/quay-before
```

Open `projects/quay-before/index.html`. The first run returns status 1. In **Visibility**, orange covers the entire projected crate. Body 2 at `scene.world:8` is blocking it. Move the obstruction by changing `2.position -1 1 0` to `2.position -1 1 4` in the project.

```sh
./auteur art projects/quay --case smoke --out projects/quay-after --view brief
```

At tick 3 the crate now covers 144 samples, 2.24% of the frame, and the full projected surface is visible. The same limits pass. The blockout establishes a sightline. The plan for oak and iron still needs a finished object and a visual review.

## Contract

- `format` is 1. Give `place` and `intent`. Optional `history` and `motif` explain the setting. Use at most 320 characters per statement. Each of 1–32 named `subjects` needs `ids` such as `"102:118,240"` and a `purpose`. Describe `material`, `construction` and `wear` where useful. Subjects can overlap. A hand and the whole arm can have different requirements.
- Choose `size` in delivery pixels, `step` in pixels between samples, and `render` from `geometry`, `pbr`, `balanced`, `judge` or `rays`. The defaults are `[1280,720]`, 3 and `pbr`. The [native survey](0240-camera-survey.md) sets the size and sample budgets. A 1920 × 1080 picture needs at least stride 3.
- Use 1–6 `views` in increasing tick order within the chosen recording. Each view binds `tick`, the intended `read`, one named `focus` and a dictionary of `checks`. Check the focus and up to seven further subjects. Refer to every subject somewhere. Set `level` to guard an expected destination. Up to eight `exclude` rectangles can omit bars, a title or a HUD. Each rectangle is `[left, top, right, bottom]` in fractions from 0 to 1 with the origin at top left. Left and top are inclusive. Exclusions affect all subjects and remove whole overlapping tiles from the rival-light check.
- Keep briefs inside the project. Select a different file with `--brief relative/file.json`. Use `--baseline NAME` for the archived brief and sources of a local save. Both `--view brief` and `--view full` include every finding. The full view also includes the lens, source, blockers and detailed measurements. The project MCP tool `art` accepts the same read-only options. Only the local command takes `--out`, a new folder outside the project for the offline viewer, PNGs when present and full JSON. A normal failure still publishes the evidence. Invalid or incomplete input aborts the export.

| Check | Evidence |
| --- | --- |
| `min_samples`, `min_area_pct`, `max_area_pct` | Foremost samples owned by the subject and their share of all included cells |
| `min_visible_pct` | Visible samples as a percentage of the projected footprint within the frame. Off-screen portions are outside this measure. |
| `centre` | A rectangle containing the mean position of visible sample centres. Both boundaries count. |
| `min_textured_pct` | Share of the visible subject with a colour map |
| `min_colour_texels`, `min_normal_texels` | 10th percentile of the smaller singular value of the UV derivative in source texels per delivery pixel. Only mapped points contribute. Pair with a coverage limit. |
| `max_copies` | Most visible instances of one model path within the subject. Different paths with identical contents are distinct. |
| `min_edge_luma` | Median absolute byte-luma difference between adjacent included cells across the silhouette, in four directions |
| `max_dark_pct`, `max_bright_pct` | Percentages of final encoded subject samples at or below 12 and at or above 245 on a 0–255 scale |
| `max_rival_luma` | Largest mean byte luma on a separate tile of a 16 × 9 grid, including sky. The most common surface on that tile may be behind a light or overlay. |

No visible samples always fail, even with a permissive maximum. A limit without evidence fails separately. Stride, sample counts, masks, skinning, UV allocations, raster boundaries and display effects all matter. The texture checks cannot detect a blurry source enlarged to meet a density target. The luma checks use encoded Rec. 709 weights on the actual PNG bytes. They do not measure scene illumination in lux.

## Audit

Compare a normal headless run and an independent camera replay at every tick through the final requested picture. Require matching active level, state, dimensions, profile and ID groups. Save source, executable, brief, input and trace digests. Recheck the project and engine before publishing. The offline viewer uses the native images unchanged and draws into a separate canvas. It requires no network, server, GPU capture extension or AI account.

Tests planted a completely hidden marker, an undersampled UV chart, two identical accent models and a bright competing lamp. Moving the blocker, changing six UV components, moving one duplicate and dimming the lamp cleared the corresponding findings. The lamp edit preserved the simulation hash and sample count. Negative cases include missing colour evidence, full-frame exclusions, bad IDs, damaged buffers, wrong levels, changed traces, script-like text and a saved-version MCP request.

A five-view audit of *Drowned Noon* compared 18,621 states. Excluding the bars, text and title at 16,274 left 30.4% of the keeper's visible samples in deep shadow. The mask itself measured 2.13 colour texels per pixel at the lower decile. Combat views at 16,628 and 18,620 showed roughly 38% and 42% deep shadow on the keeper. The findings direct attention to the shadow response and the coat's UV chart. They do not establish how the new art should look.
