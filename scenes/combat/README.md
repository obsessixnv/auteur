# Sparring study

A 620-tick instrument for the [portable motion and combat extensions](../../authoring/combat/README.md).
A fluted harness carries a two-handed sword. A shorter figure in a split quilted
jack carries a shield and a short sword. Their working edges, timing, defences,
grip and nominal dimensions live in [sparring.ts](sparring.ts). The drill
issues ordinary control requests to both actors.

## Reproduce

From the checkout, use the [release engine](../../BUILD.md), Node and Python.
Set `AUTEUR_ENGINE` to an absolute path for another compatible build.
Choose a new output directory for each command.

```sh
eng=${AUTEUR_ENGINE:-"$PWD/target/release/eng"}
python3 -B scenes/combat/make.py --draft target/spar
p=target/spar
"$eng" run "$p/scene.world" --levels "$p/game.levels" --rules "$p/rules" --inputs "$p/drill.log" \
    --ticks 620 --hashes "$p/states" --trace "$p/events.tsv" \
    --pictures 96,180,294,405,507,553 --out "$p/pictures" --render pbr --size 1280x720
```

| Picture | Expected observation |
| --- | --- |
| 96 | The shield intercepts the advancing sword. The attacker loses the rest of the swing. |
| 180 | The long blade turns aside the thrust. |
| 294 | The overhead strike exhausts the other actor's poise at the visor. |
| 405 | The short blade meets an evading sleeve. Health stays unchanged. |
| 507 | The long blade catches a sleeve during the next cut. |
| 553 | The return cut reaches the ribs. Watch the knees, hands and withdrawal through 620. |

For a combined study, generate the [gate](../architecture/gate.json) and
include the [material responses](../../authoring/impact/README.md).

```sh
python3 -B -m authoring.architecture build scenes/architecture/gate.json target/gate
python3 -B scenes/combat/check.py --gate target/gate --full --impact --package target/exchange
p=target/exchange/source
"$eng" film "$p/scene.world" --levels "$p/game.levels" --rules "$p/rules" --inputs "$p/drill.log" \
    --ticks 620 --hashes "$p/film.hashes" --out "$p/film" --render pbr --size 1280x720
cmp "$p/film.hashes" "$p/first.hashes"
```

[check.py](check.py) also runs without options on the isolated floor and
draft maps. It checks every interaction, the continuous point against both
recorded weapon transforms, grip stability, maximum angular and linear
steps, the worst 16 by 9 frame margin, and an exact checkpoint restore.
A separate barrier admits five stone strikes and zero wounds. Two input
branches agree through picture 67 then respond to different commands on 68.
The package option verifies a relocated native build in another process.

## Controls and composition

- `make.py --live NEW` lets player one drive the harness. W and S approach
  and retreat. A and D circle the opponent. J cuts and can chain a return.
  K chops, L thrusts, U holds guard, I parries and Space evades. Use a named
  input log or `eng play` with the generated `play.keys`. The opponent follows
  the same short schedule used for measurement.
- `--wall` puts a thin fixed stone barrier between the actors.
- `--draft` keeps the meshes and uses 64-pixel atlas tiles. Full density uses
  512-pixel tiles. `--no-ao` omits the glTF occlusion binding for older readers.
- `--fragment` writes `combat.fragment`, `combat/`, `rules/` and an empty input
  log. Include the fragment before `world.complete`. Preserve the directory
  names for art. Reserve IDs 100–117 and 200–217. Use a clear floor near the
  origin at Y = 0. The optional wall uses 298. In a combined rule call
  `const result = sparring(w)` once. `sparringView(result.actors)` is an
  optional review camera. Supply a custom control callback and collision
  options as the second and third arguments to `sparring`.
- `--fragment --impact` adds particle preparation, generated WAV assets under
  `impacts/`, the event bridge and sound definitions. Call
  `sparringEffects(w, result)` once after the step. Other hosts can consume
  the same contacts with their own effects.

[forms.py](forms.py) writes static glTF and two independent weighted skins per
figure. [suit.py](suit.py) cuts the panels, armour, articulated gloves, helmet
and equipment. [maps.mjs](maps.mjs) generates the colour, tangent normal and
packed occlusion, roughness and metallic atlases. These original assets use
standard-library tools. The gesture tests use the same local TypeScript API
on simpler geometry. The [decision](../../docs/decisions/0238-motion-and-combat.md)
records the measured scope.
