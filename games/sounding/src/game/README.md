# The Last Sounding · authoring guide

The generated `project/` opens directly in Auteur. The native Linux release
contains `game`, `data/` and `PLAY.md`. Run the executable in a writable folder.
A fresh path such as `./game --progress tide-two.save` starts a separate visit.
The packaged game works offline without the art tools or authoring program.

## Files to keep

* `src/game/` contains the production rules, timings, roster, progress fields,
  player guide, text, key table, recorded inputs and scene assembler.
* `src/castle/` produces architecture, materials and shared geometry for floors,
  interactions, doors, collision, sightlines and weapon tests.
* `src/cast/` makes the figures and the animation rule. Each posed weapon has
  endpoints in world space. Damage uses a sweep between the last two poses.
* `src/score/` makes the music, ambience and one-shots. `src/folio/` makes the
  HUD atlas and reads `src/game/text.json`.
* `tests/game/` contains the instrumented controller, isolated fixtures, native
  save check, and diagnostic scripts. The optional draft uses
  `tests/game/actors/standin.ts`.
* Keep the generated editable project including all files under models, sounds,
  rules and takes for immediate use. Exclude local history under `.auteur/`,
  private saves and working files. The generated editor project also serves as
  the empty template shell for subsequent builds.

## Build from source

Use a Linux checkout and a matching Auteur CLI and native engine. The authoring
machine used Python 3.14.7, NumPy 2.5.3, Pillow 13.0.0, Node 26.8.2 and Noto
Serif and Sans fonts. Set `SOUNDING_TYPE` to the directory of TTF files if
they are outside `/usr/share/fonts/noto`. The neutral poses use Node's native
TypeScript reader. Full asset regeneration can differ with font or library
versions. Keep the assembled project for exact replay.

Run the following from the root of the game sources. Supply absolute paths to
the matching CLI, native engine and TypeScript compiler. In the experiment
workspace `source env` supplies these variables.

```sh
export AUTEUR=/absolute/path/to/auteur
export AUTEUR_ENGINE=/absolute/path/to/eng
export ENG_TSC=/absolute/path/to/tsc
export PYTHONPATH="$PWD/src${PYTHONPATH:+:$PYTHONPATH}"
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1
mkdir -p scratch/game
if [ ! -d project ]; then
  "$AUTEUR" new --template empty project
fi
python3 -B src/game/build.py --rebuild all --tag local
```

This rewrites the generated project from source. Keep direct edits in a
separate copy or port them to `src/` first. Use a fresh release tag for every
package. The example creates `exports/local/linux/` at 1280 × 720, PBR.
The build stages prepared assets under `scratch/{castle,cast,audio,hud}/`.
With those assets already present, omit `--rebuild all` for rule changes, or
use `--rebuild hud` for text. For an isolated editable copy using all prepared
assets, pass `--draft --include cast hud audio` with no tag. This writes
`scratch/game/logic/`. Plain `--draft` is a diagnostic configuration using
simplified actors, a blank HUD and silence.

## Verify the playable work

Run these commands after assembly. Adjust the release tag if needed.

```sh
(cd project && ./game inspect --view brief)
(cd project && ./game batch --jobs 3)
(cd project && ./game verify-build ../exports/local/linux/game --jobs 2 --resume-all --resume-cases seal,open,defeat,rematch)
node tests/game/mechanics.mjs project
node tests/game/foundry.mjs project
node tests/game/bridge.mjs project
node tests/game/register.mjs project
node tests/game/vows.mjs project
node tests/game/epilogue.mjs project
node tests/game/camera.mjs project scratch/game/camera.json
node tests/game/continuity.mjs project
node tests/game/audit.mjs project open scratch/game/open.json
node tests/game/audit.mjs project seal scratch/game/seal.json
```

`open` and `seal` play both outcomes including all scenes. `seal` goes
through the shortcut in both directions. `rematch` loses and retries the
tower fight. `defeat` loses on the strand, returns and defeats the first
guard. `helm` feeds the bound gamepad actions, including analog sticks and
triggers, through the input log. Physical device behavior needs separate
testing. `rail` checks the guide and a solid obstacle. `wake` and `smoke`
exercise the opening.

The Node audits and mechanics tests run on a local rule mirror.
Camera checks cover projected positions and the authored collision shapes,
not all rendered triangles. Isolated tests set up contrived poses. Only
the native engine and independent package verification establish replay.
The full recordings are efficient automated routes, separate from first-visit
measurements. Use `./game playtime --case open --phases mode:0=scene,1=play,2=falling,3=guide,4=choice,5=retry,6=end`
in the project to see the breakdown. One simulated second is 60 ticks.

## Refresh recorded visits after gameplay edits

Choose a fresh prefix in a writable folder. The controller reads the current
game state, including hidden timing fields, and emits ordinary key and mouse
actions. It never writes game state. The resulting logs can be inspected
without replacing the bundled inputs.

```sh
mkdir -p scratch/game
for name in open seal; do
  node tests/game/route.mjs project scratch/game/check-$name "$name" trace film quiet
done
for name in rematch defeat; do
  node tests/game/route.mjs project scratch/game/check-$name "$name" trace quiet
done
```

To install the newly tested takes into source, run
`python3 -B tests/game/install.py scratch/game/check`, reassemble, and rerun
native verification. The installer checks the ending scores, both deaths,
the rematch, shortcut traversal, tactical actions and 36,000-tick ceiling.
A route controller may need updating if geometry, timings or inputs change.

For a separate native process restart test, find the yard `rest` event
whose value is 1 in the open route's events TSV. Use the picture number from
that row. High Water and Undertow both reach it at 3816.

```sh
python3 -B tests/game/lantern.py exports/local/linux/game project scratch/game/lantern.json --at 3816
```

The check earns a save, exits, relaunches the package and compares the new
states against an uninterrupted recording. Choose a new report path per run.
