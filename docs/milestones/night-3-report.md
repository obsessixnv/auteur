# Night 3

Started 12 December 2026, Prague. Local branch `night/3` from `14e016b`.
All commands run from the repository root unless noted. Work stayed local
overnight. At the director's request, I then pushed `night/3` to `origin`
and checked [the hosted jobs](https://github.com/obsessixnv/auteur/actions/workflows/ci.yml?query=branch%3Anight%2F3). `main` stayed at `14e016b`.
The director's own M5 film decision remains pending.

[Five-second Topple clip](night-3-films/topple-highlight.mp4) · [five steps](night-3-films/walk.mp4) · [new games](../../fixtures/SPREAD.md) · [author transcript](night-3-author/) · [two pending reach options](../../review/queue/faabd8594fbb4923.json)

The 100 ms run is the known failing network test. The host started three
collisions and every client received the expected events. The minimum
remains four. The 40 ms run passed both before and after the network
changes. Item 5 gives the original measurements and item 13 gives the
final ones. Large-world hashes matched across Linux, Windows and macOS.
Both native builds passed after the timer fix. The wider Windows suite
reported two process timeouts. Item 20 links to the verified builds
and records the remaining failures.

| Item | Work | Status |
| --- | --- | --- |
| 1 | Audit fixes | Passed |
| 2 | Remaining and new mutation checks | Passed |
| 3 | Review in live and MCP | Passed |
| 4 | Local play and controllers | Passed |
| 5 | Three clients at 40 and 100 ms | 40 passed, 100 failed |
| 6 | Fifth game from the author guide | Passed |
| 7 | glTF looks and capsules | Passed |
| 8 | Named sounds | Passed |
| 9 | Performance | Passed |
| 10 | Standing figure | Passed on attempt 2 |
| 11 | Decision queue | Passed |
| 12 | Scale test | Passed locally and across all three CI systems |
| 13 | Binary state changes and send rate | Traffic and error passed, item 5 still red |
| 14 | Pointer, buttons, text field and menu | Passed |
| 15 | Second spread test | Passed, zero core changes |
| 16 | Highlight film | Passed |
| 17 | Five steps if the figure stands | Passed on attempt 1 |
| 18 | Local asset recipes | Passed |
| 19 | Agent guide, README and decisions index | Passed |
| 20 | Linux and Windows CI artifacts | Passed on both native runners after the Windows shutdown fix |

## 1. Audit fixes

**Passed.** The workspace run included the three opt-in measurements.
Summing its test summaries gave `115 passed 0 failed 0 ignored`. Formatting
passed. Clippy finished with three pre-existing warnings in net and M3.

Kept the original M4 tolerances. The old test for same-body intents now
covers hold, touch and plant. The two forged lines were refused in a
world, then tried in a director file after the session opened. All six
judge readings and the world hash matched an untouched control. Editing
the director file added two more failures. Starting an entirely new
session still trusts that session's director file.

`cargo test --locked --workspace --no-fail-fast -- --include-ignored --nocapture`
gave the following output, excerpted.

```text
test m2_empty_or_cut_off_world_is_refused_without_losing_state ... ok
m2_a_0: engine sync and first tick in 3.465664ms
m2_b_0: engine sync and first tick in 2.791293ms
m2_a_60: engine sync and first tick in 7.314341ms
m2_b_60: engine sync and first tick in 5.566224ms
engine reload and first tick in 201.468042ms
test m3_refused_files_preserve_both_rules_and_world_in_the_running_session ... ok
test outside_state_is_refused_when_the_set_loads_including_shared_files ... ok
test the_type_checker_has_no_date_constructor_or_date_type ... ok
rule "endless" exceeded its 250 ms budget
FAIL contact_distance 30: worst 0.2749 m at tick 1, tolerance 0.02 m, measured at 120 of 120 ticks
FAIL director 30.anchor2: the file says 0 0.3 0, approved is 0 0.03 0
FAIL director 31.intent: the file says touch 3 4, approved is touch 4 5
judges: 4 pass, 4 fail
test m4_two_forged_lines_cannot_turn_a_missed_grip_into_a_pass ... ok
```

A separate `eng live` probe put a push before an infinite loop and then
reloaded a corrected file in the same process.

```text
ok tick 0 hash 8cd658083390f878
error at tick 0: rule "never" exceeded its 250 ms budget
ok tick 0 hash 8cd658083390f878
rules test.ts
ok tick 1 hash 530083c946de229f
```

The first build overlapped edits to the rule loader and saw an old
interface. Rebuilding the dependent crate resolved it. My first forgery
test compared the initial interval to the next 120 ticks after settling.
It now compares matching intervals and checks both offsets, 0.2749 m
initially and 0.2650 m after settling. Both one-second budgets still apply.

| Provisional choice | How to undo |
| --- | --- |
| [0016](../decisions/0016-director-intents.md) spells the marker `world.complete` | Change the store reader and writer together and migrate world endings. |
| [0017](../decisions/0017-rule-guard.md) uses the pinned TypeScript parser through Node at load, with frozen constants | Replace `script::check` and its embedded script, keeping the load-time tests. |
| The compiler receives a clock-free copy of standard declarations | Swap out `script::standard_library`. |
| The V8 watchdog gives each rule 250 ms and loading 2 s | Adjust the two constants in `script::budget`. |
| [0018](../decisions/0018-engine-timings.md) records elapsed nanoseconds in an optional file | Replace the sink in `live` and the two test readers. |

**For the director** — No decision needed. The parser guards author mistakes.
It is conservative about top-level declarations. Indirect writes to frozen
objects can still be caught at execution time.

## 2. Mutation audit

**Passed.** Seven faults were caught by existing tests. The other six
survived the original suite and each failed a new test.

One fault at a time in disposable copies of `c294030`. Each focused
suite ran first. For any fault that got through, I ran the whole
original workspace with `--include-ignored`. A separate copy had the new tests.
The deliberate failures below are evidence that a test noticed the fault.

| ID | Deliberate change | Original result | Regression check |
| --- | --- | --- | --- |
| i | Mesh gap always zero | 2 failures | Existing gap and handle tests |
| j | Planted foot always touching | 1 failure | Existing sliding test |
| k | Ignore a thrown rule error | 4 failures | Existing error and rollback tests |
| l | Accept the player number written in a peer's message | 115 passed | Fill the queue with distinct inputs and check which player receives them |
| m | Interpolate along the long rotation arc | 115 passed | Check the 45° midpoint of a 90° turn for both quaternion signs |
| n | Hold a silent peer's controls ten times too long | 115 passed | Release controls and drop the peer at the 180-tick limit |
| o | Draw every body in its initial upright orientation | 115 passed | Check two pixels before and after a quarter turn |
| p | Reuse a cached material when the colour changed | 1 failure | Existing colour and label test |
| q | Give Q the action `on` | 115 passed | Check every key in the default table |
| r | Omit changes in strength while an action stays held | 1 failure | Existing input recording round trip |
| s | Return linear velocity for angular velocity | 115 passed | Give all six components distinct values |
| t | Give only one body the contact | 2 failures | Existing contact and replay tests |
| u | Treat every inactive action as just released | 1 failure | Existing multi-player input test |

The existing hostile peer sends the same input number repeatedly. Its
queue never starts, so its actions cannot affect a hash even with the
ownership check removed. A new test sends three distinct numbers and
checks the controls the host actually used. For the other two network
faults, checking positions alone could miss a wrong turn and an explicit
departure never exercises the silence timeout.

```text
l regression focus: 5 passed 1 failed the_host_assigns_received_actions_only_to_the_sending_player
  left: [0, 0, 0]
 right: [7, 0, -4]
m regression focus: 7 passed 1 failed client::the_same_rotation_with_either_sign_takes_the_short_arc
-0.9238795 0.38268337
n regression focus: 6 passed 1 failed silence_releases_a_peers_controls_at_the_quiet_limit
assertion `left == right` failed: tick 181, cutoff 181
```

[The full mutation record](night-3-mutations.txt) includes the exact
edits, commands, test counts and names of the failures. The clean control
used the same workspace command as item 1.

```text
test the_host_assigns_received_actions_only_to_the_sending_player ... ok
test client::the_same_rotation_with_either_sign_takes_the_short_arc ... ok
test silence_releases_a_peers_controls_at_the_quiet_limit ... ok
test the_drawn_box_turns_with_its_body ... ok
test play::tests::the_default_controls_give_the_documented_actions ... ok
test a_rule_reads_linear_and_angular_velocity_separately ... ok
121 passed 0 failed 0 ignored
```

**Provisional decisions** — None. Only tests changed.
**For the director** — No decision needed.

## 3. Review in live and MCP

**Passed.** Use `review 120` or the MCP tool `review` with
`{"ticks":120}`. Open the returned director URL while the session is
running. The file works after exit and gives the `eng decide` command.
A decision creates `review/records/ID.json`. Both decisions below were
in isolated test projects. The real M5 review remains open.

`cargo test --workspace --locked --no-fail-fast --test m4 --test m5 --test store -- --nocapture`
gave 28 passes, zero failures and no skips. Key output follows.

```text
live approve fc90539c80da16fe — 26 frames, unchanged tick and hash, decision saved once
mcp reject fc90539c80da16fe — 26 frames, unchanged tick and hash, decision saved once
test the_director_can_decide_after_the_film_process_exits ... ok
test live_and_mcp_review_the_opening_world_and_save_only_explicit_choices ... ok
```

A Node check also executed the page's actual Reject handler with a small
DOM stand-in and real loopback transport. It wrote the complete before
and after lines for `22.anchor2`. No interactive browser review is claimed.
A stale build of the store after the mutation runs needed a rebuild.
The first new test found that a compact diff omitted the key on the
right-hand side. The saved record now includes both complete lines.

[0019](../decisions/0019-review-records.md) is provisional.

| Choice | How to undo |
| --- | --- |
| The baseline is the world at session start | Change `Session::opening` in MCP. |
| One active page on loopback | Replace `review::local` and the page click handler. |
| Keep the first decision for an ID | Replace `review::record` and migrate any records. |

**For the director** — The decision records what you saw. It does not
apply or revert edits. Local users with file access are trusted.

## 4. Local play and controllers

**Passed on this Linux machine.** Run `eng host scenes/local.world
--rules scenes/local_rules` and `eng join` in separate terminals. The
first command waits for the second. The host uses the keyboard and the
guest defaults to controller zero. Both accept `--pad 0` through
`--pad 3`, or `--pad off`. See [0020](../decisions/0020-loopback-play.md)
for mappings and the exact two-log replay.

`cargo test --workspace --locked --no-fail-fast --bin eng --test play --test m5 -- --nocapture`
gave 13 passes, no failures or skips. This test launched two actual windows
on one loopback socket. The guest had no world or rules on its command line.
The test checked that the host used each player's own signed input, that
both moved across the line and that the host's input recording replayed to
its exact hash.

```text
test play::controller::gamepad_events_use_the_games_key_table_and_release_cleanly ... ok
host
player 1 body 11 position [0.031999025, 0.4, -0.75]
player 2 body 12 position [-0.01399938, 0.4, 0.75]
outcome won 2
ok tick 180 hash bd9c254349c16831
join
player 1 body 11 position [0.031999025, 0.4, -0.75]
player 2 body 12 position [-0.01399938, 0.4, 0.75]
outcome won 2
ok tick 180 from host
test two_windows_drive_their_own_bodies_and_end_on_the_hosts_outcome ... ok
```

A separate 120-tick run used processes 608257 and 608308 on
`127.0.0.1:42167`. Its windowless replay gave `outcome won 2` and
`ok tick 120 hash eacaa3baea4d22c1`. Independent window clocks mean the
arrival ticks vary between sessions.

| Provisional choice | How to undo |
| --- | --- |
| One TCP guest on IPv4 loopback | Replace `net::local` behind `Line`. |
| Default port 43179 and explicit final-frame acknowledgment | Change `play::together`. |
| Linux joystick and Windows XInput with digital directions | Replace `play::controller`. |

**For the director** — No pad was attached. Decoding and action mapping
were tested with generated events. Hardware mapping and the Windows
backend are unverified.

## 5. Realistic link delays

**40 ms passed. 100 ms failed the four-event minimum.** The 200 ms
control passed. [0021](../decisions/0021-lag.md) has the 0014 table,
sample counts and scheduling details. All distance limits held.

| What | Limit | 40 ms each way | 100 ms each way |
| --- | ---: | ---: | ---: |
| Other bodies | 0.05 m | 0.014145 m | 0.001402 m |
| Own body alone | 0.05 m | 0.045240 m | 0.039693 m |
| Own body near another moving body | 1.25 m | 0.119954 m | 0.387474 m |
| Own body after shove | 1.5 m | 0.305825 m | 0.389520 m |
| Perfect link control | 0.002 m | 0.000089 m | 0.000089 m |
| Host hashes with and without hostile peer | Equal | 900 equal | 900 equal |

`cargo test --locked --workspace --no-fail-fast --lib --test m5 -- --nocapture`
gave the following output. The first run stopped at the contact check.
The second measured the repeats and hostile peer before checking the
same minimum of four contacts for all three runs.

```text
test line::the_base_delay_is_exact_on_average_with_no_jitter ... ok
perfect link: 231 compared, worst 0.00008889818 m
40 ms: repeat identical, 900 hashes equal with hostile peer, 762 messages refused
100 ms: repeat identical, 900 hashes equal with hostile peer, 762 messages refused
the session should have collisions: [Event { tick: 1, body1: 20, body2: 21 }, Event { tick: 262, body1: 11, body2: 13 }, Event { tick: 711, body1: 11, body2: 12 }]
test three_clients_at_100_ms_each_way ... FAILED
200 ms: repeat identical, 900 hashes equal with hostile peer, 732 messages refused
test result: FAILED. 6 passed; 1 failed; 0 ignored
```

The host itself saw three contacts and all delivery checks passed.
The test stays red. At 40 ms the worst nearby error was below 0.25 m,
so the conditional prediction change did not apply.

**Provisional choice** — Average 40 ms over five frames with a 2, 3,
2, 3, 2 tick schedule. Undo by replacing the phase calculation in
`net::line`.

**For the director** — Should all lag profiles eventually use a scene
that guarantees at least four contacts independently of input timing?

## 6. Fresh author test

**Passed.** A separate agent used the original guide, its own files
and the actual MCP server to build [Skywire](../../fixtures/skywire/).
The [transcript and findings](night-3-author/README.md) include all
32 sessions, 256 client messages, 224 responses, the original game
versions, four inspected pictures and every guide gap the author found.
This was an instruction boundary on a shared filesystem. The greeting
was corrected before the last three film captures. The game and rules
remained identical during those captures.

The first version could win the last round without either pilot moving.
The author changed the final target and kept the timing, margin and
incomplete input. Now either pilot standing still on the last round
costs the game. The archived verifier against the committed game files
gave byte-identical output to the original. The updated guide's sample
and its MCP example also ran successfully.

```text
$ cd games/skywire && python3 -B ../../docs/milestones/night-3-author/verify.py
duet          won 6   hash d6cbbff39755427d
keyboard      won 6   hash d6cbbff39755427d
amber        lost 0   hash 5f669a99a34abb69
blue         lost 0   hash 224b9a12ad31ac52
partial      lost 5   hash 81ebf45534f8e3b8
amber-finish lost 5   hash f2c24d733600ca90
blue-finish  lost 5   hash 4e7b846603b1b810
All checks passed.
$ cargo test --locked --workspace --no-fail-fast --test spread --test m4 -- --nocapture
test result: ok. 9 passed; 0 failed; 0 ignored
test skywire_needs_both_pilots_on_time ... ok
test result: ok. 6 passed; 0 failed; 0 ignored
```

[0022](../decisions/0022-author-test.md) is provisional. Replace the
recording pass-through to change isolation. Change the key table and
`movePilot` for another local control layout. Targets and timing live
in the game file and can change with the recordings.

**For the director** — No decision needed. The actions were replayed.
A human pair on a physical keyboard has yet to play the game.

## 7. Models and capsule

**Passed.** [The film](night-3-films/models.mp4) shows a rotating glTF
star and a capsule. The importer is the [static subset described in
0023](../decisions/0023-models.md). No downloads. The pinned Bevy glTF
loader was unavailable offline. The store uses the existing rmcp JSON
reader. The lock file gained one edge and no package.

![The star and the capsule at tick 0](night-3-films/models.png)

```text
$ python3 scenes/models/make.py
star.gltf: 20 faces, 60 vertices, 1560 bytes in buffer
$ eng film scenes/models.world --ticks 60 --out target/night3/models --hashes target/night3/logs/models.hash
61 pictures, mean 22.4 ms and worst 860.4 ms each, budget 40 ms: within budget
ok tick 60 hash 2aa0808de386211f
$ cargo test --locked --workspace --no-fail-fast --lib --test models --test render --test film --test play --test store -- --nocapture
7/7 film frames differ from the collider and 7/7 hashes match
test a_model_replaces_only_the_visible_collider_and_a_capsule_has_round_ends ... ok
1.model part.gltf: model scale 0.0001 outside bounds 0.01..100
1.model part.gltf: model scale outside bounds: vertex [150.0, 0.0, 0.0] beyond 100 m
1.model part.gltf: expected one connected mesh, reached 3 of 6 welded vertices, 0 unused vertices
1.model part.gltf: triangle budget exceeded: 2 triangles, limit 1
1.model part.gltf: missing normals: glTF needs a NORMAL accessor
test broken_models_are_refused_with_the_specific_import_check ... ok
test a_replaced_model_is_validated_before_sync_and_respects_fixed_values ... ok
```

The latter run had 33 passes, no failures or ignores. An independent
live edit rejected a lower triangle budget at tick 15, kept hash
`cc5a011c1ff9536b`, then accepted a changed scale with the same hash.
The capsule run with `--test rules --test store --test render` passed
38 tests. A pre-existing rule error assertion caught my changed wording.
The message now lists all three shapes and preserves the original phrase.
My initial fixed-model test compared two worlds with different director
records. It now compares the entire fixed world with its own baseline
and checks its mesh against the other world as well.

| Provisional choice | How to undo |
| --- | --- |
| Local .gltf with a sibling .recipe and hard import bounds | Replace the reader or bounds in `store::model`. |
| The host shares its asset directory on loopback | Replace the setup header in `play::together`. |
| Radius and straight length along local Y | Migrate the capsule reader, writer and script fields together. |

**For the director** — Are binary GLB, materials or multiple meshes needed
for the first production assets? The tested path uses the body's colour.

## 8. Sound

**Passed.** `sound.bell bell.wav` declares a local sample and
`world.sound("bell")` requests it. Generated two 180 ms WAVs in code.
The [playback test](../../scenes/sound/check_play.py) opened a real
window with an isolated ALSA output pipe. Frequency analysis found low,
high and both together, with no output to physical speakers. The first
capture process was killed by my process-wide file-size cap. The pipe
already limits the capture, so I removed that cap and repeated it.
An offline Cargo refresh added the approved Bevy audio edge to the lock.

```text
$ python3 scenes/sound/make.py
low 440 Hz 4320 samples
high 880 Hz 4320 samples
$ python3 scenes/sound/check_play.py
ok tick 120 hash 8a24d43852a547b9
amplitude (440 Hz, 880 Hz) [(0.0594, 0.0116), (0.0004, 0.0613), (0.0607, 0.0633)]
low, high, both verified
$ eng run scenes/sound/game.world --rules scenes/sound/rules --ticks 110 --hashes target/night3/logs/sound.hash
sound 15 low
sound 45 high
sound 75 low
sound 75 high
$ cargo test --workspace --locked --no-fail-fast --lib --test m4 --test rules --test film --test store --test play -- --nocapture
test sounds_are_listed_by_input_tick_over_cli_live_and_mcp ... ok
test a_sound_is_published_only_after_the_entire_tick_is_valid ... ok
test sound::two_plays_have_independent_pcm_cursors_of_exact_duration ... ok
```

56 passed, 0 failed, 0 ignored. An additional film listed the same cues
and matched all 91 corresponding hashes of the run. The two individual
tones must each dominate the other frequency by more than 2× and the
mixed event must have both amplitudes above 0.03.

[0024](../decisions/0024-sound.md) is provisional. Replace
`store::sound` to change the WAV subset, `render::sound` to change the
player, or the host window call in `play::together` to change routing.

**For the director** — No decision needed. Playback was measured on
Linux. The saved MP4s remain silent, with events listed separately.

## 9. Performance

**Passed.** All 13 cases on this branch at item 9 agreed across all
five runs. Ryzen 7 PRO 2700, RTX 3060 Vulkan, Linux, Rust 1.100.1,
optimized dev build. [Commands and full output](night-3-performance.txt)
include all 17 Avian timers, the rule timer when present, and hashes.
[Reproduce](night-3-perf.py) with `cargo build --locked --workspace`
and `python3 docs/milestones/night-3-perf.py`. I corrected the table
formatter's median column using the saved output.

Median of three simulation runs. Each frame is one 640×360 stage
update, draw and readback after warmup, with 60 samples per case.
No PNG or video encoding. Last columns rank individual systems in
microseconds per simulation tick. `update` is the collider tree.
`sway` is M1 with M3 rules. `peers` uses M5's four input sequences
directly without transport or the shove. `local` uses the pair's
recording. Handle and reach retain the planted defects.

| Case | Bodies | Ticks | Ticks/s | Mean ms | p95 ms | 1st µs | 2nd µs | 3rd µs |
| --- | ---: | ---: | ---: | ---: | ---: | --- | --- | --- |
| chaos | 123 | 600 | 2250.8 | 2.400 | 2.594 | relax_velocities 112.31 | solve_constraints 53.26 | update_contacts 44.49 |
| sway | 123 | 600 | 1582.9 | 2.449 | 2.639 | rules 152.24 | relax_velocities 113.20 | solve_constraints 53.84 |
| handle | 6 | 600 | 16215.0 | 2.195 | 2.286 | broad_phase 1.57 | update 1.22 | integrate_velocities 0.89 |
| reach | 6 | 600 | 18195.0 | 2.189 | 2.310 | broad_phase 1.49 | update 1.17 | integrate_velocities 0.76 |
| peers | 13 | 900 | 12674.2 | 2.271 | 2.402 | update_contacts 4.26 | relax_velocities 3.75 | broad_phase 3.69 |
| local | 4 | 600 | 6364.5 | 2.334 | 2.464 | rules 55.69 | broad_phase 3.67 | update 3.00 |
| models | 3 | 600 | 19406.8 | 2.159 | 2.268 | broad_phase 1.51 | integrate_velocities 1.43 | update 1.39 |
| chimes | 1 | 600 | 7231.6 | 2.244 | 2.357 | rules 26.02 | broad_phase 2.08 | solve_constraints 1.83 |
| chase | 7 | 420 | 5554.7 | 2.311 | 2.411 | rules 71.56 | broad_phase 2.96 | update 2.41 |
| grid | 10 | 400 | 6272.1 | 2.399 | 2.668 | rules 41.30 | broad_phase 2.52 | update 1.94 |
| topple | 11 | 400 | 5133.8 | 2.293 | 2.384 | rules 91.21 | relax_velocities 7.22 | broad_phase 5.72 |
| menu | 8 | 300 | 4445.9 | 2.290 | 2.471 | rules 68.59 | broad_phase 3.05 | relax_velocities 2.77 |
| skywire | 59 | 1080 | 3308.4 | 2.514 | 2.751 | rules 198.24 | update 7.84 | integrate_velocities 7.60 |

Across 7,700 ticks the three slowest were rules (59.495 µs/tick),
velocity relaxation (18.830) and constraint solving (9.272). These
are observed timers, not an accounting of the whole CPU or GPU.
All rates exceeded 60 ticks/s and all p95 frames were below 16.67 ms.

`cargo test --workspace --locked --no-fail-fast --lib --test m5 -- the_line_separates clients_show_the_hosts_world three_clients_at_40 --nocapture`
gave identical counts in the repeat. Framed bytes per connected second
are shown alongside submitted host payload including artificial losses.
P2 played for 15 seconds, P3 for 8 and P4 for 11. The original 200 ms
run and the 40 ms run use the same test and seeds.

| Lag | Peer | Host → client B/s | Client → host B/s | Offered B/s |
| ---: | --- | ---: | ---: | ---: |
| 40 ms | P2 | 80,186.7 | 4,833.5 | 80,523.1 |
| 40 ms | P3 | 78,592.4 | 5,176.0 | 78,503.8 |
| 40 ms | P4 | 80,863.7 | 4,644.5 | 82,848.9 |
| 200 ms | P2 | 78,204.1 | 4,678.1 | 79,575.7 |
| 200 ms | P3 | 77,992.5 | 4,959.4 | 77,931.1 |
| 200 ms | P4 | 78,277.2 | 4,405.0 | 81,760.0 |

```text
4500 byte message: Count { fast_sent: 0, fast_lost: 0, sure_sent: 1, sure_resent: 0, payload_bytes: 4500, link_bytes: 4674, packets: 8 }
$ cargo test --workspace --locked --test profile --test film --test render -- --nocapture
test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 2 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
test result: ok. 7 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out
```

[0025](../decisions/0025-profiling.md) is provisional. Remove
`cli::profile` and the read-only Lightyear packet counter to undo.

**For the director** — No decision needed. These are local results.

## 10. Standing figure

**Passed on attempt 2.** [Film](night-3-films/stand.mp4) · [tick 600](night-3-films/stand.png) · [world](../../scenes/stand.world) · [director](../../scenes/stand.director).
The floor is the only fixed body. The torso, two arms, two legs, head,
hand and loose handle are dynamic. An approved hold drives joint 26.
The handle can swivel. The legs have flat soles. Balance is passive.
Every tick counts from the first step, with 599 adjacent tick pairs
per foot. No joint touches the floor. No rule sets a pose.

```text
$ printf 'judge 600\nquit\n' | target/debug/eng live scenes/stand.world
# First attempt with the solver's default six substeps
FAIL joint_limits 25: worst 0.0149 rad at tick 8, tolerance 0.01 rad, measured at 600 of 600 ticks
FAIL foot_sliding 32: worst 0.1151 m/s at tick 20, tolerance 0.05 m/s, measured at 599 of 600 ticks
FAIL foot_sliding 33: worst 0.1137 m/s at tick 13, tolerance 0.05 m/s, measured at 599 of 600 ticks
judges: 10 pass, 3 fail
# Second attempt with 24 substeps
pass joint_limits 25: worst 0.0014 rad at tick 408, tolerance 0.01 rad, measured at 600 of 600 ticks
pass contact_distance 30: worst 0.0003 m at tick 84, tolerance 0.02 m, measured at 600 of 600 ticks
pass mesh_gaps 31: worst 0.0000 m at tick 1, tolerance 0.01 m, measured at 600 of 600 ticks
pass foot_sliding 32: worst 0.0252 m/s at tick 13, tolerance 0.05 m/s, measured at 599 of 600 ticks
pass foot_sliding 33: worst 0.0278 m/s at tick 13, tolerance 0.05 m/s, measured at 599 of 600 ticks
judges: 13 pass, 0 fail
ok tick 600 hash 563c927f1f21bc6a
$ cargo test --locked --workspace --test store --test judges --test m4 --test m1 --no-fail-fast -- --nocapture
minimum torso y 1.15962, maximum horizontal drift of a leg 0.04127 m
control FAIL contact_distance 30: worst 1.2053 m at tick 78, tolerance 0.02 m, measured at 120 of 120 ticks
$ target/debug/eng film scenes/stand.world --ticks 600 --out target/night3/stands/full --hashes target/night3/logs/stand-view-hash.txt
601 pictures, mean 9.7 ms and worst 626.6 ms each, budget 40 ms: within budget; drawn by NVIDIA GeForce RTX 3060 (Vulkan, 610.57.04)
ok tick 600 hash 563c927f1f21bc6a
$ python3 docs/milestones/night-3-perf.py stand
| stand | 9 | 600 | 4598.0 | 2.218 | 2.278 | relax_velocities 23.83 | integrate_velocities 14.62 | solve_constraints 11.33 |
```

44 tests passed, including a negative control without the drive. The
camera moved to show the second arm in the film. The six-frame camera
preview exceeded the average film budget during shader warmup. The
full run passed. I also fixed replay of a capsule shape edit found
while testing the arm, with a round-trip test.

[0026](../decisions/0026-physical-hold.md) is provisional. Remove
`30.drive` to release the hold and `world.substeps` to restore the
default solver cost. Both leave the same judges in place.

**For the director** — Is 4.1 cm of cumulative drift over ten seconds
acceptable for standing? The current instantaneous speed judge passes.
The standing result qualifies for item 17.

## 11. Decision queue

**Passed.** The [scripted MCP agent](night-3-reach.py) filed [both known
fixes](../../review/queue/faabd8594fbb4923.json). No world or director
file changed. No preference or approval was made in this repository.
The control still exceeded the shoulder limit by 0.1284 rad over
ticks 301–600. Each trial used the existing edit settle window,
measuring 270 ticks and 269 pairs for sliding.

```text
$ python3 docs/milestones/night-3-reach.py
option 1 Raise the handle 22 cm
~ 5.position 0.3 1.5 0.6 -> 0.3 1.72 0.6
pass contact_distance 30: worst 0.0050 m at tick 523, tolerance 0.02 m, measured at 270 of 300 ticks
option 2 Let the shoulder bend to 0.5 rad
~ 20.limits -2 0.1 -> -2 0.5
pass contact_distance 30: worst 0.0052 m at tick 333, tolerance 0.02 m, measured at 270 of 300 ticks
queue faabd8594fbb4923
2 passing options, no edits applied
ok tick 300 hash 2a248c84bdf64cdc
Both fixes filed. Same tick, hash and files. No decision requested.
$ cargo test --workspace --locked --test m4 --test m5 --test store --no-fail-fast -- m4_ m5_a_review reach_fixes invalid_set live_and_mcp_review the_director_can_decide --nocapture
MCP and live filed the same 93334004ee5c224a, 6/6 twice, original world unchanged, test choice recorded once
test the_agent_files_both_reach_fixes_and_does_neither ... ok
test an_invalid_set_of_options_cannot_leave_a_partial_queue ... ok
test m5_a_review_page_holds_the_change_both_drawn_films_and_the_judges_numbers ... ok
```

11 selected tests passed. The two processes in a disposable project use
`test.world`, so their ID differs from the real one. A Node check of the
page script with a test DOM and a real loopback server printed
`2 options rendered, escaped closing script, option 2 saved, no change to file or film decision`.
A second click, invalid number, wrong page ID and tampered evidence
were refused. Reopening review showed the saved test preference.

[0027](../decisions/0027-decision-queue.md) is provisional. Disconnect
the queue command and page section to undo without changing film IDs.

**For the director** — Which reach fix should be used? Open the local
URL printed by `review 60` in `eng live scenes/m4_reach.world` and use
the decision queue. A choice records the preference without applying it.

## 12. Scale test

**Passed locally and in hosted CI.** 5,000 is the largest
tested world sustaining 60 simulation ticks/s. It averaged 106.1
ticks/s even in the slowest run. Each size uses 600 ticks and 60
uniformly sampled 640×360 frames. [Full output](night-3-scale.txt)
includes individual timers. Hardware and method are the same as item 9.

| Moving | Low ticks/s | Median ticks/s | Mean frame ms | p95 frame ms | Final hash |
| ---: | ---: | ---: | ---: | ---: | --- |
| 500 | 1,019.7 | 1,057.0 | 2.828 | 2.911 | `014bb599b4dc686d` |
| 2,000 | 270.7 | 272.9 | 4.811 | 5.019 | `4bb30f500f130696` |
| 5,000 | 106.1 | 106.4 | 13.119 | 16.338 | `86cbbf101f110413` |

At 5,000, one median simulation tick plus one mean synchronous
readback costs about 22.5 ms. Only 2,000 of these sizes fits both
operations in 16.67 ms if run serially. The three costliest measured
systems were velocity relaxation, integration and constraint solving.

```text
$ cargo test --workspace --locked --test scale -- --nocapture
# First fixture, drift too slow to keep all bodies awake
500 bodies, tick 32, body 11 stopped moving or became invalid
# Drift increased from 0.12 to 0.30 m/s, same checks
500 bodies moving for all 600 ticks, 250 pairs touched, 601 hashes equal, last 014bb599b4dc686d
2000 bodies moving for all 600 ticks, 1000 pairs touched, 601 hashes equal, last 4bb30f500f130696
5000 bodies moving for all 600 ticks, 2500 pairs touched, 601 hashes equal, last 86cbbf101f110413
$ python3 docs/milestones/night-3-perf.py 500 2000 5000
simulation 600 ticks low 106.1 median 106.4 high 106.6 ticks/s hash 86cbbf101f110413
$ for size in 500 2000 5000; do target/debug/eng run target/scale/$size.scene --ticks 600 --hashes target/night3/scale-cli/$size.txt; done
$ python3 scenes/compare_scale.py target/scale target/night3/scale-cli
500 bodies, all 601 hashes match across 2 traces
2000 bodies, all 601 hashes match across 2 traces
5000 bodies, all 601 hashes match across 2 traces
```

The two local simulations agreed with a third process running the CLI.
CI uploads all nine traces and calls the comparator even after an
unrelated failure. I checked the workflow YAML and injected a mismatch
into a disposable copy. It identified tick 417, rejected a truncated
trace and failed on a missing trace.

After the push, the [hosted comparison](https://github.com/obsessixnv/auteur/actions/runs/48965784158/job/150609442914)
passed on all nine traces. I also downloaded the three artifacts and
compared them with the original local files.

```text
$ python3 scenes/compare_scale.py target/scale-ci
500 bodies, all 601 hashes match across 3 traces
2000 bodies, all 601 hashes match across 3 traces
5000 bodies, all 601 hashes match across 3 traces
$ python3 scenes/compare_scale.py target/scale target/night3/hosted/scale/scale-*
500 bodies, all 601 hashes match across 4 traces
2000 bodies, all 601 hashes match across 4 traces
5000 bodies, all 601 hashes match across 4 traces
```

[0028](../decisions/0028-scale.md) is provisional. Disconnect the scale
fixture and the matrix comparison to undo.

**For the director** — No decision needed.

## 13. Smaller network messages

**Bandwidth and distance checks passed. The existing 100 ms event
requirement failed a third time.** I left it failing and moved on.
[Raw readings](night-3-network.txt) include packet counts, samples,
error and each client's upstream traffic. Same counter as item 9.
The 500-body test has three clients on 40 ms links for 10 seconds.
The other rows use M5's join and leave schedule. Units are bytes per
client per connected second. Downstream savings are relative to text.

| Test | Peer | Text 60 Hz ↓ | Binary 60 Hz ↓ | Binary 30 Hz + events ↓ | Saved ↓ | Before → after ↑ |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| 40 ms | P2 | 80,186.7 | 14,431.2 | 7,738.0 | 90.4% | 4,833.5 → 5,016.3 |
| 40 ms | P3 | 78,592.4 | 14,236.4 | 7,841.6 | 90.0% | 5,176.0 → 5,341.2 |
| 40 ms | P4 | 80,863.7 | 15,094.7 | 8,175.9 | 89.9% | 4,644.5 → 4,825.2 |
| 200 ms | P2 | 78,204.1 | 14,377.7 | 7,713.9 | 90.1% | 4,678.1 → 4,835.5 |
| 200 ms | P3 | 77,992.5 | 14,795.8 | 8,093.5 | 89.6% | 4,959.4 → 5,120.9 |
| 200 ms | P4 | 78,277.2 | 15,022.1 | 8,173.6 | 89.6% | 4,405.0 → 4,569.8 |
| 500 bodies | P2 | 3,195,409.3 | 803,792.3 | 458,717.4 | 85.6% | 3,518.1 → 3,703.4 |
| 500 bodies | P3 | 3,166,908.9 | 795,253.2 | 460,075.1 | 85.5% | 3,539.4 → 3,707.1 |
| 500 bodies | P4 | 3,178,797.4 | 795,582.7 | 455,650.4 | 85.7% | 3,551.8 → 3,724.7 |

No quantization. One changed f32 at a small ID costs 7 bytes above
the 30-byte header. The host can share a confirmed state among peers.
A unit test caught a 65th retained sample and the host now counts
the current sample toward the 64-tick bound. Loss, reordering,
truncation, signed zero, additions, removals and refresh all passed.

At 60 Hz the errors matched text. The first 30 Hz trial reached
0.087615 m for another body at 40 ms. I kept the original 0.05 m
limit and five-tick buffer. An immediate sample at contact and at most
two ticks of velocity extrapolation on underrun brought that to 0.043021 m.
Inputs, physics and events still run at 60 Hz. The final state is also
sent on odd local ticks. The 500-body run averaged 34.8–34.9 samples/s
and M5 about 30/s. Frequent game edits can cost more.

| Lag | Other m | Own alone m | Own near m | Own shoved m | Contact events |
| --- | ---: | ---: | ---: | ---: | ---: |
| Limit | 0.05 | 0.05 | 1.25 | 1.50 | ≥4 |
| 40 ms | 0.043021 | 0.045908 | 0.156618 | 0.305825 | 4 |
| 100 ms | 0.039089 | 0.042194 | 0.450874 | 0.418503 | **3** |
| 200 ms | 0.021410 | 0.035908 | 0.974466 | 0.707744 | 4 |

The 100 ms trial sent 7,682–8,145 B/s downstream. The text run
at that lag predates the counters. The two item 5 attempts and
this binary run agree about the three collision ticks. Each lag
repeated identically with all 900 host hashes unchanged by the
extra peer. The 500-body test peaked at 0.001514 m for others and
0.061115 m for own vs its 0.25 m budget.

```text
$ cargo test --workspace --locked --lib --test m5 --test traffic --test link --test play --no-fail-fast -- --nocapture
test state::tests::lost_and_reordered_samples_do_not_poison_a_later_delta ... ok
perfect link: 231 compared, worst 0.00028324794 m
100 ms: repeat identical, 900 hashes equal with hostile peer, 762 messages refused
the session should have collisions: [Event { tick: 1, body1: 20, body2: 21 }, Event { tick: 262, body1: 11, body2: 13 }, Event { tick: 711, body1: 11, body2: 12 }]
test three_clients_at_100_ms_each_way ... FAILED
test three_views_of_five_hundred_moving_bodies ... ok
$ python3 target/night3/play-odd.py
outcome won 2
ok tick 121 hash 272469b92e61fba9
outcome won 2
ok tick 121 from host
```

23 passed, one failed. [0029](../decisions/0029-binary-state.md)
is provisional. Set the interval to 1 to restore 60 Hz. Revert the
wire format on both ends together to return to the text baseline.

**For the director** — The event-count question from item 5 still stands.

## 14. Pointer and interface parts

**Passed.** [Menu film](night-3-films/menu.mp4) · [editing a name](night-3-films/menu.png) · [input log](../../fixtures/menu/pointer.log) · [author guide](../game-author.md#pointer-buttons-and-text).
Click a caption or its switch, type a profile name and click Done.
The original keyboard test still closes with one switch on.
A window running the pointer log, its recorded replay and the film
all end at the same hash. Ordered synthetic window events test clicks
across a frame with no simulation tick. No human mouse trial.

```text
$ cargo test --workspace --locked --lib --test rules --test render --test spread --test play --bin eng --no-fail-fast -- --nocapture
test menu_clicks_buttons_and_switches_and_edits_a_name ... ok
test controls_use_one_players_edges_and_survive_a_snapshot_between_characters ... ok
test host::missing_input_carries_the_stick_and_pointer_but_never_a_click_or_text ... ok
57 passed, 0 failed
$ target/debug/eng play games/menu/game.world --rules games/menu/rules --inputs games/menu/pointer.log --for 150 --record target/night3/menu-play.log
outcome done 2
ok tick 150 hash 9d4b4939f74fe262
$ printf 'step 150\nstatus\nquit\n' | target/debug/eng live games/menu/game.world --rules games/menu/rules --inputs target/night3/menu-play.log
value hints 1
value letters 5
value music 0
value sound 1
outcome done 2
ok tick 150 hash 9d4b4939f74fe262
$ python3 docs/milestones/night-3-perf.py menu
simulation 300 ticks low 3721.3 median 5276.3 high 5305.5 ticks/s hash 9d4b4939f74fe262
render 60 frames mean 7.075 p95 2.741 ms 640x360 NVIDIA GeForce RTX 3060 (Vulkan, 610.57.04)
rules 125.302 us/tick
broad_phase 2.759 us/tick
update 2.388 us/tick
```

[0030](../decisions/0030-pointer.md) is provisional. To undo, revert
the controls and menu together. The same screen coordinates apply to
all sizes, the field is one line, and the existing display alphabet
maps unsupported glyphs to a question mark.

**For the director** — None.

## 15. Second spread test

**Passed with zero required core changes.** [How to play](../../fixtures/SPREAD.md) · [all outcomes](night-3-spread.txt) · [timings](night-3-games-performance.txt).
The test runner lives outside the crates. It starts two processes per
scenario and compares their full output. The three generators reproduced
21 files byte for byte.

| Film | Test | Performance in ticks/s and mean frame ms | Slowest three systems in µs/tick |
| --- | --- | ---: | --- |
| [Hoist](night-3-films/hoist.mp4) | Both players grip one crate. Each contributes one axis. Either alone leaves it still. A collision loses. | 4,917 / 6.84 | rules 93.11, broad phase 4.39, tree update 3.56 |
| [Crossfade](night-3-films/crossfade.mp4) | Read all 64 positions after each move. Each press flipped one complete row and column, exactly 15 tiles. All 64 changed during the solve. | 4,343 / 7.07 | rules 78.61, velocity integration 18.29, tree update 10.32 |
| [Echo](night-3-films/echo.mp4) | Answer eight generated pitches. Both timing edges win. One tick early, one late or the wrong note loses. The demo mixes 16 sound events into the film outside the engine. | 5,267 / 6.90 | rules 61.97, broad phase 4.10, tree update 2.55 |
| [Sift](night-3-films/sift.mp4) | All 512 pieces moved a metre in the first second, crossed the rim and left the scene. The player sorted 64 gold and no blue. Staying still scored −80. | 1,535 / 7.24 | rules 218.33, velocity integration 94.17, tree update 43.90 |

The frame means include a long first draw of the controls. The 95th
percentiles range from 2.48 to 3.17 ms. Sift starts at 514 bodies and
finishes at two. The profiler reports the end count. Live status counts
the bodies in the file, so the test queries all 512 removed IDs directly.

```text
$ git diff --exit-code 4a382e5 -- crates
$ git ls-files --others --exclude-standard crates
$ cargo build --locked --workspace --bin eng
$ python3 games/spread2.py
hoist/duet tick 300 won 634 82e10191212dfc3e twice
crossfade/solve tick 260 won 10 1f24839d93c3bc6a twice
echo/perfect tick 420 won 8 7ef0d59db15419fc twice
sift/harvest tick 480 won 64 14f55939cf3453de twice
4 games, 17 scenarios, 34 processes. All outcomes and replays agree.
$ python3 games/echo/demo.py
target/echo-demo/echo.mp4 16 events
$ python3 docs/milestones/night-3-perf.py hoist crossfade echo sift
Slowest over 1460 ticks
rules 122.736 us/tick
integrate_velocities 35.161 us/tick
update 17.735 us/tick
```

The first two-window Hoist demo missed a gate when the guest's turn
arrived 20 ticks later than in the offline solution. The next demo
paused between gates. Both windows reported `won 369` at tick 600.
Both combined logs, including the loss, replayed to the host's hashes.

```text
$ eng host games/hoist/game.world --rules games/hoist/rules --inputs games/hoist/host.log --port 0 --for 600
listening 127.0.0.1:44327
outcome won 369
ok tick 600 hash 7c0dd213b25bd358
$ eng join --port 44327 --inputs games/hoist/guest.log
outcome won 369
ok tick 600 from host
```

[0031](../decisions/0031-second-spread.md) is provisional.
Move the runner and update the one CI step to undo its placement.

**For the director** — None.

## 16. Highlight film

**Passed.** [Five-second film](night-3-films/topple-highlight.mp4) · [recorded inputs](../../fixtures/topple/session.log) · [before](night-3-films/topple-350.png) · [fall](night-3-films/topple-395.png) · [after](night-3-films/topple-425.png).

A real play window recorded 840 ticks, including five seconds of quiet
before the original Topple inputs. Body 105 starts at 2.8 m. It was still
at 2.796 m at tick 350 and down to 0.881 m at tick 425. The selected
view includes both. All 300 frame hashes match the corresponding full
run. The first 300 ticks would have missed the entire fall.

```text
$ target/debug/eng highlight games/topple/game.world --inputs games/topple/session.log --rules games/topple/rules --out target/night3/highlight --hashes target/night3/highlight.hashes
recording 840 ticks hash b88c1607204771f7
highlight ticks 337 to 636 inclusive, 300 frames, view 50
28 new contacts, fastest body mean 9.523 m/s, peak 19.836 m/s
300 pictures, mean 9.7 ms and worst 711.2 ms each, budget 40 ms: within budget
ok tick 636 hash 63091abd8e2307d4
$ ffprobe -v error -show_entries stream=codec_name,avg_frame_rate,nb_frames,duration -of default=nw=1 target/night3/highlight/film.mp4
codec_name=h264
avg_frame_rate=60/1
duration=5.000000
nb_frames=300
$ cargo test --workspace --locked --bin eng --test film --test play --no-fail-fast -- --nocapture
test a_highlight_needs_five_seconds_and_a_known_recording_length ... ok
test the_highlight_of_a_recording_contains_the_fall_at_the_original_ticks ... ok
14 passed, 0 failed
```

[0032](../decisions/0032-highlights.md) is provisional.
Replace `best` in the highlight module to change equal weighting
of contact starts and motion. The earliest window wins a tie.

**For the director** — None.

## 17. Five steps

**Passed on attempt 1.** [Two-view film](night-3-films/walk.mp4) · [left up](night-3-films/left.png) · [right up](night-3-films/right.png) · [test and replay](../../scenes/walk/) · [all measurements](night-3-walk.txt).

The same rig as item 10 took five short rocking steps in 21 seconds.
The torso advanced 20.411 cm. No body was teleported. The controller
uses velocity commands on the seven body parts. It leaves the handle
free on the director's grip. No ground joint, pose edit or settling
interval. The two support checks counted an active ground contact
on every tick and at most 1.466 mm of horizontal stance drift.

| Foot | Lift tick | Land tick | Peak clearance in cm | Foot advance in cm |
| --- | ---: | ---: | ---: | ---: |
| 15 | 51 | 200 | 3.719 | 4.513 |
| 16 | 305 | 452 | 3.732 | 9.014 |
| 15 | 557 | 704 | 3.729 | 8.997 |
| 16 | 809 | 956 | 3.734 | 9.022 |
| 15 | 1061 | 1208 | 3.729 | 8.987 |

The original standing test still requires both feet down. The new
walking test checks actual sliding on all consecutive contact ticks
and both sole heights every tick. It uses the standing 1 cm ground
tolerance against zero during stance and the intended arc during
swing. Worst height errors were 1.1 and 1.4 mm. The motors have no
force limit. This shows a prescribed gait on a flat floor only.

```text
$ cargo test --workspace --locked --test walk --test judges --test rules -- --nocapture
34 passed, 0 failed
minimum torso y 1.15983, up 0.98721, handle y 1.25259, support gap 0.000000 m, stance drift 0.001466 m, support contacts 1260/1260
$ printf 'judge 1260\nstatus\nquit\n' | target/debug/eng live target/walk/walk.world --rules scenes/walk/rules
pass foot_sliding 32: worst 0.0340 m/s at tick 44, tolerance 0.05 m/s, measured at 813 of 1260 ticks
pass foot_sliding 33: worst 0.0459 m/s at tick 798, tolerance 0.05 m/s, measured at 963 of 1260 ticks
judges: 11 pass, 0 fail
ok tick 1260 hash 3cd9f7a8a6f7cda9
$ python3 docs/milestones/night-3-perf.py walk
| walk | 9 | 1260 | 2931.2 | 2.335 | 2.455 | rules 112.13 | relax_velocities 21.68 | integrate_velocities 15.63 |
```

[0033](../decisions/0033-angular-velocity.md) and [0034](../decisions/0034-walking.md) are provisional.
Undo the gait by omitting the walking rules and returning to the
standing fixture. Undo the angular command by reverting its script binding.

**For the director** — None.

## 18. Asset recipes

**Passed.** [Recipes and rebuilt files](../../scenes/recipes/) · [film](night-3-films/recipes.mp4) · [frame](night-3-films/recipes.png).
The built-in `shapes` provider turns `star N`, `crystal N` or `prism N`
into a single glTF. No outside calls, account or new package.
The already approved libm pin is shared with the script runtime.
The earlier `fixture` metadata still denotes an import, with its own
Python generator. Only `shapes` can run through the engine.

Tests rebuilt all three from bare recipes, replaced truncated outputs
and checked exact file bytes. A different seed or prompt changed the
vertices. Bad input, an unknown provider, a low triangle budget, excess
scale and a symlink destination all left the previous files intact.

```text
$ for file in scenes/recipes/*.recipe; do target/debug/eng rebuild "$file"; done
rebuilt scenes/recipes/crystal.gltf triangles 18 hash 250ee3b36414bb53
rebuilt scenes/recipes/prism.gltf triangles 24 hash 1d04230bdce5abc6
rebuilt scenes/recipes/star.gltf triangles 28 hash 0307688d6d33d885
$ cargo check --locked -p store
Finished `dev` profile [optimized + debuginfo] target(s) in 29.67s
$ cargo test --workspace --locked --test recipes --test models --test film --test render --no-fail-fast -- --nocapture
test the_three_local_shapes_rebuild_byte_for_byte_from_recipes_alone ... ok
test bad_recipes_refuse_the_build_and_leave_the_last_file_intact ... ok
19 passed, 0 failed
$ python3 docs/milestones/night-3-perf.py recipes
| recipes | 4 | 600 | 18130.2 | 2.299 | 2.415 | integrate_velocities 2.10 | broad_phase 1.80 | update 1.72 |
```

[0035](../decisions/0035-shapes.md) is provisional.
Remove the rebuild command and provider to undo. Saved glTF files
stay readable.

**For the director** — None.

## 19. Housekeeping

**Passed.** [New reader walkthrough](../../README.md) · [agent guide](../../AGENTS.md) · [decision index](../decisions/README.md).
The walkthrough starts with a windowless recording. It covers play,
two windows, the director's review and the known red check. The guide
tracks the actual stack, responsibilities of the eight crates, nine
games, current milestone checks and the human decision still pending.
The index covers each numbered file present at this step. One link
from the current network design to the original experiment was broken
and is now repaired.

```text
$ printf 'step 400\nstatus\nquit\n' | target/debug/eng live games/topple/game.world --rules games/topple/rules --inputs games/topple/strong.log
outcome won 3
ok tick 400 hash 108ea1b9793880f0
$ target/debug/eng highlight games/topple/game.world --rules games/topple/rules --inputs games/topple/session.log --out target/highlight
highlight ticks 337 to 636 inclusive, 300 frames, view 50
ok tick 636 hash 63091abd8e2307d4
$ python3 target/night3/check-docs.py
35 numbered decisions, 35 one-line entries in order
186 local links verified across 42 documents
8 workspace crates, 9 games, versions agree
```

No new design decision. The link and version checks ran locally.
I used the existing local toolchain and installed packages for the
walkthrough. A fresh install was outside the offline run.

**For the director** — None.

## 20. Linux and Windows CI artifacts

**Passed on both native runners at `0d4bb01`.** [Linux download](https://github.com/obsessixnv/auteur/actions/runs/48967345607/artifacts/16613479996) · [Windows download](https://github.com/obsessixnv/auteur/actions/runs/48967345607/artifacts/16614182098) · [run details](https://github.com/obsessixnv/auteur/actions/runs/48967345607).

The [workflow](../../.github/workflows/ci.yml) defines independent
release builds for x86-64 Linux and Windows. The artifacts are
`eng-linux-x86_64` with a tarball preserving execute permission and
`eng-windows-x86_64` with `eng.exe`. Each runner checks the actual
program before upload. A missing file fails the job. The existing
test jobs still run, including the failing 100 ms check.

The local Linux build used the repository's cached V8 library after
checking its SHA-256. I ran the workflow's shell block with the Linux
matrix values. The extracted executable matched the build byte for
byte. The [build guide](../../BUILD.md#use-a-ci-build) covers extraction
and the matching checkout for TypeScript rules.

```text
$ cargo build --locked --release -p cli --bin eng
Finished `release` profile [optimized] target(s) in 5m 21s
$ python3 -u target/night3/check-eng-ci.py linux
ci.yml: 2 existing jobs unchanged, 2 independent native builds, read-only repository access, upload paths verified
bash -n: packaged-program checks parsed
outcome won 3
ok tick 400 hash 108ea1b9793880f0
archive: eng 0o755 207599824 bytes
601 hashes matched, final tick and hash 600 bde7fe51b1c2f508
original and unpacked executable sha256 0ea7827f741290cb2996f00495ab58feb9f2be404db10c6cf66c2fba27f6f33a
target/eng-linux-x86_64.tar.gz sha256 425fa6f15f8cb1f886d42cadfd3a0b0e32669f1f690bd1b7e2327ef02bf37ed2
$ cargo tree --locked --offline -p cli --target x86_64-pc-windows-msvc
error: failed to download `clipboard-win v5.5.0`
Caused by:
  attempting to make an HTTP request, but --offline was specified
$ cargo test --locked --workspace --bin eng --test m1 -- --nocapture
test result: ok. 6 passed; 0 failed; 0 ignored
test result: ok. 5 passed; 0 failed; 0 ignored
$ cargo test --locked --workspace --all-targets --no-run
Finished `test` profile [optimized + debuginfo] target(s) in 57.48s
36 test executables
$ cargo clippy --locked --workspace --all-targets
Finished `dev` profile [optimized + debuginfo] target(s) in 8.98s
```

Formatting passed. Clippy reported the same three warnings as item 1.
The local workflow check used an installed YAML parser and Bash.
The machine has only the Linux Rust target, and the offline cache
lacks the locked Windows clipboard crate. I checked the XInput DLL
import against the pinned Windows bindings. No Windows program ran.
This was the offline check before the branch push.

### Hosted follow-up

The director requested the branch on the remote. The [first run](https://github.com/obsessixnv/auteur/actions/runs/48965784158)
at `2a90592` saved the Linux executable. Linux and macOS both reproduced
the 100 ms contact count from item 5. The Linux runner had no graphics
adapter. Neither runner opened play windows. The local window and film
evidence still applies.

The Windows release passed the trace comparison and produced the correct
Topple outcome, then aborted on exit. The upload was correctly blocked.
The debug check also exited during the first Hoist scenario. Topple is
from the original spread. The same problem occurs without any second
spread feature. The fix is to clean up the script timer as the last V8
context drops, before the OS tears down the other threads. The deadline
and reload behavior are unchanged. No game code or assertion changed.

```text
# Windows release, first attempt
thread 'main' (9128) panicked at .../library/std\src\thread\lifecycle.rs:230:14:
threads should not terminate unexpectedly
outcome won 3
ok tick 400 hash 108ea1b9793880f0
# Local regression before the change
test budget::the_last_context_joins_the_worker_before_thread_exit ... FAILED
worker survived the last context
# After the change
$ cargo test --workspace --locked --lib --test rules --test m3 --test m4 --test spread --test math --no-fail-fast -- --nocapture
test budget::the_last_context_joins_the_worker_before_thread_exit ... ok
rule "endless" exceeded its 250 ms budget
64 passed, 0 failed, 0 ignored
$ python3 games/spread2.py
4 games, 17 scenarios, 34 processes. All outcomes and replays agree.
$ python3 -u target/night3/check-eng-ci.py linux
outcome won 3
ok tick 400 hash 108ea1b9793880f0
601 hashes matched, final tick and hash 600 bde7fe51b1c2f508
```

On the [next run](https://github.com/obsessixnv/auteur/actions/runs/48967345607),
the [Linux](https://github.com/obsessixnv/auteur/actions/runs/48967345607/job/150610040604)
and [Windows](https://github.com/obsessixnv/auteur/actions/runs/48967345607/job/150610040894)
jobs matched all 601 physics hashes, won Topple and exited cleanly.
Windows also passed the full four-game check. The original 100 ms
contact threshold remains in place and the overall workflow is red.

```text
outcome won 3
ok tick 400 hash 108ea1b9793880f0
Artifact eng-linux-x86_64 has been successfully uploaded! Final size is 49631038 bytes. Artifact ID is 16613479996
Artifact eng-windows-x86_64 has been successfully uploaded! Final size is 39797901 bytes. Artifact ID is 16614182098
```

All three runners reported `4 games, 17 scenarios, 34 processes. All outcomes and replays agree.`
The [scale comparison](https://github.com/obsessixnv/auteur/actions/runs/48967345607/job/150615683367)
also passed again. Linux and macOS both stopped at the unchanged
100 ms failure. The [Windows test run](https://github.com/obsessixnv/auteur/actions/runs/48967345607/job/150610040878)
stopped earlier, in the original spread and the pointer menu check.

```text
grid solve.log: `eng live` did not end in 120s
outcome won 12
ok tick 400 hash e0a439fd765f2370
menu pointer.log: `eng live` did not end in 120s
field profile "ROMAN" focused false
ok tick 102 hash 38d0d36a1fc9adbc
test result: FAILED. 5 passed; 2 failed; 0 ignored; 0 measured; 0 filtered out; finished in 120.02s
```

Both programs printed the expected replies. Neither closed both pipes
within the limit. The earlier [main commit](https://github.com/obsessixnv/auteur/commit/14e016b64a64ea93095e255904c1fe533a04bb63)
records intermittent Windows exit hangs. These logs do not establish
the cause. The tests and 120-second limit remain in place. The Windows
test job did not reach the 100 ms network case on this run.

I downloaded both CI archives, verified each digest against GitHub and
checked the enclosed files. These are run artifacts with normal expiry.
No release was published.

| Archive | Contents | ZIP SHA-256 |
| --- | --- | --- |
| Linux | `eng-linux-x86_64.tar.gz` containing a 207,550,504-byte x86-64 ELF `eng`, mode 0755 | `34cec3762353d439c8d6dab3a607d9f78aa7773ff97499cf5a00e72c2b686c96` |
| Windows | 116,193,792-byte x86-64 PE `eng.exe` | `d37b43ecd8be0d449c2f6a036a6c6e781291258a68aa69972bce7d89f1ca248d` |

The [watchdog lifetime](../decisions/0017-rule-guard.md#windows-shutdown)
is provisional. Replace its owner in `script::budget` and `V8` to undo.

[0036](../decisions/0036-ci-artifacts.md) is provisional.
Remove the `build-eng` job to undo the packaging choice. The direct
DLL import can be replaced inside `play::controller`.

**For the director** — None.
