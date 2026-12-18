# Decide when to engage

An optional API 2 controller for [combat](../combat/README.md) actors.
A sentinel waits behind a shield and tries to answer an opening. A pursuer
closes faster, checks an approach with a false step, and attacks from
a different side. The output is an ordinary `CombatIntent`. Existing move
timing, recovery, stamina, collisions, guard geometry and hit tests still
determine the outcome. The helper needs only `motion.ts` and `combat.ts`.

## Add to a project

Use an editable project with the relevant combat actors already declared.
The command writes a new copy. Specify the IDs that will make decisions.

```sh
python3 -B -m authoring.tactics arena arena-with-opponents --ids 200 300
```

Use `--stage name` for another stage. For a bare rules directory use
`tactics.rules(out / "rules")` next to the combat rules. Append
`tactics.declarations([200, 300])` before `world.complete`. Actor 200
reserves `ta200_*` world values. Call once per controlled actor in the
control callback for `combatStep`, including the first tick of the stage.

```ts
function intentions(w: World): CombatControl {
    return (self, team) => {
        const hero = team.find(f => f.actor.id === 100)!
        if (self.actor.id === hero.actor.id) return pilot(w, self, team)
        return tacticsIntent(w, self, team, hero, {
            role: self.actor.id === 200 ? "sentinel" : "pursuer",
            sight: 9, leash: 14
        })
    }
}
```

The host supplies `pilot`, target selection and the roster. Give the
two opponents the same defined `actor.team` and the pilot another team.
Pass the entire previous roster to each controller. All allies considered
for cooperation must have declared tactics state. Where a team includes
other controllers, pass `squad: [200, 300]` to both participants. Pass
`squad: []` to act independently. Actors with an undefined team default
to independent decisions. Team damage remains a combat setting.

## Choose a role and tune its equipment

| Option | Default | Meaning |
| --- | --- | --- |
| `role` | required | `"sentinel"` or `"pursuer"` |
| `home` | actor spawn | Point to return to after abandoning pursuit |
| `sight` | 9 m | Acquisition range. A moving target can remain visible up to 117% of this distance |
| `leash` | 14 m | Home radius for pursuing a target |
| `reach` | about 2.4 m for a 1.8 m actor | Preferred centre spacing at the start of an attack |
| `reaction` | 10 or 8 ticks | Delay after an observation for sentinel or pursuer |
| `memory` | 96 ticks | Time to retain the last observed position |
| `ignore` | empty | Body IDs ignored by visibility and local steering rays |

The move slots `cut`, `returnCut`, `heavy`, `thrust`, `parry` and `evade`
default to IDs 1–6 respectively. Assign other IDs or set a slot to zero
to disable it. Missing moves and moves of another kind are skipped.
A shield requires a guard on the actor. To tune `reach`, hold the target
still and measure which starting distances produce useful contact with
the actual rig. Allow for movement during the windup. This setting changes
when an actor tries to strike. Only combat tests the animated weapon.

The controller samples the upper body and head against real colliders.
It sees broad visible cues such as windup, recovery, guard or stagger.
There is no input access and no exact opponent stamina reading. Samples
arrive after the reaction delay and are taken every half delay rounded
up. An action can begin and end between observations. Hidden targets leave
a last position. Giving up returns the actor home. Use non-colliding pose
bodies, or exclude the actors' solid bodies from the probes. Place physical
blockers even on cover whose visible mesh is decorative.

Combat commitment takes precedence over a fresh opportunity. The pursuer's
feint uses ordinary approach, braking and retreat before a strike. A fighter
with depleted stamina can give ground. Allies competing for a strike elect
one from their prior requests, in stable ID order on a tie. They can still
guard, evade, move apart or approach while a partner is committed.

Read `tacticsStatus(w, id)` for the previous decision, including `mode`,
`visible`, `last`, `memory`, `opponent` and `swings`. Use the delayed
position for the character's gaze. The clocks pause during held impacts.
A new target or a reset combat clock clears perception.

Local steering can navigate an immediate obstruction. A network of rooms
or stacked routes may require an authored path to a goal. Continue to feed
obstacles and walkable surfaces to combat for physical movement.

See the [native study](../../scenes/tactics/README.md) and run
`python3 -B -m unittest authoring.tactics.test_tactics` for headless
branch, reaction, visibility, spacing, resource and replay tests.
