# Rift Courier

Two people are calling from a failing refinery. The courier has one empty seat. Bank past oil towers, dive under the pipe crossings and get through the blast door in 75 seconds.

[![The two pickup collars, captured in the engine at picture 2520](../../docs/showcase/rift-courier.jpg)](../../docs/showcase/rift-courier.mp4)

[Gameplay clip](../../docs/showcase/rift-courier.mp4) · [Flight manual](PLAY.md) · [Test design](../../docs/decisions/0139-rift-courier.md)

## Fly it

Follow the [build guide](../../BUILD.md#quick-start) once. Run these commands from the repository root with a fresh project name.

```sh
python3 -B games/rift/make.py projects/rift
./auteur play projects/rift --fresh
```

Press Enter to launch. Steer with WASD, hold Space for short bursts and press X to brake. Aim low left to pick up the pump operator for seven extra seconds or high right for a medic who restores one hull segment. Press R to retry before filing the final report.

## Reproduce the test

```sh
python3 -B games/rift/test_game.py
./auteur batch projects/rift --jobs 3
./auteur release projects/rift dist/rift-build --guide games/rift/PLAY.md --size 1920x1080 --jobs 3
./auteur reel projects/rift games/rift/trailer.json dist/rift-film --size 1280x720 --controls
python3 -B games/rift/latency.py projects/rift > dist/rift-steering.json
node games/rift/browser.mjs projects/rift dist/rift-webgl.html
```

Open the HTML file locally in a WebGL 2 browser. It contains its own renderer, timer and keyboard handler, the same flight function and a subset of the generated assets. No browser library or running Auteur process is needed. The comparison shares the level data and art pipeline. It cannot measure the time an independent team would need to make the game from scratch.

### What the flight exposed

The first thermal model rewarded holding boost through a trip. In the revised model a trip caps target speed at 6 m/s until the turbine cools. The continuous boost recording now fails at the deadline. The two successful pilots use short bursts. A packaged window test also caught a held R resetting the level ten times. The restart rule now requires an active flight. The 30-tick hold in `held.log` must produce exactly one exit and a playable second launch.

The final Linux build reproduced **28,352 states across eight cases**. These include the starting pictures. The pump route finished in 68.7 seconds with 2,298 points. The medic route took a deliberate hit, recovered one hull segment and finished in 68.9 seconds with 1,866 points. The other cases exercise a retry, held restart, hull failure, a missed pickup, cruise-only flight and thermal shutdown. The browser test drove the same eight input streams through its keyboard update function. End reasons, passenger choices and elapsed flight ticks matched. The browser has no equivalent package verification or audio mix.

The steering experiment shifts every directional press and release by a fixed interval while preserving the original boost and brake schedule. Of 40 trials, 31 still won. At a 60-tick offset both survived. At 120 ticks only the pump route survived. At 132 both crashed. This tests the margin in two planned trajectories. It says little about whether a new pilot will read an approaching gap in time.

### Rendering sample

The revised course places 415 bodies and 61 meshes. Instances expand 78,354 source triangles to 1,591,048 across the course before culling. The ship uses 9,654. Pylons and pipe crossings separate into prebuilt pieces on impact. The wreck recording breaks three obstacles, the medic breaks one and the pump route breaks none. The fragment trajectories are scripted.

| RTX 3060, Vulkan | Original mean / p95 | New mean / p95 |
| --- | ---: | ---: |
| 1920 × 1080 | 9.38 / 9.73 ms | 11.85 / 12.71 ms |
| 2560 × 1440 | 11.40 / 11.56 ms | 15.83 / 17.39 ms |

Each profile sampled 240 offscreen PBR draws over 4,401 ticks on the pump route. The revised 1440p p95 exceeds the 16.67 ms budget for 60 Hz. Both new profiles reproduced the same simulation hash, with median rates of 1,757–1,779 ticks/s measured separately. Display presentation and input latency are outside these timings. First-time human play and other GPUs remain untested.

The 25-second clip cuts between the pump and wreck recordings. Use `film.json` for the continuous pump flight.

## Edit the game

The generated project is self-contained. To change it directly edit `rules/main.ts` and `scene.world`. For a repeatable rebuild edit the files here and generate a new directory. The generator starts with the empty template. `make.py` supplies the route and world placement. `flight.ts` defines motion, heat, contact, rescue and the deadline. `main.ts` controls the camera, falling trusses, cockpit, audio and campaign exits.

The two generated still textures are the distant cloud front and the basalt surface. All nearby structures and the ship are meshes. The turbine sound, score and cues are synthesized locally. Radio messages are captions with effects. The cockpit uses an opaque atlas on camera-relative geometry, with unlit lettering. The [lighting settings](../../docs/decisions/0140-lighting.md) control the haze, lamps, glowing engine nozzles, reflections and moving water. The screen trace can lose the reflection of a structure once it leaves the camera view. The optional lettering rebuild in `displays.py` used the local SVG renderer and Liberation fonts. The checked-in sheet keeps this tool out of the build.
