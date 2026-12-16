# 0155 · Value-driven artwork in screen space

Provisional, chosen unattended.

An agent making a driving game needs a legible speedometer, mission instructions, an indication that the winch can attach and a visible warning under load. Breakwater positions textured objects in front of a moving camera. This requires camera math in each game, pose updates, depth management and a way to keep the artwork clear of physics queries. A shaky chase shot should never shake the speedometer.

## Contract

Each level can supply one still PNG and a set of numbered [panels](../game-author.md#screen-artwork). A panel maps a region of the image onto a rectangle in the same logical coordinates as pointer controls. A panel cannot receive focus, intercept input or enter the body list. Buttons and dialogue retain their existing priority. A director note replaces the entire interface.

Game values can select a frame, write a fixed count of decimal digits, fill a gauge, control opacity or select a visible state. Resolution uses current values only. There is no render timer. A missing control hides its panel. A game can remove its panels without changing the state hash as long as it keeps the same values. Movement, timers and rounding policy beyond the built-in digit display belong in the game.

## Data flow

The store checks the atlas and every possible crop, including all frames of a strip, before accepting a level. The PNG has the same size and path checks as a material. The alpha-preserving decode has a separate cache entry from opaque maps using the same bytes. `world.atlas` can be locked even against a file replacement under its original name. Lock panel records separately. Packaging follows the same dependency.

The renderer uploads one unlit texture and batches the visible quads in increasing ID order, with the highest ID in front. Changes to values that resolve to an identical display reuse the existing mesh. The camera, target and screen coordinates are shared with the existing control pass. A frame's physical measurements stay independent of lighting and UI.

`moment` and the browser replay get the rectangles, exact source crops and opacity from the same resolver via the native spatial trace. The browser only draws this layer in model mode while following the recorded camera. It allows hiding the layer to inspect the world beneath. The canvas and native blend paths can differ at translucent edges. Use native captures for pixel comparisons. A free camera or an editable scene has no recorded HUD.

## Checks and boundaries

Import tests cover missing values, invalid rectangles, overflows, transparency, revision tracking, lock enforcement, package inclusion and round trips. Native pixels check overlap order, opacity, hiding and restoring artwork, a moving view, a note and a level change. The workflow test follows an asset through dependency lookup, a recording, a frame query and a self-contained replay. On the rescue drive, adding a visible panel, a live gauge and a conditional second panel preserved all 1,931 recorded states.

The author supplies artwork and any fonts used to generate it. No font renderer, external service, scripting callbacks, arbitrary text substitutions or editor for slicing atlases are required by the runtime. An eventual UI authoring tool can write these same records.
