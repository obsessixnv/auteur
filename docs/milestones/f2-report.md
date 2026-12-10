# F2 report: the world drawn off-screen and saved as a film

Asked for by the director on 2026-12-10, between item f and the M5 work. Date of this report: 2026-12-10.

## Pass tests

| Test | Result | Where |
| --- | --- | --- |
| State hashes with rendering on equal the hashes with rendering off, at every tick | **Pass.** 241 hashes of the M1 chaos world with inputs, `eng film --hashes` against `eng run --hashes`: the two files are equal. Also 120 ticks inside one process | `f2_drawing_does_not_change_one_hash` (crates/cli/tests/film.rs), `drawing_does_not_change_the_world` (crates/render/tests/render.rs) |
| The same world and inputs give identical image files twice on the same machine | **Pass.** 91 PNG files of `m4_handle.world` from two runs of `eng film`, compared byte for byte | `f2_the_same_film_twice_is_the_same_files`, `the_same_world_gives_the_same_pictures_twice` |
| A film of `scenes/m4_handle.world` before and after the fix shows the hand off the bar, then on it | **Pass.** Measured in the picture of tick 180: 56 rows of sky straight under the hand before the fix, 0 after | `the_film_shows_the_hand_off_the_bar_and_then_on_it` |

The two films are in `docs/milestones/f2-films/`: `m4_handle_before.mp4`, `m4_handle_after.mp4` (181 pictures each, 3 seconds), and the picture of tick 180 of each.

All of this was run on one machine with a graphics card (NVIDIA GeForce RTX 3060, Vulkan). See "CI" for the others.

## What was built

- **`crates/render`.** A renderer with an app of its own, apart from the kernel's. `Renderer::frame(scene, bodies, view)` is given the shapes and where the bodies are, copies those numbers in, draws one frame into an off-screen picture and reads the pixels back. It has no way to reach a kernel. Boxes and balls, one directional light and ambient light, flat colours chosen by stable ID (greys for static bodies). No window, and no windowing library is built.
- **A view in the world file**: a point, the point it looks at, a vertical field of view in degrees. It is data; the simulation does not use it. Both M4 worlds have one.
  ```
  50.view 35
  50.position 1.9 1.8 1.5
  50.target 0.15 1.5 0.4
  ```
- **`eng film <world> --ticks N [--inputs <log>] --out <dir> [--view ID] [--size WxH] [--hashes <out>]`** writes `tick_000000.png` (the world as the file gives it) to `tick_00000N.png`, prints the paths, and writes `film.mp4` if `ffmpeg` is on the machine. ffmpeg is run as a program if it is there; it is not a dependency.
- **`film` over MCP and in `eng live`**: `film <ticks>` runs the ticks, draws the world after each, and gives the paths of the pictures, which an agent reads with its own file tool. The world goes on exactly as with `step` (test `f2_film_over_mcp_gives_pictures_an_agent_can_read`).

## Dependencies

Bevy's features `bevy_pbr` and `png`, enabled in `crates/render/Cargo.toml` only. This is the approved change. It brings wgpu, naga and the `image` crate into `Cargo.lock` as Bevy's own dependencies. Nothing was added outside Bevy.

Cargo joins features across a workspace build, so the kernel is compiled against a Bevy with these features on when the whole workspace is built. Nothing in the kernel adds a rendering plugin, and the hashes of every earlier test are unchanged.

## Frame time, as a budget

`eng film` reports the time to draw and save one picture. Budget: **40 ms mean per picture** at 640 by 360 (`render::film::PICTURE_BUDGET`); the report line says `within budget` or `OVER BUDGET`.

| Film | Pictures | Mean | Worst |
| --- | --- | --- | --- |
| m4_handle, 180 ticks | 181 | 17.4 ms | 1228 ms |
| m4_handle fixed, 180 ticks | 181 | 15.8 ms | 1081 ms |

The worst picture is always the first: the shaders are compiled then. Without it the mean is about 10 ms. Each picture is drawn at least twice (see below), so one draw is about half of that. These numbers were taken while another project was building on the same machine; they are an upper estimate.

## What makes the pictures the same every time

- One frame of the render app per draw, on the calling thread; Bevy's multi-threading feature is off.
- The pixels are copied from the graphics card right after the frame and waited for, so a picture is always of the frame just drawn.
- **Each picture is drawn until two draws in a row are equal and no shader is waiting.** The first frames of a renderer can lack shapes whose shaders are still loading; this was the one real hazard. A picture is never taken from a single draw.
- No anti-aliasing, no tone mapping, no dithering, no shadows, no effect that uses time or a frame count. The render app's clock is advanced by one tick per frame, never read from the machine.

## CI

CI machines may have no graphics adapter. The renderer looks for one before starting Bevy's renderer, which would otherwise end the process. With none:

- `eng film` ends with `error: this machine cannot draw: no film was made`,
- every rendering test prints `SKIPPED: no graphics adapter on this machine, nothing was drawn or checked` and passes,
- no other test is touched.

A skipped test is a test that did not run. The three pass tests above are proven on the local machine only until a CI machine with an adapter runs them.

## Limits

- Pictures are equal on one machine. Another graphics card or driver can give other bytes; nothing compares pictures across machines.
- Colours come from the stable ID, not from the world file. There are no meshes or textures.
- One view per film, fixed for the whole film.
- `film` over MCP uses the first view of the file and 640 by 360, and writes to the system's temporary directory.
- A film of N ticks at 640 by 360 is about 15 kB per picture on disk.
