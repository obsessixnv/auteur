# 0038. Three co-op prototypes on the author API

**provisional, chosen unattended**

Keep [the games](../../fixtures/PARTY.md) and their data inside `games/`.
[One shared TypeScript file](../../fixtures/shared/party.ts) assigns four
stations to two, three or four participants. The first keyboard can
supply secondary actions as in Hoist. In separate windows every player
can use the same pair of keys or their controller. No new runtime action
type is needed.

Sundae Relay uses repeated landing contacts and two ballistic arcs.
Piggy Airlines uses a torque-limited hinge under loose cargo in a changing
crosswind. Tub Club uses a pair of currents in each quadrant of a bath.
A bubble changing quadrants also changes who can affect it.

The controls favour a short two-button vocabulary. One keyboard can have
a limit on simultaneous keys, especially with four players. Separate
windows avoid that limitation. Automated events prove the mappings and
the real windows prove input replay. Human feel remains unmeasured.

Undo by removing the three game directories, generated examples and their
shared party helper. No runtime engine code depends on them.
