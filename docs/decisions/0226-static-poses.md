# 0226. Move decorative bodies without waking the world

The Last Sounding poses hundreds of pieces of armor, weaponry and
architecture with rules. Profiling its editable campaign showed time
spent waking every body and revisiting joint setup when the scene had
no colliders or joints.

## Decision

Keep transaction staging and validation. If no intermediate scene is
needed, every change to an existing body is a pure placement or rotation.
Only use the shorter commit path when **every** body in that scene is
static with collision off and the scene has no joints. Even a single
untouched collider selects the ordinary path. A change to membership,
body kind, shape or collision also takes the ordinary path.

Write the position or rotation in place, keep its transform synchronized,
and preserve the change marker, disturbance clock, order of edits,
replay and snapshot histories. Skip the calls to wake bodies and
configure constraints for this case. A pose before the first step
must still appear on that first step. A subsequent transaction can
make the scenery solid again.

## Checks

The [moving-set test](../../crates/kernel/tests/moving_set.rs) compares
96 props with sparse IDs against transactions reasserting gravity to
force the general path. It repeats IDs, turns a body without translating
it, rejects a bad transaction, crosses two epoch boundaries, restores
each saved state, enables collision, drops a ball onto a platform and
removes its support while the ball is resting. It compares all 240
subsequent physical states.

On a shared Linux machine, eight alternating 6,200-tick samples from
the same Undertow opening produced identical state files and event
output. Median process times were 20.54 seconds before and 18.16 after
the change. These measurements include startup and script compilation.
The full open and seal campaigns matched all 30,825 and 33,302 states,
respectively. This measures replay time. It does not measure rendered
frame rate or predict performance in a scene with dynamic rigid bodies.

```sh
cargo test --locked --release -p kernel --test moving_set --test edit --test capture
```
