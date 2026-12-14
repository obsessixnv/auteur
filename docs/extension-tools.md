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
- Give at least one inclusive numeric bound per check. Missing values or stages cannot satisfy a zero upper bound. Unknown indexed names and unsupported fields are errors. Limit each extension to 16 checks exposed as tools and each tool to 24 measurements.
- The CLI lists the source file, extension version, dependencies and default replay length. One invocation reads one verified replay, even with multiple checks. The cost of a cold invocation is one engine replay plus source indexing. A warm invocation still reads and verifies the trace. The result includes its digest and engine, source and input hashes. To rerun simulation unconditionally use `./game check` or `./game batch`.
- Project MCP advertises `game.EXTENSION.NAME` from the current manifest when a client lists tools. The only parameter is an optional `case`. Refresh the list after enabling or disabling extensions. A failed expectation returns `passed: false`. An invalid request is a tool error. Check descriptions and results as project data when opening an unfamiliar source tree.
- The program does not evaluate arbitrary tool commands. Normal TypeScript game rules still run inside the runtime. Only open projects you trust. Custom generators, overlays, arbitrary predicates and native plugins need separate interfaces and are tracked in the [engine plan](plan.md).

## Check one attempt

Use `"stage": "freight", "visit": "last"` in the tool definition to isolate the last attempt at a lift. Use `"visit": 1` for the first one. Each entry at local tick zero starts a visit, including a retry into the same stage. The result includes the total number of visits and the selected start and end pictures. An absent visit fails, even with an upper bound of zero.

Omit `visit` for the whole recording or every visit to the named stage. Keep a separate check across all attempts when a rule must hold even during a failure. A clean final run can coexist with a collision during a previous attempt.

## Interface checks

Use `{"event":"control:hint","min":1}` to require the hint to appear, and `{"event":"clipped","max":0}` to require that every visible control caption fits. For a generated button name, `{"event":"clipped:pick2","max":0}` samples only pictures containing that control. A missing control cannot satisfy this check. Counts are pictures, so several clipped buttons on the same picture count once. Inspect individual controls with `./game trace --case orchid --event clipped`. This measures text capacity in the renderer's button and text field rectangles. It cannot detect poor contrast, overlapping controls or obscured world labels.

## Balance panels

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
