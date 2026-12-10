# M3 report: game layer

Date: 2026-12-10.

## Pass test

> A one-line rule change in TypeScript is running within one second of saving.

**Pass, on both candidate runtimes.** The test is `crates/cli/tests/m3.rs`; `cargo test` runs it. It needs `npm install` once, for TypeScript 7.

| Check | V8 | QuickJS | Tolerance or budget |
| --- | --- | --- | --- |
| From saving the rule file to the new rule running: type check, compile, load, one tick | 65 ms (CI: 32 to 144 ms) | 59 ms (CI: 36 to 66 ms) | Budget 1 s |
| The new rule runs in the very next tick, same process | Pass | Pass | Hash at tick 101 differs from the unchanged run |
| A rule file with a type error is rejected and the old rules go on | Pass | Pass | Hash at tick 600 equals the unchanged run |
| A world restored from a snapshot goes on with the rules to the same end | Pass | Pass | Bit-identical hash at tick 600 |
| Two runs with rules are equal, and equal to the recorded file (`scenes/m3_hashes.txt`) | Pass | Pass | Bit-identical, 601 ticks |
| The same on CI Linux, Windows, macOS ARM | Pass | Pass | Bit-identical |
| Both runtimes give the same worlds | Pass | | Bit-identical |
| A drive rule in TypeScript gives the M1 world | Pass | Pass | Bit-identical to `scenes/m1_hashes_a.txt`, 600 ticks |

All M1 and M2 tests still pass.

## What it looks like

`scenes/m3_rules/drive.ts`, the whole file:

```ts
rule("drive", (world) => {
  const ball = world.body(10);
  const input = world.input;
  if (!ball || (input.x === 0 && input.y === 0 && input.z === 0)) return;
  const scale = Math.fround(0.02);
  ball.push(
    Math.fround(input.x * scale),
    Math.fround(input.y * scale),
    Math.fround(input.z * scale),
  );
});
```

A session, with the file edited between two commands:

```
$ eng live chaos.world --inputs scenes/m1_inputs_a.log --rules rules
step 100
ok tick 100 hash 6e1f...
        (in an editor: 0.02 becomes 0.2 in drive.ts)
step 1
rules drive.ts
ok tick 101 hash 9a40...
```

A type error is reported as the compiler gives it, and nothing changes:

```
step 500
error rules/drive.ts(8,8): error TS2339: Property 'shove' does not exist on type 'Body'.
```

## What was built

- **`crates/script`**: the author API (`api/engine.d.ts`), the prelude that implements it in JavaScript, the host that runs rules against a kernel world, the two runtimes behind one trait, and the compile step through TypeScript 7.
- **CLI**: `--rules <dir>` and `--runtime v8|quickjs` on `run`, `snapshot`, `resume`, `bench` and `live`.
- **CI**: Node and `npm ci` for TypeScript 7; the runtime benchmark; the math-bits check.

The design (rules are functions of the world with no state; what they ask for becomes recorded edits; one call per tick) and what was rejected are in decision 0007. No Bevy type appears in the author API or in the public API of `crates/script` (invariant 6).

## What broke and how it was fixed

1. **Two V8 isolates on one thread must be dropped in reverse order**, and a reload makes the new rules before dropping the old. Fixed: one isolate per thread for the life of the process, one context per set of rules.
2. **`Kernel::apply` went through every recorded edit on each call**, which is quadratic once rules edit every tick. Fixed: the kernel keeps the current structure.
3. **The first drive rule left the M1 world at tick 406.** Two causes: it pushed on ticks with zero input, which the kernel's own rule skips, and the test had turned the kernel's rule off in a way that also let the ball sleep. With both put right, the worlds are bit-identical for 600 ticks.
4. **`Math` functions do not give the same bits on every system, on either runtime.** Not fixed; see below.

## Math functions across machines (fixed on 2026-12-10, see decision 0006)

As found in M3:

A test hashes the bits of 20 000 results of each of 23 `Math` functions and compares them with the development machine. On the CI systems V8 differs in 1 or 2 functions (`tanh`, `pow`) and QuickJS in 4 to 22: it uses the C library of the system for all of them. So a rule that calls `Math.pow` can give different worlds on Windows and Linux, on either runtime.

The M3 worlds matched on all three systems anyway, because a push is rounded to 32 bits before it is applied. That is not a guarantee. The fix (host math from the `libm` crate, about 40 lines) needs a direct dependency that section 3 does not list. Details in decision 0006.

## Not built

- **Intents** (section 5 lists them under M3). No M3 test asks for them. They were built in M4 with the judges that read them.
- **A budget for a rule that never returns.** It depends on the runtime; compared in decision 0006.
- The only command a rule has is `push`.

## Needs the director

- **Decision 0006: V8 or QuickJS.** Benchmark and comparison are there. My recommendation is V8: 7 to 10 times faster once rules do real work, at 39 MB in the binary.
- **Approve `libm` as a direct dependency** of `crates/script`, to make `Math` in rules the same on every machine. It is already in the build through `glam`.
- **Node and npm are now needed to develop** (not to run a game): TypeScript 7 comes as an npm package. `package.json` pins 7.0.2.
