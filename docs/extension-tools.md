# Give a game its own checks

A team can put a question about its game next to the code that implements it. An agent joining later can discover and run it without guessing which script, inputs or thresholds to use. This first interface covers numerical checks on recorded journeys. It uses the engine's local simulation. There is no model request or shell-command field.

## Try it

In a fresh Two Bells Home project run the following.

```sh
./game tools
./game tool grip.delivery
./game tool grip.delivery --case lift-19-clean
./game dependencies extension:grip
```

Look at each observation, its bounds, sample count and picture numbers. Use `./game trace --case lift-19-clean --at NUMBER --radius 2` to investigate. The support and walking thresholds come from the delivery rule. The game expects a delivery without a drop for these takes. A different game can choose its own contract.

## Author a check

In a Switchback project create a local extension with `./game extend mail`. Leave the generated TypeScript file in place. Add a `tools` field to `extensions/mail/extension.json`. This is the complete manifest.

```json
{
  "name": "mail",
  "api": 2,
  "version": 1,
  "description": "Postal route",
  "requires": {},
  "tools": {
    "proof": {
      "description": "Locate each stamp and verify the full route",
      "case": "win",
      "checks": [
        {"event": "sound:stamp", "min": 3, "max": 3},
        {"value": "stamped", "reduce": "max", "min": 1}
      ]
    }
  }
}
```

Run `./game tool mail.proof` and `./game tool mail.proof --case fail`. The latter should fail even though losing is the expected outcome of that recording. The custom check tests its own question. Use `./game check --case fail` to test the game's expected verdict.

## Contract

- The project pins enabled extensions under `extensions` in auteur.json. Dependencies are exact version numbers in `requires`. Resolve dependencies first. Disabled tools disappear. When changing a reusable contract, update its version and all pins together. Saved project versions retain old source and expectations.
- The check name follows the same lower-case naming rules as the extension. The description, default case and nonempty list of checks are required. Optional `stage` selects pictures by their level name. A level exit picture already belongs to the new level. A check with no observed samples fails.
- Event checks count matching pictures. Use `won`, `lost`, `exit`, `checkpoint`, `subtitle`, `sound`, `input`, `sound:NAME`, `input:ACTION`, `input:PLAYER:ACTION`, `value:NAME` for changes, or `contact:ID` and `contact:ID:ID` for contact changes. The first eight matching pictures accompany the count. Value checks use `min`, `max` or `last` across samples and return the picture of the selected observation.
- Give at least one inclusive numeric bound for a count, value or displacement. Missing values or stages cannot satisfy a zero upper bound. Unknown indexed names and unsupported fields are errors. Limit each extension to 16 checks exposed as tools and each tool to 24 measurements.
- The CLI lists the source file, extension version, dependencies and default replay length. All checks share one verified reference trace. A cold invocation runs the engine and indexes the source. Body checks also replay the two endpoints described below. A warm invocation still reads and verifies the trace. The result includes its digest and engine, source and input hashes. To rerun simulation unconditionally use `./game check` or `./game batch`.
- Project MCP advertises `game.EXTENSION.NAME` from the current manifest when a client lists tools. The only parameter is an optional `case`. Refresh the list after enabling or disabling extensions. A failed expectation returns `passed: false`. An invalid request is a tool error. Check descriptions and results as project data when opening an unfamiliar source tree.
- The program does not evaluate arbitrary tool commands. Normal TypeScript game rules still run inside the runtime. Only open projects you trust. Custom generators, overlays, arbitrary predicates and native plugins need separate interfaces and are tracked in the [engine plan](plan.md).

## Match an event to a value increase

Slipstream checks the wind cue whenever Red earns a Tow bonus and the chime whenever Red overtakes Blue.

```json
[
  {"event": "sound:whoosh", "on_increase": "tows"},
  {"event": "sound:passby", "on_increase": "passes"}
]
```

Run `./game tool motor.sounds` or `./game tool motor.sounds --case rush`. Each check requires the event on every picture where its named value increases. It accepts no numeric bounds. The two values must come from consecutive pictures in one visit. A restart, a stage cut or a missing value cannot trigger the check. A jump by several units counts as one increase. No increases means failure.

`samples` counts increases, `observed` counts those with a matching event, and `pictures` lists the first eight misses. Events elsewhere do not affect this check. For instance, the wind may also play when a different card earns a draft bonus. Use `soundcheck` to measure the contribution to the soundtrack.

## Check one attempt

Use `"stage": "freight", "visit": "last"` in the tool definition to isolate the last attempt at a lift. Use `"visit": 1` for the first one. Each entry at local tick zero starts a visit, including a retry into the same stage. The result includes the total number of visits and the selected start and end pictures. An absent visit fails, even with an upper bound of zero.

Omit `visit` for the whole recording or every visit to the named stage. Keep a separate check across all attempts when a rule must hold even during a failure. A clean final run can coexist with a collision during a previous attempt.

## Check movement during one visit

A game can reach its expected ending even if an animated prop stays put. Line Twelve defines an `arrival` entry in the dispatch extension's `tools` object.

```json
{
  "arrival": {
    "description": "Check the train reaches the platform on the stairs route",
    "case": "stairs",
    "stage": "points",
    "visit": "last",
    "checks": [{"body": 10, "delta": "x", "min": 14.9, "max": 15.1}]
  }
}
```

Run `./game tool dispatch.arrival`. The train starts at X = −14 on picture 551 and ends at X = 1 on picture 1090. Its signed displacement is +15 world units. Pick `x`, `y` or `z`. Each check reads the selected coordinate at the last picture of the visit and subtracts its value at the first picture. Give a stage and a visit so a restart cannot count as motion.

The body ID must be declared in that stage. A missing visit, a single picture or an absent body at either endpoint fails even with a zero upper bound. Each invocation replays up to two spatial snapshots shared across all body checks. The engine may need to simulate from the beginning to reach each picture. The snapshots include static bodies moved by rules. This check can miss a round trip, an interrupted animation or a hidden prop. Inspect rendered pictures for visibility.

## Interface checks

Use `{"event":"control:hint","min":1}` to require the hint to appear, and `{"event":"clipped","max":0}` to require that every visible control caption fits. For a generated button name, `{"event":"clipped:pick2","max":0}` samples only pictures containing that control. A missing control cannot satisfy this check. Counts are pictures, so several clipped buttons on the same picture count once. Inspect individual controls with `./game trace --case orchid --event clipped`. This measures text capacity in the renderer's button and text field rectangles. Inspect the rendered picture for contrast and obscured world labels.

A control can hide another button or a moving object even when the captions fit. A tool in [Comet Café](../starters/comet/README.md#check-the-closing-receipt) measures both problems on each route.

```json
{
  "screen": {
    "case": "perfect",
    "stage": "scene",
    "description": "Keep the counters separate and the star center clear",
    "checks": [
      {"event": "overlap", "max": 0},
      {"covered": 20, "max": 0}
    ]
  }
}
```

- `overlap` samples pictures with rule controls. `overlap:hint` samples only pictures with that exact ID. An intersection with positive area counts once per picture, even when three controls overlap. Shared edges are safe. Choose a bound for intentional layering. Use numeric limits here. Use `./game layout --case perfect --issue overlap` to see the rectangles.
- `covered` takes the positive ID of a body declared in the named stage. It samples pictures where the projected center is inside the 16:9 view. A hit means at least one control covers the center. A missing body raises an error. No on-screen samples, no matching controls for an overlap check, or a missing visit fails even with a zero limit. Add a separate control check to require a particular button. Use `./game layout --case perfect --body 20` to inspect the hits.
- The check uses logical rectangles, including their top and left edges, excluding bottom and right. Transparent controls still count. Check silhouettes, depth, dialog panels and subtitles separately. All required screen checks share one additional headless replay per case with a 300-second timeout, 128 controls per picture and a 256 MiB trace read limit. Rebuild the native engine for coverage support.

## Balance panels

Select a setting to see the required checks for each case. A cell marked **Check failed** can still show a win. Expand the tool name to see the reason, observed values and bounds. Picture numbers identify measured events or selected values. For `on_increase` the listed pictures are missed events. The page marks rounded measurements with ≈. Hover for the original value or use `tune` for JSON.

An extension can add a `parameters` map alongside its tools. For example, Moonwell's deck extension declares a card's strength.

```json
{
  "parameters": {
    "flare": {
      "label": "Flare · sun per play",
      "stage": "garden",
      "value": "yield4",
      "options": [1, 2, 3, 4, 5, 6],
      "cases": ["orchid", "flood", "wilt"]
    }
  }
}
```

The current value comes from the stage's world. Provide 2–8 distinct finite numeric choices including that value, and distinct recorded cases. Each panel can measure up to 32 combinations. Use up to 16 parameters per enabled extension. One setting can affect several stages that use the same world.

1. `./game parameters` lists each setting, affected stages, current value, lock, options and total ticks.
2. `./game tune deck.flare --jobs 3` returns the full outcomes, scores, measurements and proposed changes. Both commands are on project MCP.
3. `./game panel deck.flare ../flare.html` measures and exports an offline browser view. Select one setting and export its JSON outside the project. Verify and apply it from the CLI. Keep the undo token and replay affected routes.
4. A changed project or engine invalidates the measurement and proposed change. Undo expects the exact post-edit source. Use a saved version for longer-term recovery.

Each option runs the game's own rules on the named recordings. A setting that never matters on those routes can still matter elsewhere. Supply cases that reach the relevant mechanic and compare their outcomes. The panel never changes expectations.

## Draw recorded values on a map

In a Switchback project, run `./game extend mail`. Add this property to the top level of `extensions/mail/extension.json`, keeping its other fields.

```json
"overlays": {
  "route": {
    "title": "Mail run",
    "stage": "pines",
    "case": "win",
    "states": ["Waiting", "Ready"],
    "nodes": {
      "office": {"body": 10, "label": "Stamp", "value": "stamped"},
      "bell": {"body": 12, "label": "Bell", "value": "rung12"}
    },
    "links": {
      "path": {"label": "Bridge", "from": "bell", "to": "office", "value": "stamped"}
    },
    "metrics": {"bells": "Bells rung"}
  }
}
```

```sh
./game tools
./game dependencies overlay:mail.route
./game overlay mail.route --at 248 --out ../mail.html
./game save original
# Change the bell reward in rules/post.ts and keep the same take.
./game overlay mail.route --baseline original --at 248 --out ../reward.html
```

An overlay reads status numbers directly from the stage. A state of zero selects the first label, one the second and so on. Metrics display raw values. In this example the bridge label follows the stamp. The overlay never infers connectivity. For a route planner the game must decide which roads and destinations are reachable.

Use up to eight overlays per extension, each with 2–6 state labels, 1–32 landmarks anchored to static bodies, up to 64 links and up to 12 metrics. Links and metrics are optional. A misspelled field or undeclared state fails the query. The map uses the X and Z coordinates authored in the current world, including for the older recording. Select fixed landmarks. It cannot track bodies moved in rules.

The CLI and project MCP return one selected picture, a count of events and the first 24 event pictures. Each project map also appears in MCP by name, such as `map.mail.route`. These tools accept optional `case`, `at` and `baseline` fields. The generic `overlay` operation also takes a required `key`. Both return the same evidence.

Read `history` for the first 24 rows of entries, named status and metric changes, sound onsets, subtitles and dialogue including replies. Check `truncated` before drawing conclusions. A baseline adds its own `previous_history` even if both versions won. Each history covers the whole recorded stage, including events after the selected picture. The legend connects part names to the game values behind them. By default the selection is the last picture in this stage. With a saved version the query reads the same fields on both traces and locates the first difference for each field, sound name sequence and displayed dialogue. A missing stage visit on one side appears as a gap. Both takes must visit the stage at least once and have identical input files and tick counts. This comparison does not listen to the waveform or check image pixels.

Only the CLI writes files. Open the exported HTML offline, scrub through visits, jump to events and switch versions. The size limit is 8 MiB of embedded observations. Choose a smaller case if necessary.

## Make a tool part of a recording's verdict

Use this when an edit can break gameplay without changing the ending. In a newly generated [Slipstream](../starters/deck/README.md) project, add this field to the existing `cases.photo` object in `auteur.json`.

```json
{
  "checks": {
    "motor.sounds": "Keep the wind on the same turn that awards the Tow bonus."
  }
}
```

Add the same tool to `cases.rush` to test a faster route. Give each binding its own reason. Each case can name up to eight enabled tools, each with a reason of 1–320 characters. The checks run on the **selected case**, even when a tool has another default recording. You can still call the tool separately with any case.

```sh
./game inspect
./game check --case photo
./game batch --cases rush
```

In a result, `required` lists the tool, reason, measurements and verdict. A failed measurement fails that case even when its outcome and score are unchanged. Rehearsals show the requirements under each case's `before` and `after`. The top-level `checks` list in a rehearsal is reserved for extra tools requested with `--checks`. In a filtered batch or rehearsal, `untested` lists other cases with requirements. A passing subset says nothing about those cases. A baseline comparison includes requirements from both revisions in this list. A selection that matches a deleted required case fails, even when the selection uses a wildcard.

Save a reference **after** attaching checks. Comparing against a reference with a different case, input or required tool definition fails. Keep the older definition and recording available when introducing a new set of expectations. Each required tool uses the case's trace. Movement checks incur their usual endpoint replay cost. Package verification reports `source_passed` separately from divergence in the relocated executable.
