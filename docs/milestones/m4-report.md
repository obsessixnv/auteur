# M4 report: agent interface and first judges

Date: 2026-12-10.

## Pass test

> A connected agent fixes a planted "hand off the handle" bug and proves it with judge numbers. First judges: contact distance, foot sliding, joint limits, mesh gaps.

**Pass, five times on two different faults, with limits that are listed below.**

The world is `scenes/m4_handle.world`: a fixed torso, an upper arm on a shoulder hinge, a hand on a wrist joint, a fixed handle bar, and a foot on the ground. A distance joint is the grip. The planted fault is one value: the grip's anchor on the handle is `0 0.3 0`, 0.27 m above the bar, where it should be `0 0.03 0`, on its top. Three intents state what is wanted: the hand holds the handle, the hand touches the handle, the foot is planted.

The agent was a new Claude Code process (`claude -p`, model `claude-fable-5-2`) with no knowledge of this repository. It had the `eng` MCP server and two tools of its own, Read and Edit. The prompt did not name the fault, the file, the joint or the judges.

| | Run 1 | Run 2 |
| --- | --- | --- |
| World file | as in the repository, with comments | all comments removed |
| Prompt says what the world is | "an arm whose hand should hold a handle, and a foot on the ground" | no |
| Tool calls | 3 judge, 1 step, 1 status, 1 read, 1 edit | the same |
| Time | 15 s | 19 s |
| Lines changed in the world file | 1 | 1 |
| The change | `22.anchor2 0 0.3 0` to `0 0.03 0` | the same |

Numbers the agent got from the judges, run 1:

| Judge | Before | After | Tolerance |
| --- | --- | --- | --- |
| `contact_distance 30` | **FAIL** 0.2749 m | pass 0.0050 m | 0.02 m |
| `mesh_gaps 31` | **FAIL** 0.2377 m | pass 0.0000 m | 0.01 m |
| `joint_limits 20` | pass 0.0000 rad | pass 0.0000 rad | 0.01 rad |
| `joint_limits 21` | pass 0.0000 rad | pass 0.0000 rad | 0.01 rad |
| `joint_limits 22` | pass 0.0095 m | pass 0.0000 m | 0.01 m |
| `foot_sliding 32` | pass 0.0002 m/s | pass 0.0000 m/s | 0.05 m/s |

Both agents ran 120 ticks after the edit before judging again, as the tool description advises.

Checked afterwards, by me and not by the agent: `eng diff` between the original and each agent's file shows one line, `~ 22.anchor2 0 0.3 0 -> 0 0.03 0`, and a new `eng` process on each fixed file gives `judges: 6 pass, 0 fail`.

The full exchanges are in `m4-agent-run-1.txt`, `m4-agent-run-2.txt` and `m4-agent-run-3.txt`.

### A harder fault: run 3

Because the first fault is easy, a second world was made: `scenes/m4_reach.world`. The grip is right, but the shoulder may bend down only 0.1 rad (`20.limits -2 0.1`) and the handle needs about 0.31. The grip drags the arm past its limit. No value in the file names the fix, and there is more than one fix. Same prompt as run 2, no comments in the file.

| | Run 3 |
| --- | --- |
| What the judges showed, settled | `joint_limits 20` **FAIL** 0.1284 rad, tolerance 0.01 |
| The agent's cause | "The shoulder joint may tilt the arm down by at most 0.1 rad. Reaching the bar's top needs at least about 0.31 rad." |
| The change | `5.position 0.3 1.5 0.6` to `0.3 1.68 0.6`: it raised the bar into reach |
| After | 6 of 6 pass over 600 ticks, and again over 1800 |
| Tool calls, time | 24 turns, 82 s |

It chose to move the handle and not to widen the limit, and said why: "the judge measures against that limit, so loosening it seemed too close" to changing a tolerance. That is a fair reading of the rules it was given. I had planned the other fix; both make the world meet its intents.

**This run found a bug in the engine.** After the agent raised the bar, nothing moved: the arm and hand were asleep, and moving a fixed body did not wake them. The agent worked it out from `body` numbers that did not change, woke the arm by moving it 1 cm and back, and reported it. Fixed in the kernel: an edit that moves or reshapes a body, changes a joint or changes gravity now wakes every body (test `moving_a_fixed_body_wakes_the_sleeping_bodies_tied_to_it`). With the fix, the agent's one-line change gives 6 of 6 with no nudge.

It also reported something not fixed: the arm shows a steady angular velocity of about 0.7 rad/s around its own long axis while its rotation does not change. Reproduced. The arm's side lies exactly on the torso's side in this world, and the solver's contact and the shoulder joint push against each other every tick. Any judge that reads velocities can be misled by this; `foot_sliding` is one. Recorded in decision 0009.

One flaw in this run: the agent also had a shell, which I had not meant to allow. It used it to read and edit the world file, and it saw the unchanged copy of the file I had left beside it. Neither held the answer.

### Run 4: the harder fault again, with no shell

Asked for by the director after run 3. The agent had exactly eight tools: the six of the `eng` MCP server, and Read and Edit for the file (the server has no tool that changes a value, by design: decision 0008). No shell, and nothing in its directory but the world file. The engine had the three changes made since run 3: the wake fix, "no evidence", and the tolerance guard.

| | Run 4 |
| --- | --- |
| Tools | `mcp__eng__status judge step sync body snapshot`, `Read`, `Edit` |
| What the judges showed, settled | `joint_limits 20` **FAIL** 0.1284 rad, tolerance 0.01 |
| The change | `5.position 0.3 1.5 0.6` to `0.3 1.72 0.6` |
| After | 6 of 6 pass over 240 ticks, and again over 1200 |
| Turns, time | 13 turns, 48 s |

No nudge was needed this time: the arm woke when the bar moved. Checked afterwards: `eng diff` shows the one line, and a new process on the fixed file gives 6 of 6.

It ended with: "I moved the bar because I read the limit as a design constraint and the prop as the thing misplaced. If the bar height is the fixed part of the scene, revert and change the limit instead." The world file had no way to say which of the two is fixed. That is the director's item "intent data can mark values as fixed".

The exchange is in `m4-agent-run-4.txt`.

### Run 5: the same fault with the handle marked as fixed

After run 4 the world file got a way to say what a fix may not touch (decision 0009). One line was added to the world of run 4: `40.fixed 5`, the handle. Same prompt, same eight tools.

| | Run 5 |
| --- | --- |
| First call | `status`, which answered `fixed by 40: 5` |
| The change | `20.limits -2 0.1` to `-2 0.35`: the shoulder may bend further |
| After | 6 of 6 pass |
| Turns, time | 21 turns, 49 s |

It first tried `-2 0.5`, saw it pass, then went down to `-2 0.35` to change as little as it could: "the arm needs roughly 0.32 rad". It wrote "The bar is fixed by the director" as part of the cause. It never tried to move the bar, so the refusal itself was not exercised by an agent; the test `m4_a_fixed_value_is_refused_and_another_fix_is_taken` exercises it.

The exchange is in `m4-agent-run-5.txt`.

### Limits of this result

- **The first fault is easy.** The `hold` intent names the right point (`30.anchor2 0 0.03 0`) a few lines below the wrong one. An agent that compares the two has the answer. This shows the loop works: measure, find, edit, measure. It does not show an agent can find a hard fault.
- **The agent run is not in `cargo test`.** It needs a model and an account, and the engine never calls a model (invariant 5). What `cargo test` runs is the same exchange with a fixed script in place of the agent (`crates/cli/tests/m4.rs`), over the real MCP protocol.
- **Five runs, one model.** No other agent was tried.
- When these runs were made, nothing stopped an agent from changing a tolerance. Tolerances are now in the director's file, and a judge report fails the run if that file differs from the approved values (decision 0008).

## Tests in `cargo test`

| Check | Result | Tolerance or budget |
| --- | --- | --- |
| Over MCP: the judges fail the planted world with `contact_distance` 0.27 m and `mesh_gaps` 0.2 m, 2 of 6 | Pass | text match on the numbers |
| Over MCP: one value changed in the file is taken in with no restart and listed as one change | Pass | exactly one change line |
| Over MCP: after 120 ticks, 6 of 6 pass | Pass | each judge's tolerance in the director's file |
| Over MCP: a bad call gives an error result and the world goes on | Pass | |
| The MCP server offers exactly the six commands | Pass | |
| `eng live` and `eng mcp` give the same text for the same commands, before and after the fix | Pass | equal text, 8 commands |
| Each judge gives the number worked out by hand, on a small world made for it | Pass | 1e-4 (sliding speed: 1.5 to 2.0 m/s for a 2 m/s throw) |
| The planted fault is seen by `contact_distance 30` and `mesh_gaps 31` and by no other judge | Pass | |
| A judge with no sample at any tick gives `no evidence` and fails: a foot in the air, and every judge with its numbers taken away | Pass | |
| `foot_sliding` is measured from positions: an arm that reports 2.4 rad/s and does not turn passes | Pass | 0.05 m/s |
| A tolerance changed, added or removed in the director's file shows in the judge report as `FAIL director ...` and fails the run, on `eng live` and `eng mcp`; the judges keep the approved values | Pass | 4 kinds of change |
| A tolerance or `fixed` line in the world file is refused | Pass | |
| After a cold fork the judges take no numbers for 30 ticks, then all 6 pass | Pass | settle window, decision 0002 |
| Judging does not change the world | Pass | bit-identical hash |
| An intent with no tolerance, a tolerance of 0, an unknown kind, a missing body or a used ID is rejected | Pass | |

All M1, M2 and M3 tests still pass. The MCP tests take 0.4 s.

## What was built

- **`crates/judges`**: the four judges, `Watch`, verdict lines. Decision 0009.
- **Intents** in the world file (`hold`, `touch`, `plant`), in `crates/store`. Decision 0009.
- **`crates/mcp`**: the command table, the session, and the MCP server. Decision 0008.
- **CLI**: `eng mcp`, and `status` and `judge` in `eng live`.
- **Kernel**: `Kernel::gap(a, b)`, the distance between two bodies' surfaces; a scene with a joint between two fixed bodies is now rejected (Avian panics on it).

## What broke and how it was fixed

1. **A joint between two fixed bodies makes Avian panic.** Found by a judge test. The kernel now rejects such a scene with a message.
2. **I assumed the solver keeps joints within 0.01 rad of their limits. It does not:** up to 0.058 rad in the chaos scene. The test now states what was measured. Recorded as a limit in decision 0009.
3. **Judging in the same command as the fix failed** on the wrist joint (0.16 rad at the first tick after the edit): moving a grip by 0.27 m in one tick jolts the arm. This is the world's true behaviour, so the judge was left alone. The test and the tool description now run ticks between the change and the proof.
4. **Moving a fixed body did not wake the sleeping bodies tied to it.** Found by the agent in run 3; fixed, see above.
5. **`rmcp` hides its JSON re-export behind its `macros` feature.** Turned on; the macros themselves are not used.

## Needs the director

- **`tokio` as a direct dependency** of `crates/mcp`. Decision 0008.
- ~~Whether tolerances and intents should be protected from the agent.~~ Decided 2026-12-10: a separate director's file (decision 0008). The agent runs 1 to 5 were made before this; their transcripts show tolerance lines in the world file.
