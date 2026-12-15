# 0007: How rules in TypeScript run in the world

Status: decided for M3 (the runtime itself is decision 0006, open). Date: 2026-12-09. **Revisited on 2026-12-11 by [0012](0012-author-api-v2.md)**: rules now return commands of nine kinds, not only pushes (point 3), and rule files can share code through reference lines. Rules still keep no state, and ES modules are still rejected.

## The design

1. **A rule is a function of the world.** `rule("name", (world) => { ... })`. It runs once per tick, before the tick is simulated. It reads the world as it was at the start of the tick and asks for changes. The author API is `crates/script/api/engine.d.ts`; no Bevy type is in it.
2. **A rule keeps no state.** Invariant 2 says runtime state is the world and nothing else. So a rule file can be replaced at any tick and there is nothing to carry over: the host throws the script context away and makes a new one. That is why a reload is 1 ms and needs no migration.
3. **What rules ask for becomes edits.** `body.push(x, y, z)` is collected, and after the last rule the host applies all of it as one `Kernel::apply` transaction (decision 0005). Edits are recorded in the world's history, so **a snapshot of a world with rules restores without running any script**, and the kernel knows nothing about scripts. If a rule throws, nothing is applied and the tick does not run.
4. **Rules run in the order of their names**, and all of them see the same world. A rule does not see what an earlier rule asked for in the same tick. So the result does not depend on which file a rule is in.
5. **One call into the script engine per tick.** The host passes the state of all bodies as one array of numbers and gets all commands back as one array. Everything else (`world.body`, `Body`, `push`) is JavaScript in `crates/script/src/prelude.js`, the same file for every runtime. A runtime is 100 lines behind a two-function trait, which is what makes the choice in decision 0006 cheap to change.
6. **No clock and no chance.** The prelude removes `Date` and makes `Math.random` throw. A rule gets the tick number instead.
7. **TypeScript 7 checks and compiles the files.** The host runs the `tsc` program that `npm install` puts in `node_modules` (version pinned in `package-lock.json`), with `--strict --noEmitOnError`. Any type error rejects the whole set and the rules that were running stay. The engine process does not need Node: it starts the native `tsc` directly.
8. **Rule files are read at command boundaries**, like the world file (decision 0005): `eng live` compares the files with what it loaded before each `step` and on `sync`.

## Checked

- A drive rule in TypeScript gives the M1 world bit for bit for 600 ticks, on both runtimes, with the kernel's own `driven` scale set to 0 (`a_typescript_rule_matches_the_kernels_own_bit_for_bit`). The rule uses `Math.fround` to stay in 32-bit floats.
- A snapshot taken in a world with rules restores to the same world and goes on equal (`both_engines_give_the_same_world_and_snapshots_carry_the_rules_work`).

## Rejected

- **Re-running the rules on replay** instead of recording their effects. The snapshot would have to name the rule files as they were at each tick, restore would need the script runtime and the compiler, and every rule would have to be deterministic for a restore to be right at all. Recording costs one line in the snapshot per body that rules change per tick.
- **One host call per value read.** More binding code per runtime and slower on QuickJS, for no gain at this size. If worlds grow to thousands of bodies, the array can be filled only with the bodies a rule asks for.
- **ES modules for rule files.** Needs a module loader in each runtime. Rule files are plain scripts that share one scope; the type check reports a name declared in two files.

## Known limits

- The host cannot stop a rule from keeping state in a variable outside the function. It is lost at every reload and after a restore, which will show up as a difference; a later check could load the rules twice and compare.
- A rule that never returns hangs the tick. Invariant 7 asks for a budget on every check; a budget for rules needs the runtime's help and is compared in decision 0006.
- The only command is `push`. More are added when a test needs them.
- Intents (section 5: "a stated constraint such as hands hold the handles, stored as data") are not built. No M3 test asks for them; M4's first judges are the natural place, since a judge is what reads an intent.
- The kernel's M1 `driven` value does the same job as a rule now. It stays until the M1 scene is converted (decision 0004).

## Release private compiler output

Provisional, chosen unattended. A fresh game process can compile the same rules thousands of times during a search. CLI and MCP sessions use a private temporary directory for each compile, including a proposed reload. Create that directory exclusively. If a previous process left one behind, choose a new serial number. Release the copies and generated JavaScript when the check and load return, including after an error. Keep source and running rules available for change detection. Callers explicitly requesting compiler output at their own path retain the previous behavior. Killing the process can still leave temporary files.
