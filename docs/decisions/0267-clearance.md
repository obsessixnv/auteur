# 0267 · Include decorative surfaces in a camera's sight tests

Provisional, chosen unattended on 18 December 2026.

At the foot of the crypt stair a masonry arch crossed the last thrust.
The [camera](0252-follow-camera.md) still reported a lock. Its collision
rays did not include the stonework in front of the picture. Giving every
ornament a physics body would change movement and weapon contact. Reading
the GPU depth buffer in a rule would tie play to device timing.

## Static coverage

The [clearance tool](../../authoring/clearance/README.md) shares stationary
mesh selection and posed triangles with [the light bake](0243-irradiance.md).
Keep the same limits of 32,768 selected surfaces and 2,000,000 triangles.
Exclude lights without surfaces, additive triangles, moving objects and
objects whose opacity depends on a value. Fixed mounts are eligible.
Reject empty selections and volumes without any marked cells.

Rasterise closed cells against both faces of each triangle. Clip the
three coordinate intervals first, then test the triangle normal and the
nine edge cross products. Split the longest remaining extent and reject
whole boxes before descending. Budget 160 million box tests. Emit a
directory of at most 350,000 bricks of 8 × 8 × 6 cells and at most
131,072 nonempty payloads. Each directory entry uses three printable
six-bit digits. A payload uses 64, one for each column. Values are
immutable TypeScript literals. The rules do a finite segment walk
through cells in distance order without unpacking the full field.

Retain the original collision query and take the nearer obstruction.
Keep slope sensing entirely physical. In shoulder mode a deliberate
turn in a short space may put the camera on the other shoulder. The
lock chooses between the two available views. The solver checks the
chest and sides of the target as well as the distance to the player.
A blocked target can bring the view nearer, with up to 16 tests along
the boom. Limit the final change of direction to 0.074 radians per tick
with the extra sight probe active. An intentional cut resets the view.

The field describes surfaces. A camera starting well inside a large
solid can see empty cells. Use normal colliders for support and solid
volume exclusion. A cell can also close a narrow gap. Use the smallest
area and resolution that pass the shot tests. Keep the generated rules
in the game. Check them against the source before distributing a build.

## Checks and limits of the evidence

- Three renderer tests cover oblique cuts, winding, closed seams,
  over 17,000 barycentric samples, capacity, encoding, selection and
  moving geometry. Seven CLI framing cases include moving the decorative
  gable, checking for stale coverage and refusing to overwrite the output.
- The [independent slab comparison](../../authoring/clearance/test_clearance.py)
  covers 1,208 signed, oblique, parallel and interior segments at 1e-10 m
  tolerance. Run the same 160-tick [turn](0265-shoulder-camera.md) with
  all four walls set to `collision off`. Keep the same picture margins,
  step limits, near-plane and acquisition checks.
- A 6.5 cm crypt field selected 752,702 triangles, marked 435,082 of
  5,015,085 cells and used 430,051 bytes. Two exploratory controller runs
  had the same combat outcome with different camera positions. At tick
  1,612 the PBR survey with a five-pixel stride saw 153 of 2,086 projected
  player samples and 1,104 of 2,277 opponent samples with the physical
  rays alone. The extra view tests saw 2,656 of 3,095 and 3,055 of 3,363.
  These fractions depend on the pose and lens. They do not measure taste
  or certify every intervening frame.
- The wider courtyards and roofs in a second assembly took 5,378,935
  bytes for 109,788,300 cells. All 3,601 replay hashes agreed with the
  controller run. Peak view changes were 0.207 m, 4.24° and 1.921°,
  rounded up. The actor can still eclipse a weapon and a moving prop
  can still cross the view. Review those with [survey](0240-camera-survey.md).
