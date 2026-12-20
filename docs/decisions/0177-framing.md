# 0177. Check the framing along a recorded camera path

Provisional, chosen unattended.

On Vesper Keep's first route a lamp post hid the traveller while its physics shape left a perfectly clear path. Short camera moves also carried the traveller below the bottom edge of the screen with no foreground obstacle. A physics ray can diagnose a blocked interaction. It does not answer either of these camera questions. Rendering the entire campaign to RGB would cost thousands of large images and still leave a human or model to examine them.

### Reproduce an observation

From the repository root, use a built [Vesper Keep](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/vesper/README.md) project. The project command and MCP tool take a named case. A reference trace is tied to the source, engine and inputs and checked for changes. The command returns a nonzero exit status if a budget fails.

```sh
./auteur framing projects/vesper-keep --case overtaken \
  --target body:100@0,.22,0 --only 1000:5999 --when-zero film \
  --reach-mm 6000 --margin-mm 240 --max-step-mm 1000
```

For every tick in the requested interval the case check compares the state hash, level, local clock, view ID, eye, aim and field of view with the project trace. This also applies to the views skipped by the filter. Moving a camera can leave the simulation hash intact.

For the full game use a native recording and the matching state log made with the same project and engine. Both paths are local CLI arguments. This check compares every simulation hash and measures the **current** camera. A state log contains no lens or mesh history. The resulting check needs no cached trace. No progress file is read or written.

```sh
./auteur framing projects/vesper-keep --recording play.log --hashes play.hashes \
  --target body:100@0,.22,0 --only 1000:5999 --when-zero film \
  --reach-mm 6000 --margin-mm 240 --max-step-mm 1000
```

`body:100@0,.22,0` means 22 cm up in the local coordinates of the coat. The default `look` refers to the current camera target. `only` is an inclusive range of authored mesh IDs. The target body's own mesh is excluded. Its separate attachments, other actors, animated props and ground can count unless the author restricts IDs. Here the range selects the scenery. `when_zero` requires a named world value to be zero. Every hash must match, even on a frame excluded by that filter. A project case can restrict its inclusive `start` and `end` ticks, or read a saved `baseline`. A recording covers the whole interval and must supply all states at 60 Hz, up to 216,000 ticks.

### What the report counts

- `blocked` counts frames where the centre ray through the target first meets another surface. `majority` counts frames where over half of the sampled rays are obstructed. This diagnostic can catch a lattice or framing through an arch. It is separate from the centre budget.
- `outside` counts targets out of frame, behind the camera or too close for a ray after applying the margin. A patch at the edge uses only its on-screen points. No selected geometry or no sampled rays makes the coverage check fail. No matching frames is an error.
- The default budgets `max_blocked` and `max_outside` are zero. `max_step_mm` optionally checks the largest eye displacement across adjacent included frames in the same level with the same view ID. Set `when_zero` to omit authored cuts. A travel budget needs at least one adjacent pair. The report names the first failing moments and up to eight obstructions with their authored locations.
- A successful result covers this input path, lens and mesh selection. It cannot certify every possible orbit, every visible pixel or the quality of the composition.

### Measurement

[Native replay](../../crates/cli/src/framing.rs) follows the actual level clock, cuts and pose. [The probe](../../crates/render/src/framing.rs) projects the chosen point onto a 16:9 image, using the vertical field of view. A grid of five columns and three rows extends 0.65 and 0.28 vertical half-heights on either side. Each ray starts at the 0.1 m near plane. It stops at the smaller of the configured forward reach (default five metres) and the target's forward depth less a margin (default 0.24 m). Crossing distance is measured along the actual ray from the eye.

Visit rigid glTF meshes and visible mounts in stable ID order. Evaluate mounting, slide, rotation and span from the same world pose as the renderer. Share one lazy triangle tree for placements of an imported model in the current level. Intersect both sides of full-detail triangles. Project a shared edge in the same arithmetic order from both incident triangles. A tie keeps the lower owner ID. A level change replaces the index. The engine command writes one TSV row per selected tick to a new file. Its optional stride still includes both endpoints. The [authoring command](../../authoring/framing.py) always checks every tick.

This geometry test ignores additive light, skins, particles, collision primitives, reduced meshes, alpha coverage, depth effects and overlays. A geometric intersection can be hidden by backface culling, a cutout or a lower-detail mesh in the final picture. Review the reported pictures before changing art.

### Regression checks

```sh
cargo test --release --locked -p render --lib framing::
cargo test --release --locked -p cli --test framing --test raycast
python3 -B -m unittest authoring.test_framing authoring.test_raycast
```

Require the nearest hit within 0.1 mm through 24 rotated poses, no false hit through an actual opening, correct clip and margin behaviour and no crossing on a hidden mount. The campaign test requires the old geometry to vanish on the first new stage picture. Every sampled state must match an ordinary replay. The project checks require CLI and MCP agreement, saved version isolation, the correct source line on a non-colliding mesh and rejection of changed evidence including an excluded tick.
