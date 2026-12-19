# 0282. Cast free projectiles through the posed combat scene

Provisional, chosen unattended.

A released dart can travel through an entire forearm between pictures.
An ordinary ray against static bodies also misses a shield moved into
the path this tick. The solver already has the trajectories of both
the fighters and the scenery.

The third argument of the optional [environment callback](../../authoring/combat/README.md#cast-a-projectile-against-this-ticks-poses)
is a read-only query over those moving surfaces. It takes a capsule
sweep and optional excluded actor IDs. The query shares volume sampling
and damage zones with melee. A carried edge uses its owner's side when
testing a guard. A free shot uses the incoming relative velocity. This
still works after the shooter has left the scene. The earliest contact
wins. Exact ties favour scenery, parry, guard, evade and then damage.
Actor and body IDs break further ties.

Weapon exchanges settle first. The external query can hit living actors
using their poses for the current exchange, including the last published
pose during a freeze. Multiple queries in a callback see the same scene.
The resulting external losses apply after the callback returns. The
project owns projectile motion, lifetime, wall response, allies, repeated
hits, reactions to defence, audiovisual feedback and any secondary flight.
Keep that flight inside the supplied set of obstacles.

The [native test](../../authoring/combat/test_cast.py) uses a small
press plate, a physical guard and two joints which cross between
pictures. It exercises front, rear, off-shield, parry, evade, missing
and excluded targets, cover in transit and an actual wound. Reversed
actor and obstacle lists produce the same state on all eleven pictures.
