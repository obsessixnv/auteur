# M5 report: review surface and two peers

Date: 2026-12-10. Pass test (AGENTS.md): "The director approves a change from a film alone, and two simulated peers agree on one event under 200 ms of simulated lag."

## Pass test

| Half | Result |
| --- | --- |
| The director approves a change from a film alone | **Waiting for the director.** The film is made and published; the approval is the director's to give. See "The film" |
| Two simulated peers agree on one event under 200 ms of simulated lag | **Pass.** `m5_two_peers_agree_on_one_event_under_200_ms_of_lag` (crates/net/tests/m5.rs) |

## Two peers

World: `scenes/m5_peers.scene`, a ball that the input pushes and two boxes in its way. The host runs alone for a second; the client then joins, gets the state, runs ahead, and from tick 150 pushes the ball for half a second. Lag: 12 frames = 200 ms each way.

```
event: bodies 10 and 20 touch at tick 221. Host's world had it in frame 220; the client's own
world had it in frame Some(204); the host's word reached the client in frame 232
the client's ball first moved in frame 136
```

| Checked | Number |
| --- | --- |
| Every line, both ways, was handed over 12 frames after it was sent | all of them |
| The ball touches the box once on the host | tick 221 |
| The client holds the same events at the same ticks in the same order | equal lists |
| The client's own world had the event before the host's world | frame 204 against 220 |
| The host's word for it reached the client 200 ms after the host had it | frame 232 |
| The local player's ball moved in the client's world while the host was still more than the lag before the input's tick | frame 136 |
| Ticks where the client had another input, hash or event than the host | 0 |
| The hash the client had for a tick before the host ran it, against the host's hash, compared outside both peers | equal at more than 250 ticks, the event's tick among them |
| Times the state was sent | 1, to join |

Second test, `m5_when_the_client_is_wrong_the_hosts_state_stands`: a client that runs only 4 ticks ahead. Its inputs reach the host late (8 of them); the host applies them when they come; the client finds its own world wrong (2 times), takes the host's state each time (3 with the join), and ends with the host's events and no others. The ball then hits the box at tick 513, not 221: the host's timeline is the one that counts.

How it is built, what Lightyear is used for, how the lag is simulated and the limits: decision 0010.

## The film

`eng review <old world> <new world> --ticks N --out page.html [--judge-from T] [--every K]` makes one HTML file: the world before and after the change, each drawn by the engine's renderer (F2) from the same view, played side by side on one clock, with the changed values, the judges' numbers for both, and Approve and Reject buttons that make one line for the record:

```
approved review af453c6291af0c11: 1 changed value, world hashes ... -> ...
```

The review ID is a hash of both runs, every picture shown, and the change. The page holds its pictures; it loads nothing but fonts.

The film of the M4 handle fix (`22.anchor2 0 0.3 0 -> 0 0.03 0`, 360 ticks, judges from tick 121) is published for the director: https://claude.ai/artifact/RHaTLffzW6vVKd3EVMbMxo

Test: `m5_a_review_page_holds_the_change_both_drawn_films_and_the_judges_numbers` (crates/cli/tests/m5.rs) checks that the page holds the change, 121 drawn pictures per side, the judges' lines, and that two pages of one change are the same file.

## What else was built on the way (asked for by the director)

- Tolerances and fixed marks in a director's file; a judge report fails on any tolerance that differs from the approved value (decision 0008).
- "No evidence" for a judge with no measured tick; sliding from positions, not reported velocity; why a resting body reports 0.7 rad/s (decision 0009).
- Script math through libm, the same bits on three systems (decision 0006).
- Cold fork and the settle window of 30 ticks (decision 0002).
- Off-screen rendering and films (docs/milestones/f2-report.md).

## Needs the director

1. **Watch the film and approve or reject it.** That is the first half of the pass test.
2. Decision 0010, three points: Lightyear only for link, connection and messages; the lag waited out above Lightyear (or approve `crossbeam-channel` and `bytes` to put it below); 200 ms taken as each way.
3. Two peers that each drive a body need inputs per body in the kernel. Not done: it changes M1's input log.

## Limits

- `eng review` is a command of the CLI only. It is not a command of `eng live` or `eng mcp`.
- A review page needs a graphics adapter to be made; on a machine with none the command says so and the test skips itself with a message.
- A review page of 360 ticks is about 7 MB.
- The limits of the two peers are in decision 0010.
