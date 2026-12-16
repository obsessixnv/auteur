# Saltline art sources

## Scene and sound

The project builds the [vehicles](vehicle.py), [road](causeway.py), [boatyard](boatyard.py), [headlands](headlands.py), [rock formations](basalt.py) and [water](sea.py) from local geometry. [The workshop](workshop.py) makes the surface maps and exports the meshes. The light on the water reflects the sky and scene in the native renderer.

[The score generator](score.py) synthesizes the music, ambience, vehicle sounds and equipment cues locally. [The audio rules](radio.ts) schedule them from game events. No voice recordings or sampled music are required.

[The dashboard](dash.png) is a packed sheet of text and instrument artwork. The project copies it directly. To redraw it, run `python3 -B games/saltline/dash.py` with `rsvg-convert`, Nimbus Sans, Nimbus Sans Narrow and Noto Sans Mono available. The project distributes rasterized labels, with no bundled fonts.

[Cabin geometry and print](cockpit.py) use the same local mesh and texture builder as the truck. The windscreen beads are fixed geometry. The moving spray outside the windows comes from [contact and wave rules](chassis.ts) and the [engine's particle layer](../../docs/decisions/0158-spray.md).

## Distant weather

The built-in image generation tool produced [dawn.png](dawn.png) on 16 December 2026. This is the original 2,172 × 724 PNG for the distant horizon. The prompt was

```text
Use case: photorealistic-natural. A single extremely wide, borderless 3:1 landscape photograph for the distant environment of an original North Atlantic coastal rescue game. The entire image is a cylindrical panorama spanning approximately 170 degrees horizontally, horizontal and perfectly level horizon, the camera barely three metres above the waterline in the middle of a fjord. Nothing close to the camera. The unbroken waterline is at 78 percent from the top of the image. All land is distant and atmospheric, the bottom 22 percent is open teal-grey choppy water with fine running whitecaps. Dramatic meeting of deep petrol and blue-grey storm and molten apricot sunrise. A steep dark craggy volcanic island cliff silhouetted in mist far on the left, streaks of snow, tall narrow dark sea stacks, diminishing layers of jagged mountains receding toward the middle-right. A gap of open sea to the horizon just left of center, where low breaking clouds pour real shafts of golden dawn light over the middle distance, a quiet warm fire of diffuse gold reflected on the water. Broad severe steel-blue organically layered low thunderclouds across the entire upper sky, fine shredded rain squalls and mist, blue ridges on the right, a handful of MINUSCULE warm dots of lights low at the base of a distant island. Rain-blurred far mountain details yet exquisitely sharp film texture and credible atmospheric scale. Moody Nordic natural location photography on 35mm film with highlight detail and rich blacks, subtle realistic palette. A continuous sky and distant coastline from edge to edge, no framing devices, no fisheye or bent horizon. No foreground or nearby objects of ANY kind. No large buildings, no vehicles, no ships, no people, no bridge, no road, no foreground rocks, no enormous or blown out sun, no lens flare, no text, no interface, no lettering or watermarks, no letterboxing.
```

SHA-256 `644bbd8c9403ef6899d82abb724f14af4f114b4075972e9373476520f4b469ee`.
