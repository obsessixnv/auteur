# 0163. Measure the current space between two solids

Provisional, chosen unattended.

A hand can leave a handle during a simulation step. A contact observed during that step can still be present when the final pose puts the two solids centimetres apart. An author investigating the last stroke of the North Reach pump needs both the event and the final separation.

## Query

In Rust, `kernel.surfaces().proximity(a, b)?` measures the colliders at the poses in that immutable snapshot. The result holds a signed distance in metres, a point on each surface in world coordinates and the world unit normal from the first solid towards the second. Project the vector from the first point to the second onto the normal to recover the signed distance. Negative means penetration. Reverse the IDs to swap the points and reverse the normal. Coincident or tied features can have many valid solutions. The ID order makes the choice repeatable.

A missing or noncolliding body returns `None`. Identical IDs, invalid poses and unresolved geometry produce an error. The existing contact graph, gap query, physics step, replay hash and script API remain unchanged. No shape is inferred from visible costume parts. This first version is a Rust measurement API.

The computation uses relative translation to preserve precision. Rounded shapes use their central segment or point and a separate radius. For separated box features a bounded refinement projects the witnesses back onto the surfaces. Intersections use the contained axis or a fresh manifold. No impulse history or warm-started contact is required.

## Verification

Run `cargo test --locked --release -p kernel --test proximity`. In the departure example body 24 begins 0.5 mm inside body 17. On tick one the contact pair is still present while the gap at the new pose measures 29.5 mm. The probe leaves all 60 hashes equal to a second independent world, survives a snapshot restore and responds to a collider being disabled. The other cases check inclined surfaces, exact tangencies, crossing capsule axes, coincident centres, parallel faces, swapped IDs and the distance of each witness from its own shape. The tests use metre tolerances at the scale of these scenes. Large world coordinates still limit world-space precision.
