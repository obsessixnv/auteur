# Commands and evidence

This is a record of the critic's isolated checkout. The command log uses
the original scratch paths. The [archived helper scripts](record/) are
text copies for inspection and rely on that scratch tree. Personal
absolute checkout paths appear as `<repo>` and the package owner is
redacted. For checks you can run in an ordinary checkout see
[the reproduction guide](README.md#repeating-the-comparisons).

The [critic’s report](critic.md) covers the twenty item groups. [Recorded revisions](logs/lineage.log) identify the source of each historical check. The shell started in the Auteur checkout and entered the isolated copy. The archive used the existing local toolchain and node_modules. The build cache was copied separately. The [archive comparison](logs/archive-complete.log) checks the source trees after the final tests, the restored 53f0768 crates and both profile fixture directories. The latter initially held only the selected games, scenes and performance script for the f06d633 run. I added the other 65 unselected documents to make a complete comparison of the two historical fixture directories. None of the selected inputs changed. All checked-in bytes in both release source trees were compared with local Git archives after running the checks. No external fetch or hosted execution was initiated by the critic.

```
source target/night3/env
export PYTHONDONTWRITEBYTECODE=1 ALSA_CONFIG_PATH=$PWD/target/night4/alsa.conf
cd target/night4/e3/night3
source ../env
```

The [environment](record/env.txt) selects the checked local V8 library and bindings and keeps temporary files under this review directory. Local ALSA points to a null sink. The real-window sound test supplies its own private FIFO. The commands below document what ran. The auxiliary scripts use this directory layout and the copied local helpers. They belong to the isolated review, with disposable worlds, sample decisions and deliberately modified fixtures. They are unsuitable for a production project.

## Original revisions and controls

- [history.py](record/history.py.txt) reads local Git archives and verifies tracked file bytes before switching stages. [history.log](logs/history.log) gives every test selection, result and count. The first dependency compilation stopped with status 143 before the first test. The next invocation reused the cache. The test scripts used the original assertions, budgets and ignore settings.
- Item 12 includes a separate reconstruction of the failed 0.12 m/s drift trial at 5a74a05. Item 13 includes a separate trial at 605f684 changing only the sample interval from 1 to 2. Each scratch edit was restored before continuing. Item 20 applies the later lifetime assertion at 2a90592 with the appropriate reference to the old worker. The 0d4bb01 archive then runs the exact checked-in assertion.
- [retention.py](record/retention.py.txt) runs a separate archive of 605f684. It tests a reconstructed off-by-one error with a supplemental assertion after 65 unacknowledged ticks, restores the original bound, then removes the supplemental assertion and repeats the checked-in tests. [The three outcomes](logs/13-retention.log) show the original lost-and-reordered test also detected the fault.
- [run-mutations.sh](record/run-mutations.sh.txt) drives the c294030 and 53f0768 controls and the [single-edit runner](record/mutations/run.py.txt) with [its other edits](record/mutations/more.py.txt). The runner restores the original file after every case. The [verifier](record/verify-mutations.py.txt) reads each exact old and new string and test command from the original audit, then compares test totals, skipped tests and failing names. The [run log](logs/mutations.log) and [per-case logs](logs/mutations/) distinguish expected detections from unrelated failures.

```
python3 -u ../history.py
bash ../run-mutations.sh
python3 -u ../verify-mutations.py
python3 -u ../verify-history.py
python3 -u ../verify-network.py
python3 -u ../retention.py
python3 -u ../lineage.py
python3 -u ../check-archive.py finished
```

## Rebuilt final engine and live probes

```
cargo build --locked --workspace --bin eng
cargo test --locked --workspace --no-fail-fast -- --include-ignored --nocapture
cargo fmt --all -- --check
cargo clippy --locked --workspace --all-targets
cargo check --locked -p store
cargo test --locked --workspace --all-targets --no-run
python3 -u ../probe-original.py
python3 -u ../probe-53f0768-same-path.py
python3 -u ../forged.py
python3 -u ../review120.py
node target/night3/review-ui.mjs
node target/night3/queue-ui.mjs
python3 -u target/night3/models-live.py
python3 -u docs/milestones/night-3-reach.py
python3 -u ../rig.py
bash ../item4-repeat.sh
```

[The rule probe](record/probe-original.py.txt) uses the retrieved correction in [test.ts](record/timeout/test.ts.txt). The earlier improvised check used a different push direction. The supplied rule reproduces both hashes. A clean copy of the 53f0768 binary was saved during its 121-test control. Its [first probe](logs/probe-53f0768.log) named another scratch rule directory. Using the same path also reproduced every output byte. [The verdict probe](record/forged.py.txt) compares initial and settled intervals in the same live process and opens a separate new reader for the changed director file. [The rig probe](record/rig.py.txt) checks the standing and walking files and reruns the default, 24-substep and no-drive controls.

## Windows, recordings and generated assets

```
python3 -u ../windows.py
python3 -u ../check-windows.py
printf 'step 121\nstatus\nquit\n' | target/debug/eng live scenes/local.world --rules scenes/local_rules --inputs "$LOGDIR/original-121.inputs"
python3 -u ../assets.py
python3 -u games/spread2.py
(cd ../history && python3 -u games/spread2.py)
python3 -u ../films.py
python3 -u ../films.py models
bash ../walk-join.sh
python3 -u ../compare-films.py
```

[The window commands](logs/windows.log) exercised controller events in the test suite and two real loopback windows with input logs, and replayed the pointer menu and Topple. Six captured logs remain beside the run output. [check-windows.py](record/check-windows.py.txt) reads those exact files and accepts the process-name prefix before Hoist’s output. [The film commands](logs/films.log) include the independent live walkthrough, full replays, frame hashing, encoding, Echo mixing and FFprobe metadata. [The movie comparison](logs/compare-films.log) uses the published MP4 and PNG bytes. For the joined walk the two raw PNG streams encoded at CRF 18 matched. Joining already compressed streams did not. The [original 121-tick recording](logs/original-121.inputs) came from the archived odd.log. Its [old output](logs/original-121-reference.log) and [new replay](logs/original-121.log) agree. Only the [old output](logs/windowpair-original.log) remains for the exact 180-tick pair. The generator test starts with only each make.py and a clean destination.

## Skywire

```
(cd games/skywire && PATH="$BASE/target/debug:$PATH" python3 -B ../../docs/milestones/night-3-author/verify.py)
(cd games/skywire && PATH="$BASE/target/debug:$PATH" python3 -B ../../docs/milestones/night-3-author/frames.py)
(cd games/skywire && PATH="$SCRATCH/binaries/author:$PATH" python3 -B ../../docs/milestones/night-3-author/verify.py)
python3 -u target/night3/guide-example.py
python3 -u ../transcript.py audit
python3 -u ../transcript.py final
python3 -u ../transcript.py historical
bash ../tape-repeat.sh
```

[The transcript verifier](record/transcript.py.txt) materializes the captured files before each launch. The archived verifier and guide were checked against f06d633. The verifier and the guide sample also ran with a rebuilt 92780ce. For the latter I placed that revision’s guide and binary in item6 and used the same guide-example.py helper. The second historical run launched all 32 sessions again, keeping both previous logs and the original budget check. For the historical transcript, launches 1–29 use 14c895e and 30–32 use 92780ce. Response comparisons normalize only temporary path components and elapsed film times. The budget words, counts, hashes, game states and captured images remain part of the comparison.

## Profiles and scale

```
bash ../profiles.sh
(cd ../item9-final && ENG="$BASE/target/debug/eng" python3 -u docs/milestones/night-3-perf.py)
(cd ../item9 && ENG="$SCRATCH/binaries/4657f2a" python3 -u docs/milestones/night-3-perf.py)
python3 -u docs/milestones/night-3-perf.py 500 2000 5000
python3 -u ../verify-profiles.py original-fixtures 4657f2a default games walk scale scale-quiet
python3 -u ../timings.py
python3 -u ../ranks.py
python3 -u ../scale.py
```

[The profile script](record/profiles.sh.txt) runs the final assets, walk, four new games and all three scales. The original cases use the 4657f2a script and fixtures including the old keyboard menu. [Timing comparisons](timings.md) show both concurrent and quiet results. [The rank check](logs/profile-ranks.log) recomputes the original and new top three from raw timers. The historical wall times are observations. Their pass/fail thresholds are unchanged. [scale.py](record/scale.py.txt) compares each 601-line local and hosted trace and checks that altered, truncated and missing files fail.

## Documentation, packaging and saved hosted evidence

```
python3 -u target/night3/check-docs.py
python3 -u ../check-links-stage.py
cargo build --locked --release -p cli --bin eng
python3 -u ../check-eng-ci.py linux
(cd ../linux-original && cargo build --locked --release -p cli --bin eng && python3 -u ../check-eng-ci.py linux)
bash ../linux-original-more.sh
python3 -u ../verify-package.py
python3 -u ../hosted.py
python3 -u ../hosted-current.py
python3 -u ../hosted-current-complete.py
```

[The Linux checks](record/linux-original-more.sh.txt) also include the original offline cargo tree query for Windows. [The package verifier](record/verify-package.py.txt) reads both independent builds. The [second builder’s output](record/packed.txt) and [script directory mapping](record/manifestdir.txt) document the restored metadata. The ZIP verifiers inspect existing files and manifest digests without executing downloaded binaries. The lead supplied the newly retrieved manifests and archives. Independent inspection here used only the local copies. [Original job evidence](logs/hosted.log) covers 0d4bb01 and includes the pre-fix Windows failure. [The separate lineage log](logs/lineage.log) distinguishes the earlier 2a90592 and later f06d633 job outputs. The f06d633 Windows run was canceled after a long sound-test wait. The item 20 0d4bb01 Windows run instead timed out waiting for two game processes.


The [additional six final jobs](logs/hosted-current-complete.log) use 8d3b7ed9. The staged [first manifest](logs/hosted-current.log) preceded the final Windows ZIP and job results. I reran the [package and scale checks](logs/hosted-current-final.log) and checked the separate Windows M1 manifest, archive and 601 rows. [The post-fix spread](logs/spread2-post-fix.log) at 0d4bb01 reproduced all 17 lines and the final total at f06d633. [Only the report changed between them](logs/post-fix-sources.log).
