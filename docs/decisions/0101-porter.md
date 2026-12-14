# 0101. Load a porter and fit the physical body to its skeleton

**provisional, chosen unattended**

A local glTF file supplies one textured mesh, skin weights, inverse
binds and a named tree of joint pivots and endpoints. Start with one
upright rest pose facing positive Z, metres and Y up. Supply the same
asset with the engine for existing `skin hiker` worlds. Their shapes
and anchors still come from those worlds. In a new world a file
name in place of `hiker` asks for the measurements from the skeleton.
Do this during import, before building the simulation. A picture
must never change a collider.

For a file binding, write `shape bone` for all 13 bodies. Leave out
their positions and the twelve joints' anchors. An optional pelvis
position places the whole figure. Keep masses, constraints, motor
limits and the IDs of all parts in the world. The file names the
pivots. Each link centre lies halfway to its next pivot or endpoint,
except the pelvis, which has its own centre. Fit the solid length
and cross-section with the proportions of the free walker. Quantise
the derived geometry to a micrometre to avoid platform or decimal
rounding changing a nominal clearance. Joints sit at the measured
pivots. Only a deliberate change to the input file may change the
physics. A fixed shape, anchor or position must veto an indirect
edit through the skeleton. Preserve the editable form on save.

An indexed glTF 2.0 mesh with a single embedded data buffer and a
single textured material keeps this first importer small. Accept
standing translations and an explicit scale. Reject simplification
that would discard vertex weights. Check the named hierarchy,
inverse matrices and welded seams before binding it. Reserve the
otherwise unused red channel of the roughness image for an optional
coat mask, selected by `asset.extras.auteurTint`. A chest colour can
then distinguish players while leaving the face untouched. Remove
that property to undo the mask.

Store explicit pelvis placement even when it happens to equal the
current default. A future resize needs to know whether the hips
are pinned to that height. Keep one field per line on the measured
bodies and joints. Otherwise a second kernel keyword inside a numeric
field could replace a measurement while parsing.

## What must hold

- At least 20 real changes to proportions must produce the expected
  measured sizes, centres and anchors. Changing art alone must
  preserve all physical states. Keep an invalid file or a change
  to a fixed measurement from reaching a running session.
- At least 20 varied movements must exercise the bound actor. Verify
  the connections and weights, the actual drawn mesh, the joints
  and replay. Show the difference in a film. Check from multiple
  directions and look for visible holes.
- Refuse invalid trees, inverse binds, weight data and bad geometry.
  Keep the ordinary static asset checks.

Undo the physical fitting by writing out the resolved boxes,
capsules, positions and anchors and using the older `hiker` spelling
on a compatible skeleton. Restore the earlier garment renderer from
`522f81e` to remove the bundled mesh.

## Keep the boot out of the glove

**provisional, chosen unattended**

A region near the fingertips could be reassigned to the boot and
still satisfy every centre, seam and bind check. At the top of the
wave that turned a 2 cm edge into nearly a metre. See the [picture
and trial](../milestones/night-5/round-3/critique/README.md).

For this one closed shell require one connected patch of positive
influence per bone. Also require one connected patch where the bone
carries at least half the weight. Use triangles after joining coincident
seam vertices. Testing only dominance would let partial influences
drag the same patch away. Testing only positive weights would let a
thread of tiny influences connect the hand to the shoe. An artist
may need a different rule for separate clothing in a future importer.

Undo by omitting the region check after the surface check. No new
dependency or change to the simulated dimensions.
