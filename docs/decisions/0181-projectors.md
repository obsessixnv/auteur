# 0181. Project a coloured pattern onto moving scenery

Provisional, chosen unattended.

In the Reliquary, amber and blue windows face the path. Painted colour on selected floor stones stayed underneath a passing figure. Moving the window left the patch in its old place. The intended shot needs the light to pass over the pilgrim's coat as he crosses the nave.

## Authoring

Use a PNG with sRGB colour and optional straight alpha. The file follows the [same limits as a panel sheet](../../crates/store/src/panel.rs). A level can use one projection sheet and a separate interface atlas.

```text
world.projections models/windows.png
8.body static
8.shape ball .015
8.collision off
8.position 0 3 2
8.projector 4 3 10 2 .018 0 0 448 336
```

The aperture is centred at body 8, perpendicular to its local −Z axis. Local X runs right and local Y runs up. Rotate or move the body to aim the light. The example uses a small marker that the author can place behind a window. A full-size object can carry the same property.

| Field | Range | Meaning |
| --- | --- | --- |
| Width, height | 0.02 to 128 m each | Cross section of the parallel shaft |
| Reach | 0.02 to 500 m | Distance from the aperture to the far plane |
| Gain | 0 to 32 | Surface colour multiplier above the existing light |
| Scatter | 0 to 1 per metre | Rate of colour added along the visible path through the air |
| Optional x, y, width, height | Integer pixels | A nonempty rectangle inside the image, measured from its upper left |

At least one of gain and scatter must be positive. Omit the rectangle for the complete image. The importer allows up to sixteen projectors per world. [Asset indexing](../../authoring/index.py) links each emitting body and level to the file. A same-path change of PNG contents shows up in the world diff. Both the file and individual placements can be fixed in the director file.

## How it works

The [renderer](../../crates/render/src/style/mist/projector.rs) extracts body positions in stable ID order. A draw covers the screen bounds of each oriented box, conservatively widening the bounds if it crosses the near plane. The [shader](../../crates/render/src/style/mist/projector.wgsl) reconstructs the first opaque surface from depth. The angle to the light comes from neighbouring world positions. The projected colour is multiplied in linear space by source alpha, incidence and gain. This increases the existing colour where that surface faces the opening. The last part of the shaft fades to zero.

A second pass intersects the view ray with the six faces of the box and stops at the nearer of the exit and the opaque receiver. It samples the pattern twelve times along the visible segment in PBR, six times in balanced mode. Fog settings control this atmospheric term. Contact shading, the rest of the atmosphere, transparent surfaces and the HUD follow. The comparison renderer ignores both terms. There is no prior-frame buffer, extra simulation step or change to input.

Bevy 0.20.1's spotlight texture reads one channel and uses a diverging cone. The parallel shaft keeps the image scale along a long aisle and transmits all three colours. A sheet and per-body rectangle bound uploads across repeated openings.

## Limits

This is a finite, screen-space lighting effect. Only the visible surface and camera-facing path have depth information. Occluders between the emitter and that surface do not cast new shadows. Authored reach and direction should keep the shaft within the intended room. Bright materials can clip, very fine patterns can shimmer, and depth discontinuities can disturb the estimated normal. A film should cover movement through the light as well as a stationary shot.

## Checks

```sh
cargo test --locked --release -p store --test textures projectors::
cargo test --locked --release -p render --test projector -- --test-threads 1 --nocapture
python3 -B -m unittest authoring.test_project.Workflow.test_projection_dependencies
```

Require valid crop bounds, exact save and load, package inventory, protected file replacement and unchanged gameplay state. On a 320 × 180 wall the surface test requires 4,800 to 10,500 changed pixels above eight levels and correctly oriented red and blue sections. Test rotation, a one-pixel green crop, zero alpha, limited reach and a replacement texture. A return to the first slide must be byte-exact. With surface gain disabled, require more than 12,000 pixels of scattering and no effect behind a nearer wall or with fog off. Skipped adapters give no evidence.

On a GeForce RTX 3060 using Vulkan, the slide changed 8,114 pixels in each of PBR and balanced and none in the comparison renderer. The air test changed 39,773 pixels with fog enabled and none with it off. All eleven native tests across the projector, lighting, mist, contact shadow, relief and additive suites ran on the adapter.

For a moving 1280 × 720 view in the game, compare six apertures at gain 6.4 and scatter 0.046 against the same scene with them disabled. Run off, on, on, off with 28 warmup draws and 128 measured draws per run. Mean PBR time per draw including readback was 10.17, 10.46, 10.39 and 10.25 ms. The two repeated stationary views matched exactly in both PBR and balanced. The timing includes neither the simulation nor monitor presentation. In the final art pass the shaft is less hazy at 0.023 with stronger colour on the receiver at 7.6.
