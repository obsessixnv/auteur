# 0222. Let a rule change the field of view

In The Last Sounding, the playable shoulder camera sees 53° vertically.
That width is useful for tracking a sword, a second opponent and a retreat.
It puts the eye very close to a pair of hands if the hands need to fill
a shot. Perspective then exaggerates whichever arm lies nearest the eye.

## Decision

Allow `view.look(from, at, fov?)` to submit the lens with the pose. Use
degrees, matching the world file. The script object remains the frozen view
from tick start. If the third argument is omitted, use that object's field
of view. Every call writes a complete view, and the final call for the
same ID wins. A close-up can hold a lens for multiple ticks and should
restore the play lens explicitly on its return or skip.

Keep the existing kernel view edit, hash, snapshot and replay format.
Check the angle in script and at kernel precision. Reject a bad view with
the rest of the tick, even when a double rounds onto the invalid boundary.
The camera travels through the same [framing](0177-framing.md), playback
and picture paths as before.

## Verification

```sh
cargo test --locked --release -p script --test rules
cargo test --locked --release -p cli --test framing --test film
```

The framing fixture changes only the lens between ticks 6 and 7. A subject
outside at 18° is visible at 47°. Every sampled hash must match a second
ordinary run. The rule tests cover the tick-start default, same-tick order,
equivalence to a kernel edit and atomic rejection of invalid values.

An existing Last Sounding recording which used only two-argument calls
matched all 33,302 states and every byte of its mixed soundtrack with the
new binary. Its last hash was `459c1a42440a3a50`. A game changed to use
new lens angles should expect new state hashes.
