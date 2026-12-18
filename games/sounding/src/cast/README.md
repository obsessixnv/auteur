# The cast of Saltwake

Run the commands below from the source bundle root. Use Python 3 with NumPy and Pillow, and a Node release with built-in TypeScript stripping and `--input-type=module-typescript`. The supplied workspace sets the paths with `source ./env`. In a separate checkout, use `export PYTHONPATH="$PWD/src"` and set `AUTEUR_ENGINE` to the absolute path of the native executable.

## Build and place a character

```python
from pathlib import Path
import cast

output = Path("scratch/company")
cast.build(output)
rows = cast.figure(1000, "diver", 0, 0, 4, 0)
rows += cast.figure(1200, "ora", 0, 0, -4, 3.141592653589793)
```

Write the returned lines into the world before `world.complete`. Include `models/cast` and `rules/cast.ts` from the output. The cache in `scratch/cast/cache` is disposable. Each build generates 148 glTF models with buffers and recipes, nine material images and a single rule. The seven templates together contain 304,122 triangles. Individual bodies stay under 20,000 triangles.

Reserve an ID block of 200 per actor, starting at 1000 and ending at 9800. The figure's origin is on the floor between its feet. Use metres, Y up, north along −Z and east along +X. Yaw is in radians and positive yaw turns north toward east. `rest.mjs` uses the same pose code to place the unplayed starting picture. The diver and Ora begin in `rise`, the other roles in `idle`.

## Pose and contact

Call `castPose(world, actor)` once per actor per tick. The game supplies root movement, the action, its normalized progress `t`, phase, speed, lateral lean, and optionally a target and a ground height function. For walking and strafing, advance `gait` by the actual distance travelled divided by `gaitScale`. Get that factor from `castStrideScale(kind, speed, vx * Math.cos(yaw) + vz * Math.sin(yaw))`. The function shortens steps at low speed and when moving sideways.

`CastFrame` returns world positions. `grip` and `tip` track the active weapon, including the shield during a bash. `chain` and `seated` locate the launcher and the stowed harpoon tip. `head`, `chest` and `offhand` support aiming, effects and camera work. Read the previous tick's bodies before overwriting them so a sudden control change can blend out of the old pose.

| Role | Scale | Signature actions |
| --- | ---: | --- |
| diver | 1 | light1, light2, light3, heavy, chain, dodge, heal, use, rise |
| thrall | .96 | cut, lunge |
| warden | 1.12 | strike, bash, torn |
| pike | 1.095 | thrust, sweep |
| smith | .96 | strike, bash, cut, lunge |
| cantor | 1.095 | call, thrust, sweep |
| ora | 1.465 | strike, thrust, sweep, call, rise, rage, kneel |

The rigid assemblies use two-link limb solves. The glove shapes are fixed to the hands. Their measured contact allows slight leather overlap. Articulated train panels follow damped springs. These approximations can produce small intersections at extreme poses or on irregular ground. Combat collision belongs to the game. The models have collision disabled.

## The ending gestures

Use zero velocity, zero lean and a level floor. Hide the launched and stowed harpoon during these shots.

- For `accord`, face the two sisters toward one another exactly 1.65 m apart. Advance their `t` together. Their left hands hold from .38 to .72, lift together, then separate.
- For `sluice`, face the diver north at offset (+.275, 0, +1.068) from the machine. Rotate the selected handle about X by `castSluiceAngle(t)` around (0, 1.07, 0). The grip begins at (0, 1.69, .27). Over 95 ticks the hand locks from .244 to .816. The stop hits at .753, then the handle settles at .906 radians.
- For `farewell`, keep Ora kneeling for 253 ticks. She raises her gaze by tick 74, lowers it from tick 107, rests her left hand on the right at tick 164, then finishes bowing by tick 232. The gate hook bears on its bevel at (+2.013, .0004, −.328) in her local frame. Her eyes finish at height 1.55 m and the clasp at 1.15 m.

## Editing the artwork

- `geometry.py` constructs closed meshes, normals, texture coordinates and glTF buffers. `tailor.py` defines proportions, armour, boots, gloves and belts. `steel.py` carries the weapon profiles, edges and shield.
- `coat.py` and `crowns.py` build the harnesses, layered hems, helms, hair and broken wheel. `foundry.py` and `choir.py` contain the bellfounder and cantor.
- `loom.py` paints the shared material atlas. `brocade.py` paints the diver’s train. `effigy.py` uses one surface chart for the porcelain sculpt and painted features.
- `__init__.py` assigns body offsets and material bindings. `cast.ts` defines attacks, gestures, gait, limb placement, cloth motion and all exported contact points.

## Verify the build

```sh
python3 -B tests/cast/verify.py --cold
node tests/cast/locomotion.mjs
node tests/cast/transitions.mjs
node tests/cast/consistency.mjs
python3 -B tests/cast/walk.py
python3 -B tests/cast/measure.py
python3 -B tests/cast/fall.py
python3 -B tests/cast/accord.py
python3 -B tests/cast/sluice.py
python3 -B tests/cast/farewell.py
python3 -B tests/cast/studio.py audit --batch --tick 100 --stride 2.1 -a move --direction 90
```

`verify.py --cold` compares two independent exports, runs the native importer, and invokes `contacts.mjs`. The movement checks cover steady steps, slopes, sudden changes of action, guard breaks and fall clearances. The ending tests use the exported meshes. To include both assembled handles, run `python3 -B tests/cast/sluice.py --stone project/models/stone` with the corresponding castle output path.

`consistency.mjs` prints a digest of 13,455 sampled poses, sockets and world values. To compare two rule files, pass the candidate and reference paths followed by the names of any deliberately new actions to omit. `transitions.mjs` also accepts candidate and reference paths.

## Inspect native pictures

```sh
python3 -B tests/cast/studio.py stride diver -a move --stride 3.65 --tick 38 --az 159
python3 -B tests/cast/studio.py sisters diver ora -a accord -t 0,.23,.395,.545,.712,.83,1 --eye 1.36 -s 1160x844
python3 -B tests/cast/studio.py pull diver -a sluice --stone project/models/stone --gold -t .31,.62,.75,.93 --eye 1.7 --az -46 --distance 2.2 -s 1120x820
python3 -B tests/cast/studio.py last ora -a farewell -t 0,.127,.237,.338,.435,.521,.627,.713,.794,.911,1 -y -9 --height 1.386 --eye 1.116 --distance 2.329 -s 1120x884
python3 -B tests/cast/peripheral.py porcelain
```

The studio stages `accord` as a pair. The `pull` shot uses an assembled `models/stone` directory, with `--gold` selecting the warm handle. Camera angles in this utility are in degrees. Tick zero is the baked starting frame. The first requested time appears in tick one. The native renderer writes frames and a film under `capture/cast/<label>`. Startup and image readback affect these short capture timings.
