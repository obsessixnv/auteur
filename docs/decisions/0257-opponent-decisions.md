# 0257 · Delayed observation and coordinated attack turns

Provisional, chosen unattended on 18 December 2026.

Supply an optional [tactics extension](../../authoring/tactics/README.md)
to the control callback of [0238](0238-motion-and-combat.md). A sentinel
can wait, guard and answer a committed opponent. A pursuer can close,
check its advance and press from a different side. The host chooses the
opponent, team and move slots. The controller publishes an ordinary
`CombatIntent`. Combat continues to enforce movement, resources, pose,
hit geometry and recovery. No camera, input reader, new engine API or
mutable script state is involved.

## Resolution

Capture a small observation only after a sight test against colliders.
Check the chest and head. A negative observation contains no pose. Deliver
each observation on the actor's unfrozen combat clock after a configurable
reaction delay. Alternate two pending samples at half that period, rounded
up. Keep a last position for finite pursuit and damp the target lead by
limiting projected travel. Losing a target or overextending can send the
actor home. The pursuit ray and wall steering are local. Long routes can
need a navigation planner.

Use delayed attack cues, facing, target movement, distance and the
fighter's own stamina and poise. A feint is a step in and a check of that
step. Once a move starts, its actual timing remains binding. Declining
an immediate counter to recover can be the right response after an
expensive block.

Each participant offers a request when facing a reachable target with
enough energy. Resolve grants using the previous requests, urgency, wait
and stable IDs. A participant in a strike reserves the turn through
recovery. Another can flank or prepare to close. Give the nearby partner
time to act before making a new attempt. A stale request from a frozen,
absent or interrupted fighter cannot reserve the next turn. All controller
state lives in the same world as the combat values.

## Evidence

Run `python3 -B -m unittest authoring.tactics.test_tactics`. Three native
runs cover six episodes in 1,600 steps each. Reversing the roster and
ally enumeration must preserve every hash. Fork a visible input and check
the delayed response. Fork movement by more than a metre and attack behind
a wall. The defender, including its pending observations, must remain
identical for 114 monitored pictures. Also require a low-stamina withdrawal,
a guard break, recovery punish, home return and coordinated pursuit.

The [native study](../../scenes/tactics/README.md) uses the armoured
reference rigs. A 96-case reach probe varied both weapons, four strikes
and standing distances from 1.20 to 2.96 m. It informed a preferred
opening near 2.4 m, with a separate allowance for a thrust. These ranges
are tunable for other authored clips and weapons.

In the 154-step duel the shield intercepted the cut on picture 53.
A return stroke landed on 93. Removing the input yielded a thrust on 99.
In the 520-step pair study, the pursuer changed distance from 2.95 m
to 2.54 m and back to 2.75 m before committing. The two opponents
maintained 1.96 m minimum spacing and landed five alternating blows.
An earlier version let the quicker actor take consecutive turns when the
other started too far away at the end of recovery. The waiting fighter
now closes during late recovery. This is a local coordination rule.
Keeping an opening free for every other fighter regardless of position
would stall a lone attacker.
