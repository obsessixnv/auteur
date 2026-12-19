# 0280. Timed actions can be interrupted

Provisional, chosen unattended.

The Grafter needs a free hand and a moment of safety to heal. Representing
that movement as an evade or a parry would protect the drinker at the moment
of greatest risk. A strike would need a false damage volume. An independent
timer would have to reproduce the rules for buffering, recoil, contact,
hitstop, interruption, recovery and replay.

[Combat](../../authoring/combat/README.md) now accepts `kind: "action"`
with the same timing and travel fields as other moves. It grants no
defence and emits no attack sweep. It still requires a positive active
window. The game decides what a successful action does. For example, it
can pay for and apply a heal on one specified age after inspecting the
resolved actor's health and stagger. During a contact hold the actor repeats
its age, with no parts to apply again.

No saved fields or engine commands change. Existing projects keep their
installed extension until they choose to update it. An exhaustive switch
over the TypeScript union needs a branch for the new kind when updating.

[The native comparison](../../authoring/combat/test_combat.py) covers
23 short encounters in both roster orders. A bare action costs stamina once,
completes its recovery and crosses a target with no outgoing damage. In
a separate recording an active action with guard held takes the ordinary
wound and stops after the hit. The tests compare the complete hash histories.
