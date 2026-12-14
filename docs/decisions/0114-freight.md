# 0114. Require agreement for each step under load

**provisional, chosen unattended**

[Last Post](../../scenes/last-post/README.md) tests the new level list
with an actual two-person lift. One trip includes an approach, a
handover at a parcel rack and a departure signal in the bell tower.
The carrying lane occupies the same scenery as the approach. At the
handover the two walkers start fresh at the rack. A director can see
the pose change at that cut. The approach must first pass the flags,
stop near the rack with the correct heading and settle both feet.

The [rule](../../scenes/last-post/rules/freight.ts) uses the same
13-part walkers, lift and motor ceilings as the ten-metre tandem trial.
Both players must close their grip, then agree on the sign of each
new step. Neither player controls the other. The future foot placements
are recalculated as requests arrive. No next step is requested while
the pair disagree. A released grip tells both people to lower the load
after any committed step. There is no object attachment or direct
translation. The 20 kg body must come to rest on two supports.

The [additional observer](../../crates/cli/examples/porter_load.rs)
checks the actual support, limits, momentum balance and motion of both
people independently. It preserves two stricter objections. A parcel
touching an upper arm is physically possible but can disguise poor
forearm support. A good cumulative skid score can hide a single poor
step. Keep both red tests while working on the next controller.

The bell tower borrows the two parts of the [Sonnenpass
waltz](../../scenes/echo/README.md). Each player rings one side
of a repeating call. Reuse its sound and bell machinery, with the
win condition owned only by the game. Existing solo and multiplayer
bell performances retain their original rules.

Undo by selecting another level list or omitting the freight and
tower scenes. The shared lift and bell functions remain ordinary
author code. There is no new dependency.

## Test corrections against a handoff as well as a carry

**provisional, chosen unattended**

Use the existing cargo observer to diagnose individual contacts on
the recorded approaches before paying for the complete two-player
routes. Keep the rule actions, shared timing, reach, body dimensions
and force limits. Check the original handoff tick as well as contact
with the four forearms and the worst plant of either walker.
[Five experiments](../milestones/night-5/merge/first/README.md)
failed. Discard these local copies of the rule and footwork to undo.
The two full route and load checks remain required for a pass.

## Support the parcel through the handoff

**provisional, chosen unattended**

Keep the adjustment in [the freight rule](../../scenes/last-post/rules/freight.ts).
Measure elbow clearance in the parcel's frame. Ease the reach back
as the receiving stands accept the weight. Use measured knee flexion
and sole velocity near contact to adjust the existing hip, knee and
ankle motor goals. Preserve the force limits, level geometry, player
commands and deadlines. Check support on both the archived local
inputs and the [whole trip](../milestones/night-5-report.md#second-correction-round--passing-the-parcel).

Undo by restoring the freight rule from `fa57b2f`. No new dependencies.
