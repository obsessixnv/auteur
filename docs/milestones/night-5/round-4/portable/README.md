# Two systems, one command

## What the runners proved

The [native test](../../../../../crates/cli/tests/portable.py) relocates
the game, clears the tool search path, and replays two pinned Topple
sessions and 20 seeded sessions in an empty directory. Each host
compares the game's 401 hashes per input with an independent run from
source, as well as the final result from the live author interface.
No windows or speakers are required for these checks.

| Commit | Host | Evidence | States matching its own source | Won / lost |
| --- | --- | --- | ---: | ---: |
| `e8258d3` | [Linux](https://github.com/obsessixnv/auteur/actions/runs/49208509557/job/151382453733) | [Output](../../portable/ci-linux.txt) | 8,822/8,822 | 12 / 10 |
| `e8258d3` | [Windows](https://github.com/obsessixnv/auteur/actions/runs/49208509557/job/151382454092) | [Output](../../portable/ci-windows.txt) | 8,822/8,822 | 12 / 10 |
| `c55b3cb` | [Windows](https://github.com/obsessixnv/auteur/actions/runs/49209606609/job/151385964406) | [Output](recheck.txt) | 8,822/8,822 | 12 / 10 |

All 22 results and terminal hashes agreed across hosts. The separate
Windows compilation error for a link test on the first revision was
repaired. [Windows tests](https://github.com/obsessixnv/auteur/actions/runs/49209606609/job/151385964392)
passed afterwards. The second run also had a separate failed test
job on Linux. All three OS test jobs and the scale comparison passed
on [the next revision](https://github.com/obsessixnv/auteur/actions/runs/49211372160).
The result above only covers the standalone game jobs.

The [catalogue](../../round-3/critique/pairs.txt) used the Linux and
Windows engine artifacts from the same first revision. Each of 20
invocations built both games. Every byte of each native prefix, the
appended rules, bindings and manifest, and every data file matched
the expected runner or its paired data. The Linux releases played
14,597 matching states. [60 visible windows](../../portable/windows-linux.txt)
also ran on Linux. I have no observation of a person driving a Windows
window.

## Check the exact game that ran on each machine

Earlier CI logs did not contain game file digests. The extra check
introduced this round compares SHA-256 for the entire executable and
every data file with a second build. It also compares the digest
over all named state streams.
[Local witness](receipt.txt) · [Local pair using the CI engines](pair-local.txt).
That first comparison covered Linux. Both hosts have since run the
new check at `8bae425`.

| Native job | Receipts | Identical files in the local pair | Matching states |
| --- | --- | ---: | ---: |
| [Windows](https://github.com/obsessixnv/auteur/actions/runs/49218769101/job/151415269417) | [Windows output](windows.txt) | 3/3 | 8,822/8,822 |
| [Linux](https://github.com/obsessixnv/auteur/actions/runs/49218769101/job/151415269666) | [Linux output](linux.txt) | 3/3 | 8,822/8,822 |

I checked the SHA-256 digest of both engine archives against the
repository run and used those programs to build both games with
one command. [Comparison output](both.txt) shows the hashes of
both games, each world's bytes and its controls. The new files matched
the native files byte for byte. The digest over all 22 named state
streams also matched both hosts. One unrelated macOS test on this
revision hit the rule budget. The [macOS run after the watchdog
repair](https://github.com/obsessixnv/auteur/actions/runs/49221241700/job/151423127337)
passed.

From the same repository run take both checked native engine artifacts
and the two raw build job logs. Put the executables side by side as
`eng` and `eng.exe`. Run from the repository root with the games and
compiler from that revision and a fresh destination below `target`.

```sh
eng=target/runners/eng
"$eng" build games/topple/game.world --rules games/topple/rules --out target/Topple
python3 -B docs/milestones/night-5/round-4/portable/pair.py "$eng" target/pair target/linux.log target/windows.log
```

[The comparison](pair.py) needs the two logs. It repeats the same
two-folder build and all 22 Linux sessions. A mismatch in game files,
outcomes or state streams fails the command. No game is uploaded.
