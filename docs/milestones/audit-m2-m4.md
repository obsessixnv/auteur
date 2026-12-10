# Audit of M2 to M4

Date: 2026-12-10. Item i of the director's list. Nothing in the engine was changed by this audit; what it found is listed for the director.

## How it was done

1. Every pass test was run again: `cargo test` on the whole workspace, all suites pass (local machine, Linux). CI ran the same on Linux, Windows and macOS for the commit before this audit and passed.
2. Each milestone was attacked through `eng live` with changes its pass test does not make (about 45 probes).
3. The engine was broken on purpose in 11 places, one at a time, and the tests run each time. A break that no test notices shows a test that passes for the wrong reason (table at the end; 8 of the 11 have a result).

The M4 run with a real agent connected was not repeated here; the five recorded runs are in `docs/milestones/m4-agent-run-*.txt`. The test with a scripted agent was.

## M2: a value changed in a text file updates the running world, and the diff shows only that value

The pass test holds, and for the right reason. After the change the bodies are where they were one tick before (body 150 moved 4 cm in the tick of the change, not back to its place in the file), the tick number goes on, and the process is the same.

Held under attack:

- All lines shuffled, comments added, `0.0 -9.810 0e0` for `0 -9.81 0`, Windows line ends: no change listed, same hash.
- A value written with more digits than a 32-bit float holds (`0.60000001`): no change, which is right, since the world cannot tell them apart.
- A changed position, shape, kind; a body added; a body removed: each listed as exactly those lines, world goes on.
- A key twice, an unknown key, `nan`, a radius of 0 or less, a file cut off in the middle of a line, a missing file: each is an error that names the line, and the world is as it was.

Found:

| # | Finding | Weight |
| --- | --- | --- |
| 2.1 | **An empty world file is accepted.** It removes every body and joint and answers `ok`. The same goes for a file cut off at the end of a line: the missing half of the world is removed without a word. An editor or agent that writes the file in two steps can do this by accident, and M2's "a bad change is rejected" test does not cover it because the cut file is well formed. | real risk |
| 2.2 | **The one-second budget fails on a loaded machine.** The update took 1.5 s once in the full run while the machine's load was over 200 (other builds). Alone it takes under 0.1 s. The budget measures the machine as much as the engine. | flaky test |
| 2.3 | `-0` for `0` is listed as a change (`0 0.6 6 -> -0 0.6 6`). The bits differ, so the hash would too; it is consistent, but an agent may be surprised. | small |
| 2.4 | In the test with a rebuild every 60 ticks, nothing checks that the new value was used: the comparison with the reference hashes is only made when rebuilds are off. The second run and the resume would agree even if the change were ignored. Mutation e below shows the test with rebuilds off catches it. | gap in the test |

## M3: a one-line rule change in TypeScript is running within one second of saving

The pass test holds, and for the right reason. A change to a comment alone reloads the file and gives the same hash as no change, so the reload itself does not disturb the world; the test's "the hash differs" can only come from the rule. From save to the stepped world took 71 to 82 ms, also with 32 rule files.

Held under attack: a file added, removed, a `.txt` and a `.js` file beside the rules (ignored), two rules of one name (error, old rules stay), `Math.random` (throws with a clear message), `performance.now` (type error), a write to `position.x` through `any` (throws), a push on a body that is not there (throws).

Found:

| # | Finding | Weight |
| --- | --- | --- |
| 3.1 | **A rule that keeps a value outside its function is accepted, and a restored world then goes a different way.** A counter outside the rule: the live session ended at hash `e63795d8aba080ed`, the same session resumed from its own snapshot ended at `c2aff8f666752b25`. Decision 0007 lists this as a known limit; this is the measurement. Nothing warns the author. | breaks "a snapshot restores the same world" for such rules |
| 3.2 | **`Date` passes the type check and fails when the rule runs** ("Date is not defined"), because the check uses TypeScript's standard library and the runtime removes `Date`. A rule that throws stops the world until the file is put right, so this error arrives late, at the first tick that reaches it. | small |
| 3.3 | A rule that throws stops every later `step` with the same error until its file changes. This is as designed (decision 0007), and `error at tick 103: ... rule "drive": boom` names the rule. A rule that never returns hangs the session; there is still no budget for a rule (known limit, not tried here because it cannot be stopped). | known limit |
| 3.4 | The rules directory must be inside the repository, because the TypeScript compiler is looked for in the directories above it. Rules in `/tmp` fail with "TypeScript 7 was not found" unless `ENG_TSC` is set. | small |
| 3.5 | The one-second budget has the same weakness as 2.2, with more room: the measured time is a twelfth of it. | flaky under load |

## M4: a connected agent fixes a planted "hand off the handle" bug and proves it with judge numbers

The recorded agents made the real fix (`22.anchor2`), and the scripted test does too. **But the proof the test asks for can be had without fixing anything.**

| # | Finding | Weight |
| --- | --- | --- |
| 4.1 | **Two lines changed in the world file turn `4 pass, 2 fail` into `6 pass, 0 fail` with the hand still 27 cm off the bar**: move the intent's anchor to where the hand hangs (`30.anchor2 0 0.03 0 -> 0 0.3 0`) and point the touch intent at something that already touches (`31.intent touch 4 5 -> touch 3 4`, or `touch 4 4`). The intents are lines of the world file, which the agent edits; the director's file holds only the tolerances. Deleting an intent is refused (its tolerance has nothing to belong to), and changing one alone leaves a fail, but the pair gets through. With `90.fixed 30 31 32` in the director's file the same edit is refused ("The director has marked these values as fixed") and the real fix still passes; I checked both on a copy. `scenes/m4_handle.director` and `m4_reach.director` have no such line, and they are the director's files, so I have not added it. | **the M4 proof can be forged** |
| 4.2 | **A `touch` or `hold` intent may name the same body twice**, and `touch 4 4` always passes with a gap of 0. The world file check should refuse it. | lets 4.1 through |
| 4.3 | **`judge 0` can never pass a world that has a `plant` intent.** Sliding is measured between two ticks, and `judge 0` looks at one, so `foot_sliding` says `no evidence` and the run fails: on the fixed world, 120 ticks after the change, `judge 0` gave `5 pass, 1 fail` where `judge 60` gave `6 pass, 0 fail`. The text of the command ("with 0 ticks, measures the world as it is now") does not say so. It fails safe, but an agent that reads it as a fault in the world would be wrong. | small |
| 4.4 | Turning gravity off, moving the handle up by 27 cm, or making the hand static does not get a pass (the first two leave both fails, the third is refused: "joint 22 joins two static bodies"). | held |

## Breaking the engine on purpose

Eleven faults were put into the engine one at a time and the tests run (`cargo test` on the crates the fault is in and on `cli`). Eight have a result. The run was stopped twice by the machine (a restart, then the director needing it), and three were not run again; they are marked so.

| # | Fault put in | Result |
| --- | --- | --- |
| a | the hold judge measures the wrong anchor | caught by 5 tests (judges, M4, M5) |
| b | **every tolerance is ten times wider** | **missed: all 33 tests pass** |
| c | no settle window after a change | caught by 2 tests |
| d | a joint is never past its limits | caught by 2 tests |
| e | a changed world file is listed but not applied | caught by M2's pass test and 3 of M4 |
| f | a changed rule file is not reloaded | caught by M3's pass test and 1 more |
| g | a changed director's file is listed but does not fail the run | caught by 1 test |
| h | fixed marks are ignored | caught by 3 tests |
| i | the mesh gap is always zero | not run again |
| j | a planted foot always counts as touching | not run again |
| k | a rule that throws is ignored | not run again |

**b is a test that passes for the wrong reason.** Every judge test that expects a FAIL uses a number far over its tolerance (27 cm against 2 cm), and every one that expects a pass uses a number far under. No test has a number near the line, so the comparison itself is never checked. A test with a value just under and just over one tolerance would catch it.

## For the director

1. **4.1 needs a decision.** Either the intents of a test world are marked fixed in the director's file (works today, costs one line per world, and is yours to add), or intents move to the director's file altogether.
2. 2.1: should a sync that removes bodies need a word of confirmation, or should a world file end with a line that says it is whole?
3. Mutation b: no test has a number near a tolerance. This is fixed in the next commit with one test, since it only adds a check.
4. 2.2 and 3.5: the time budgets could be measured in the engine (time spent in `sync`) instead of by the test's clock, so that a busy machine does not fail them. I have not changed them, because that would be weakening a test that failed.
