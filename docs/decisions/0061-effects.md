# 0061. Reconstruct short particle bursts from the tick of contact

**provisional, chosen unattended**

A render clock would make a burst depend on frame rate. A window that
draws once per five ticks would give a different result from a film.
Instead, a rule calls `w.effect(kind, point, normal?)`. The two
[styles](../../crates/render/src/effects.rs) are dust spreading under
drag and ballistic sparks with short trails. Both use a direction out
from the surface, defaulting to world up. The rule decides the cause
and placement. Nothing is emitted automatically from physics contacts.

A [launch](../../crates/kernel/src/effect.rs) is a visual edit. The
engine supplies the tick. The origin and surface normal are in world
coordinates. The initial visible frame is the next one. The engine
retains a dust launch for 42 ticks and sparks for 27. Individual
particles shrink away at different times. Eight calls per tick across
all rules bound the live set. Invalid commands fail the entire tick.
The limit and lifetimes can be changed in the effect module.

Only the launch data enters the scene, snapshot and reliable stream.
It affects the frame hash while present. It cannot change body
state, wake a sleeper, or reset client prediction. A guest uses its
displayed tick and waits to draw a launch received early. A late join
receives the live set with the world. The position and launch tick
seed the spread. The stage builds one depth-tested mesh with opaque
vertex colours, so the particles occlude and disappear behind bodies.
They have no colliders and cast no shadows. A direct render of a scene
containing effects needs `Looks::at_tick(tick)`. The engine supplies
that for play, films, review and profiling.

[Headless checks](../../crates/cli/tests/effects.rs) compare with an
otherwise identical run without particles, restore during both bursts,
test no release and check two join times. [The picture check](../../scenes/effects/check.py)
needs a graphics adapter and FFmpeg. It compares two complete renders
and a third with only the emission calls removed. It checks movement,
side of the screen and absence outside the lifetime. Starting a new
film in the middle must recover the same pixels.

Undo by omitting the effect calls in rules. There is no change to
the world file format or hashes of scenes without active effects.

The round 4 critic found that loading a standalone scene could prefill
the burst list with hundreds of future launches. A standalone scene
starts without bursts. A [live scene](../../crates/kernel/src/scene.rs)
travels with its tick. Reject future and expired entries when decoding
it, and reject launch edits whose tick differs from their transaction.
A pending edit can survive a cold fork before a step. Only visible
launches enter the hash at the displayed tick. A [window test](../../scenes/effects/linked.py)
checks host and guest against a cold replay on each side of both expiry
boundaries. Undo the decoder change by removing tick checks at the
cost of accepting unbounded future history again.
