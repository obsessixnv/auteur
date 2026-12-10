# 0006: Script runtime, V8 or QuickJS

Status: **decided by the director on 2026-12-10: V8.** QuickJS, its dependency and the `--runtime` option are removed. `libm` is approved; the math fix is described in the section on determinism. What follows is the comparison as it was written before the decision. Written 2026-12-09.

Versions checked on crates.io on 2026-12-09: `v8` 158.1.0, `rquickjs` 0.15.0 (QuickJS-NG). Section 3 names the crates without versions; these are the current ones, pinned exactly.

## Benchmark

`cargo test -p script --test bench -- --ignored --nocapture`, also run by CI on three systems. Microseconds per tick spent in the rules, median of 1000 ticks after 1000 ticks of warm-up, in the M1 world (123 bodies). The host's own share (reading the bodies and handing them over) is in every number.

| Rules | Runtime | Dev machine (Ryzen 2700) | CI Linux | CI Windows | CI macOS ARM |
| --- | --- | --- | --- | --- | --- |
| 1 rule, reads 1 body | V8 | 25 | 10 | 13 | 8 |
| | QuickJS | 26 | 12 | 13 | 8 |
| 1 rule, pushes 1 body | V8 | 27 | 12 | 16 | 9 |
| | QuickJS | 35 | 15 | 16 | 9 |
| 1 rule, reads all 123 bodies | V8 | 48 | 20 | 23 | 17 |
| | QuickJS | 506 | 212 | 259 | 132 |
| 100 rules, each reads 1 body | V8 | 50 | 19 | 19 | 19 |
| | QuickJS | 435 | 187 | 244 | 130 |
| 1 rule, 20 000 steps of math | V8 | 1029 | 555 | 568 | 225 |
| | QuickJS | 7580 | 2994 | 4071 | 2107 |

For scale: a tick of physics in the same world costs 400 to 900 µs while the stacks fall.

| Other numbers | V8 | QuickJS |
| --- | --- | --- |
| Load a set of rules into a new context | 0.3 to 1.3 ms | 0.2 to 2.3 ms |
| From saving a rule file to the new rule running (the M3 pass test, budget 1 s) | 32 to 144 ms | 36 to 66 ms |
| First context in a process | 7 to 71 ms | 1 to 7 ms |
| First tick of a new rule (before the JIT warms up) | 0.2 to 32 ms | 0.03 to 33 ms |
| Size in the stripped `eng` binary (73 MB in all) | 39 MB | 0.8 MB |
| How it builds | downloads a prebuilt 209 MB library | compiles C, a few seconds |
| Built on CI Linux, Windows, macOS with no extra setup | yes | yes |

## What the numbers say

- **For small rules the two are the same.** The cost is the host handing over the bodies, about 10 to 25 µs.
- **As soon as rules do real work, V8 is 7 to 10 times faster.** A rule that looks at every body costs QuickJS 130 to 500 µs per tick, which is as much as the physics. V8 does it in 17 to 48 µs.
- **Reload time does not separate them.** Both are far inside the one-second budget; most of the time is the TypeScript compiler (55 ms).
- **QuickJS is 50 times smaller and starts faster.**

## Determinism: a problem in both

Both runtimes gave bit-identical worlds on Linux, Windows and macOS ARM for the M3 test rules (`m3_runs_with_rules_repeat_and_match_the_recorded_hashes`). That test uses `Math.sin`, `cos`, `pow` and `exp`.

But that was partly luck. `crates/script/tests/math.rs` hashes the raw bits of 20 000 results of each `Math` function. Compared with the development machine (Linux x86-64, glibc 2.42):

| Functions whose bits differ, of 23 | V8 | QuickJS |
| --- | --- | --- |
| CI Linux x86-64 (another glibc) | 1: `tanh` | 4: `sinh cosh tanh hypot` |
| CI Windows x86-64 | 2: `tanh pow` | 22: all but `sqrt` |
| CI macOS ARM64 | 2: `tanh pow` | 22: all but `sqrt` |

QuickJS calls the C library of the system for these functions (`js_math_sin` is `return sin(d)` in `quickjs.c`), so its results change with the system and even with the glibc version. V8 has its own implementations for most of them, but not for `tanh` and `pow`.

The worlds still matched because a push is rounded to a 32-bit float before it is applied, which hides a difference in the last bit of a 64-bit result almost always. "Almost always" is not invariant 3.

**The fix is the same for both runtimes:** the prelude replaces the `Math` functions that differ with ones the host provides from the `libm` crate (pure Rust, the same bits everywhere; it is already in our build, because `glam` uses it for the kernel's own math). That is about 40 lines. It needs `libm` as a direct dependency of `crates/script`, which section 3 does not list, so it is not done. **Until it is, a rule that uses those functions can make worlds differ between machines.** CI runs the math test in a step that is allowed to fail and prints the functions that differ.

## Other differences

| | V8 | QuickJS |
| --- | --- | --- |
| Budget for a rule that never returns (invariant 7) | `terminate_execution` from another thread, so the budget is in wall-clock time | an interrupt handler the interpreter calls at regular points, so the budget can be a count and fail at the same place every run |
| Memory limit | heap limits when the isolate is made | `set_memory_limit` |
| Threads | one isolate per thread, and isolates on a thread must be dropped in reverse order. Worked around: one isolate per thread for the life of the process, one context per set of rules | no such rules |
| Background threads | V8 starts worker threads for compiling and garbage collection. They do not change results | none |

Neither budget is built yet (decision 0007, known limits).

## Recommendation

**V8.** The engine's user is an agent that will write a lot of game logic, and M6 is four players for 20 minutes. Script speed is the one number here that cannot be fixed later by engineering on our side; a 7 to 10 times gap decides whether rules can look at the whole world every tick. The costs are 39 MB in the binary, a slower first start, and a time-based rule budget instead of a counted one. For a desktop game on Steam those are acceptable.

QuickJS is the better choice only if the binary size or the build matter more than speed, for example for a console or mobile target, which section 9 puts out of scope.

## What changing the choice costs

Each runtime is one file of about 100 lines (`crates/script/src/v8_runtime.rs`, `quickjs_runtime.rs`). The prelude, the author API and all tests are shared. After the decision: delete one file, one dependency and the `--runtime` option.
