# 0139 · A flight game and a browser comparison

Provisional, chosen unattended. Human review is open.

[Rift Courier](https://github.com/obsessixnv/auteur/blob/9cb816ff79d40639304e5190bb462dd814d4ee7c/games/rift/README.md) tests how much one broad brief can produce using the public empty template. The agent chose the genre, wrote and revised the game, generated art, inspected frames and tested the package across multiple iterations. No runtime changes were needed.

## Test boundaries

* Use the same ship, course, fixed 60 Hz flight function and keyboard recordings in both runtimes. Supply the browser with generated geometry and colour textures and implement a small WebGL renderer directly. This isolates what is portable after authoring. A separate blind build with equal budgets remains an open experiment.
* Put the flight state in world values. Draw the ship and obstacles with scripted poses. The rules check a swept depth interval and lateral or vertical clearance. The rescue collar uses an ellipse at its centre plane. Descending bridges settle before the collision interval. Tiny anchor shapes carry the meshes. This leaves physical contact response, mesh collision and large dynamic-body counts untested.
* Compare exact replay states in the relocated native build. Check the browser at the outcome level. Test a half-second held retry in addition to the single tick press. Check the package with real window events because a recording can miss key repetition.
* Budget 16.67 ms for the 95th percentile of sampled rendering at 1080p on the reference RTX 3060. Profile the same sequence at higher resolutions to find where the budget breaks. Timing is local evidence and is unsuitable for a cross-machine CI assertion.

## What to improve in Auteur

The comparison renderer could reuse almost all the visible assets. The useful difference was the cost of checking changes. Auteur already knows how to replay the flight, compare a relocated binary against editable source, export sound with frames and hand control back at a recorded moment. The browser needed custom instrumentation even to read a final state.

The next visual work should tackle readable unlit cockpit text, emissive materials and level-specific lighting and fog. Cockpit digits currently use separate mesh instances, a heavy workaround for changing text. The water highlights are baked. The automated pilot cannot judge scale, the cost of missing a rescue or the feel of steering. A director playtest should precede further tuning.
