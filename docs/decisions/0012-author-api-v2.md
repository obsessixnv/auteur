# 0012: Author API v2

Status: **built**. The design was written before the code (item 2 of the director's second list); what changed while building is marked "as built". The director decided what v2 must give; how it is given is recorded here. It replaces point 3 and the rejection of shared code in decision 0007; the rest of 0007 stands. Date: 2026-12-11.

The director's decision this rests on: *"State lives in the world" does not mean "every value is a body". The world file may hold named values that are not bodies.*

## What does not change

- A rule is a function of the world, run once per tick before the tick is simulated. It keeps no state.
- All rules see the world as it was at the start of the tick. No rule sees what another asked for in the same tick.
- What rules ask for is applied as kernel edits in one transaction, and the edits are recorded in the world's history. A snapshot of a world with rules restores without running any script.
- If a rule throws, nothing is applied and the tick does not run.

## 1. What a world holds besides bodies

Three kinds of state that are not bodies. All three are in the kernel's scene, so they are in snapshots, forks and replays like everything else.

| State | In the world file | Changed by a rule with | In the state hash |
| --- | --- | --- | --- |
| **Named values**: numbers with a name | `value.turns 0` | `world.set("turns", 3)` | yes |
| **The outcome**: a word and a score, or nothing | not written; a world starts with none | `world.report("won", 12)` | yes |
| **Views**: where the world is seen from | `50.view 45`, `50.position`, `50.target` (as before) | `view.look(from, at)` | no |

- A value is a 64-bit float. A name is lower-case letters, digits and `_`. A rule can only set a value the world file declares; a name that is not there is an error, so a slip in a name does not make a new value.
- The hash covers values and the outcome **only if the world has any**. A world with none hashes as before, so the hashes of M1 do not change.
- Views are not hashed: they are how the world is looked at, and two worlds that differ only in a view simulate the same. They moved from the store's `World` into the kernel's scene so that a rule's change to a view is an edit like any other and is replayed.
- The outcome does not stop the world. Rules read `world.outcome` and decide what a finished game does. In `eng live` and over MCP, `step` and `status` print `outcome word score` once there is one, and `status` prints every value.
- As built: a change to a value in the world file reaches a running world as the edit `declare name number` (and a removed line as `undeclare name`). The edit `value name number`, which rules make, is refused for a name the world does not have.

**Text labels** are data of the world file that the renderer draws; rules do not change them:

```text
60.label Turns: {turns}
60.position 2 0.1 -1.5
60.size 0.4
```

`{name}` shows the value of that name, so a label follows the game without a command. `size` is the height of a letter in metres (0.3 if not given). A label faces the view and is hidden by a body in front of it.

As built, a body can also be given a **colour**: `10.colour 0.9 0.2 0.1` (red, green, blue, each from 0 to 1). It is data for the renderer, like a label; the kernel does not know it. A body with no colour gets one from its ID, as before. This closes the last part of count 8 of the spread report.

## 2. What a rule can read

```ts
type Shape = { readonly kind: "box"; readonly size: Vec3 } | { readonly kind: "ball"; readonly radius: number };

interface Body {
  readonly id: number;
  readonly position: Vec3; readonly rotation: Quat;
  readonly velocity: Vec3; readonly angularVelocity: Vec3;
  readonly shape: Shape;              // new
  readonly moves: boolean;            // new: false for a static body
  readonly touching: readonly number[]; // new: IDs of the bodies that touch this one, in ID order
  ...
}

interface World {
  readonly tick: number;
  readonly input: Vec3;                              // the actions x, y, z of player 1
  player(n: number): Player;                         // new: named actions per player (decision 0013)
  body(id: number): Body | undefined;
  readonly bodies: readonly Body[];
  value(name: string): number;                       // new
  touching(a: number, b: number): boolean;           // new
  view(id: number): View | undefined;                // new
  readonly outcome: Outcome | undefined;             // new
  ...
}
```

"Touch" is what the physics found in the last tick: the two bodies have a contact. Before the first tick nothing touches.

## 3. What a rule can ask for

| Command | Meaning |
| --- | --- |
| `body.push(x, y, z)` | add to the velocity (as before) |
| `body.place(x, y, z)` | put the body there; its velocity stays |
| `body.turn(x, y, z, w)` | give the body this rotation |
| `body.stop()` | set both velocities to zero; pushes of the same tick are added after |
| `world.add({ id, shape, moves, position, ... })` | add a body; the ID must be free |
| `world.remove(id)` | remove a body; refused if a joint names it |
| `world.set(name, number)` | set a named value |
| `view.look(from, at)` | move a view |
| `world.report(result, score?)` | state the outcome |

**Order.** The commands of a tick are applied at the tick boundary, after the last rule, in this fixed order: remove, add, place and turn, stop, push, set, look, report. Inside one kind they are applied in the order they were made, and rules run in the order of their names. So the result does not depend on which file a rule is in, and when two rules set one value the later name wins.

As built: a body added in a tick is given its velocity in `add`; a `push` on it in the same tick is refused with a message that says so, because a rule cannot see a body before it is there. A command on a body that is removed in the same tick is dropped.

**All or none.** If any command is not valid (an unknown value name, an ID in use, a number that is not finite) the whole tick's commands are refused, the tick does not run and the error names the rule's command.

## 4. Sharing code

Rule files stay plain scripts in one scope: a constant or a function at the top of one file is seen by all files of the same directory. That was already so. New: a file can take in a file from **outside** its directory with TypeScript's own reference line:

```ts
/// <reference path="../../shared/arrive.ts" />
```

The host follows these lines, each file once, and loads a referenced file before the file that names it. Two games can then share one file. Two files with the same name are refused, since compiler messages name files by name.

ES modules stay rejected (decision 0007): they need a module loader in the runtime, and they would give each file a scope of its own, which is state a reload has to think about.

## 5. How it is built

- **Kernel.** `Scene` gains `values`, `views` and `outcome`; `Edit` gains `Value`, `Declare`, `View` and `Outcome`. `Kernel::touching()` lists the pairs of bodies with a contact, from Avian's contact graph, in ID order.
- **Script host.** One call per tick, as before. To the script: the body array (now with kind, shape and size) and a text of lines for values, contacts, views and the outcome. From the script: a text of command lines. The host parses them, sorts them by kind and applies them as edits.
- **Store.** `value.NAME`, `N.label` and `N.colour` lines. Labels and colours are not sent to the kernel.
- **Renderer.** Draws labels with a small built-in set of letter shapes (5 by 7 dots). No font file and no text library, since none is approved.

Numbers cross between Rust and the script as text in the shortest form that reads back to the same bits, so nothing is rounded on the way.

## Rejected

- **Every value as a body** (v1). It worked and cost a body, a rail and a controller per number; the director ended it.
- **Rule state kept by the host between ticks** (a `state` object handed back to the rule). It would be state outside the world: not in the hash, lost on restore.
- **Commands applied as each rule runs**, so that later rules see earlier ones' work. The result would depend on rule names in ways an author has to reason about every tick.
- **JSON between host and script.** It needs a JSON reader in Rust; `serde_json` is not an approved dependency. Lines of words and numbers are enough.
- **A rule sets label text.** A label that shows a value needs no command, and text set by a command would be a fourth kind of state.
- **A view that follows a body by a line in the world file** (`50.follow 10`). Simple, but the director asked that a rule can move the view, and a rule can do more than follow.

## Limits

- Values are numbers. No text values, no lists.
- A rule that removes a body an intent names leaves that intent with nothing to measure; its judge then says `no evidence`.
- The world file is still the authored state: a later change to the file is applied as the difference between the file's old and new text. A body that rules added is not in the file, and a file that adds a body with the same ID is refused.
- Labels are capital letters, digits and a few signs; small letters are drawn as capitals.
- Contacts are those of the tick before. A rule sees that two bodies touch one tick after they first do.

## Found while building

- **A body that is placed before the first tick of a world was not placed.** Avian takes a body's position from its transform until the first step has run, so an edit of the position alone was lost at tick 0, and at the first tick after an epoch, a fork or a restore. The kernel now gives the transform the same place and turn. Test: `a_body_that_is_placed_is_there_whenever_it_is_placed` (`crates/kernel/tests/edit.rs`). This fault was in M2 as well: a changed position in a world file, synced before the first step, did nothing.
- **A cold fork is a new timeline** (decision 0002), also for values: two forks of one world agree with each other, not with the world they came from. The tests say so.

## Tests

| What | Where |
| --- | --- |
| Values, views, outcome: text, edits, hash, snapshot, fork | `crates/kernel/tests/values.rs` |
| What rules read and ask for, the fixed order, replay and restore with values, shared files | `crates/script/tests/rules.rs` (from "The author API, version 2") |
| Values, labels, colours and players in the world file and its diff | `crates/store/tests/store.rs` |
| Labels and colours in a picture | `crates/render/tests/render.rs` |
| The four games | `crates/cli/tests/spread.rs` |
