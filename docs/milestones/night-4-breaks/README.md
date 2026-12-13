# Twenty deliberate breaks

Each row links to the output of the failing or surviving build.
[The exact replacements](breaks.py) affect one line of production
code in a disposable copy. The affected suites detected 12 of 20 at
`b01d547`. After seven new tests and one stronger assertion at
`4d07ca9`, all 20 caused their [specified failures](expected.txt).
The two commits have byte-identical engine source. Only tests differ
under `crates/`.

| ID | Crate | Deliberate change | Original | With regressions |
| --- | --- | --- | --- | --- |
| 01 | `kernel` | Cap each torque component separately | [Caught](original/01.txt) | [Caught](regression/01.txt) |
| 02 | `kernel` | Discard one held action on serialising the previous input | [Missed](original/02.txt) | [Caught](regression/02.txt) |
| 03 | `kernel` | Drop the last visible tick of every burst | [Caught](original/03.txt) | [Caught](regression/03.txt) |
| 04 | `judges` | Let a final good sample erase an earlier failure | [Missed](original/04.txt) | [Caught](regression/04.txt) |
| 05 | `judges` | Charge a gap between observations as one tick of foot motion | [Missed](original/05.txt) | [Caught](regression/05.txt) |
| 06 | `store` | Transform normals like positions under unequal node scales | [Missed](original/06.txt) | [Caught](regression/06.txt) |
| 07 | `store` | Forget to check the depth of a joint anchor | [Missed](original/07.txt) | [Caught](regression/07.txt) |
| 08 | `script` | Treat a mutable top-level binding as constant | [Missed](original/08.txt) | [Caught](regression/08.txt) |
| 09 | `script` | Backspace a UTF-16 code unit instead of a character | [Missed](original/09.txt) | [Caught](regression/09.txt) |
| 10 | `mcp` | Allow changed pending evidence through the director decision | [Caught](original/10.txt) | [Caught](regression/10.txt) |
| 11 | `mcp` | Show the sample count in place of the worst tick | [Missed](original/11.txt) | [Caught](regression/11.txt) |
| 12 | `net` | Drop the final spin component from delta detection | [Caught](original/12.txt) | [Caught](regression/12.txt) |
| 13 | `net` | Leave guests on the last scheduled sample | [Caught](original/13.txt) | [Caught](regression/13.txt) |
| 14 | `net` | Allow movement before the first usable state is received | [Caught](original/14.txt) | [Caught](regression/14.txt) |
| 15 | `render` | Apply a positive rest translation to the skin | [Caught](original/15.txt) | [Caught](regression/15.txt) |
| 16 | `render` | Aim every burst up even on a side wall | [Caught](original/16.txt) | [Caught](regression/16.txt) |
| 17 | `render` | Ignore the horizontal inset when fitting the caption | [Caught](original/17.txt) | [Caught](regression/17.txt) |
| 18 | `cli` | Start the audio a tick late | [Caught](original/18.txt) | [Caught](regression/18.txt) |
| 19 | `cli` | Reverse the vertical direction of the D-pad | [Caught](original/19.txt) | [Caught](regression/19.txt) |
| 20 | `cli` | Lose a tick of time to read the result in a highlight | [Caught](original/20.txt) | [Caught](regression/20.txt) |

## What the tests missed

- **02**. Stopping at an epoch boundary leaves the snapshot no replay
  inputs. Holding a single key over that boundary must give one press.
  The alternative branch tests releasing it immediately after restore.
- **04 and 05**. Keep an early miss in the verdict, even if the last
  sample is exactly at the tolerance. Require two adjacent observations
  before granting any evidence of a planted foot. An eleven-tick gap
  on a stationary floor can otherwise produce a false pass.
- **06 and 07**. The triangles in the earlier import test were flat on
  a coordinate plane. A tilted surface with unequal scales exposes a
  normal that is no longer perpendicular. The binding test now also
  shifts the spine and both hip anchors forward and back by 15 mm.
- **08 and 09**. An independent assignment check already rejected
  `++count`. A mutable declaration must fail even if the rule only
  reads it. A separate input test saves `A🚲`, reloads it and presses
  Backspace. The text must be `A` after that single key in both runs.
- **11**. All 18 numbers could be present and wrong. Compare every
  stored worst tick with its corresponding printed judge verdict in
  the baseline and both options.

## Reproduce

[Original command output](original.txt) · [Second run](regression.txt) ·
[Decision 0072](../../decisions/0072-breaks.md)

To check the saved evidence, run
`python3 -B docs/milestones/night-4-breaks/compare.py`. It reads the
test names, results and panics in 44 Cargo logs. Paths to the local
checkout have been shortened and trailing whitespace removed. Each
batch has a clean control at the start and end. The same 111 tests
passed twice in the first batch and 118 twice in the second.

To repeat the experiment, use a checkout with the pinned Rust compiler,
the normal rule compiler in `node_modules`, a graphics adapter, a
display and the project's Cargo dependencies. These commands use the
same disposable location as the driver. Start with that directory
absent. For an offline build, retain the usual offline Cargo environment
and the cached V8 library. The measured runs also reused a private copy
of `target/debug` to avoid recompiling dependencies. The archive had
its own copy of every source file and all project crates were rebuilt.

```sh
set -eu
d=target/night4/e4
test ! -e "$d"
mkdir -p "$d/repo"
git archive b01d547 | tar -xf - -C "$d/repo"
cp -R node_modules "$d/repo/"
driver=docs/milestones/night-4-breaks/breaks.py
rc=0
python3 -B "$driver" b01d547 >"$d/original.txt" || rc=$?
test "$rc" = 1
grep -Fx 'Detected 12 of 20 missed [2, 4, 5, 6, 7, 8, 9, 11]' "$d/original.txt"
git archive 4d07ca9 crates | tar -xf - -C "$d/repo"
find "$d/repo/crates" -type f -exec touch {} +
python3 -B "$driver" 4d07ca9 >"$d/regression.txt"
tail -1 "$d/regression.txt"
python3 -B docs/milestones/night-4-breaks/compare.py --scratch
```

Try `python3 -B docs/milestones/night-4-breaks/test_compare.py` to
check the verifier itself. It rejects six substitutions in a temporary
copy of the original evidence and one in the rerun. In the seventh check
the queue test still panics, but for a missing file. The verifier checks
for the actual disagreement and both lists of 18 tick numbers within
that test’s panic. All 38 panics across the two runs have checks for
their individual causes. This verifies consistency of captured logs.
Rerun the experiment to see the failures directly.

The first driver invocation deliberately exits 1 on the eight misses. The
second must exit 0. [The driver](breaks.py) refuses linked sources
and checks 137 engine, test and build files against Git before and
after each batch. Each edit is restored even on an assertion failure.
The named targets cover the affected area of the engine. A miss in
those tests does not establish that every other test would miss it.
