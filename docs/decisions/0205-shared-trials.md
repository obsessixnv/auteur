# 0205. Load a campaign once for a set of input recordings

Provisional, chosen unattended.

[Reaction tests](0157-reaction-time.md) and action sweeps make many nearly identical runs of one game. In Vesper Keep, finding the parry window of a single enemy requires replaying the same approach at twenty different delays. Reopening six districts, reading their models and checking the same rules for each attempt cost more than the fight.

## What can be shared

The native [trials command](../../crates/cli/src/levels/trials.rs) reads the complete numbered input set, loads one immutable campaign and compiles the [rule sources and bindings](../../crates/script/src/compile.rs) once. A worker creates a fresh kernel, rule VM, dialogue, sound state, history, progress and input cursor for each take. Every run starts at picture zero. Game events come from the ordinary campaign step, including the first frame in the next level. The renderer is never started.

Use 1 through 64 recordings and 1 through 4 workers. The engine executes at most one group of workers at a time. Even with four workers, it reports results in input order. Each worker writes beneath its own numbered directory. An error during play can leave partial files in the new output directory. Discard these. Consume results only after a successful exit and one timing for each take.

```sh
eng trials scene.world --levels game.levels --rules rules --ticks 675 \
  --inputs takes-to-try --count 2 --jobs 2 --out comparisons --details mounted
```

This reads `takes-to-try/0.log` and `takes-to-try/1.log`. Compare each directory's `states`, `trace` and `events` byte for byte with the hashes, trace and standard output from a separate `eng run` with the same options. The seconds in the timing lines cover individual replays. They exclude the common loading and compilation. Use elapsed wall time to measure the whole experiment.

## Author commands

The CLI and MCP tools for [react](../../authoring/reaction.py) and [sweep](../../authoring/sweep.py) still record the reference in a separate process. Their original limits, tests of the unedited controls, trace checks, physics checks and source digests remain in place. The edited takes use the new command. A project pinned to a binary whose usage text predates the command can still run one process per take. Failures after starting the command, partial results and invalid timings do not trigger this fallback. Preview pictures are independently replayed and compared to their corresponding state prefixes.

## How to check it

```sh
cargo test --release --locked -p cli --test trials
python3 -B -m unittest authoring.test_trials authoring.test_reaction \
  authoring.test_project.Workflow.test_action_sweep authoring.test_project.Workflow.test_joint_sweep
```

The native tests cross a level boundary with carried values. They compare repeated and different inputs in serial and parallel, then check invalid input, invalid source, a rule exception in one take, missing files, existing output and job limits. The Python tests include a held control, a second player and a cue that only appears once a panel is visible.

An eight-take sample of the Funeral Road at 784 ticks with mounted transforms and physics peaks produced 145,046,498 identical bytes across states, traces and events. Four jobs on eight logical CPUs took 56.07 seconds as separate processes and 25.06 and 22.49 seconds in two trials runs. Other work was running on the machine. These are development measurements. No timing threshold or change in simulation behaviour follows from them.
