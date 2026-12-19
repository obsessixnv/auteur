# 0269 · Author a recording from a policy

Provisional, chosen unattended on 19 December 2026.

Two game authors needed takes that depend on the game's own state and
could not open a window. One wrote a 129-line Node copy of the world
API to run a card-choosing rule outside the engine. The other planned
a walk leg by leg with `./game moment`, replaying from tick 0 after
each leg. A 3,700-tick route took about 100 seconds. A copy of the
world is a second source of truth. Replaying a prefix per decision
grows with the square of the route.

## What existed

[`player-mcp --watch`](../../authoring/player.py) already holds one
headless campaign open on the real engine and rules, returns selected
values and body poses after each move and verifies the log by replay.
It was built for a [measured playtest](0262-player-pad.md). It speaks
MCP, so a script must act as a client. It accepts physical keys, sticks
and mouse counts, mapped by the game's `play.keys`. The walking game
steers with `turn=N`, which has no key. The card game binds no keys at
all. Neither author could have produced their takes with it.

## The command

`./game drive --policy FILE --ticks N [--out LOG] [--watch LIST]
[--every K] [--timeout S]` lives in [the launcher](../../authoring/drive.py).
It starts the existing `eng player --render state` session and gives it
a generated key table instead of `play.keys`. Every action the
[rule index](../../authoring/index.py) finds, plus the names in the
policy's `ACTIONS`, gets a private key for player 1. The first valued
control takes the relative `mouse_dx` binding and the second `mouse_dy`.
These pass any whole number per tick unchanged. Other seats and further
valued controls get a key per player, action and value. A new binding
restarts the engine with the larger table, repeats the earlier commands
and requires the same state row before continuing. Each decision
becomes one `wait`, `hold` or `mouse` command. The engine received no
change and learns nothing about policies.

The policy is a Python file with `policy(state)`. It runs in a child
interpreter with a fixed hash seed, started in the project directory.
State and reply cross as one JSON line each. The state uses the
[telemetry](../../authoring/telemetry.py) reading format with the tick
and the ticks remaining. The reply lists `ACTION`, `ACTION=VALUE` or
`PLAYER:ACTION` controls to hold for the next `--every` ticks, or
`None` to stop. The policy's prints go to stderr.

The run fails with the tick on a name that is neither indexed nor
declared, a malformed reply, a repeated control, an exception or a
decision slower than `--timeout` (default 5 seconds). Wall time can
only abort a run. It never changes a state.

On finish the launcher adds a header naming the policy digest, replays
that exact file with `eng run` and requires the per-tick hashes to
equal the driven session's. Only then does it create `--out`. The
report includes the result, the final hash, digests of the log and the
hash list, the decision and restart counts, seconds for driving and
for the replay, ticks per second and a `case` object for `auteur.json`.
Without `--out` nothing is written.

## Measurements

On copies of the two games, 19 December 2026, release engine, one worker.

| Take | Policy | Before | Driven | Replay check | Result |
| --- | --- | --- | --- | --- | --- |
| Card duel, 485 ticks | 39 lines | 129-line stand-in world | 0.7 s, 660 ticks/s | 0.4 s | Won 18. Log equals the author's `smart-a` line for line |
| Walk to the boat, 3,700 ticks | 17 lines | 75-line planner, about 100 s | 7.5 s, 490 ticks/s | 5 s | Won 1072. The author's route scored 1022 |

Both logs replayed twice with `eng run` to identical hash files and
passed `./game check` twice with the reported final hash. A second
drive of each policy produced the same log digest. The walk asks the
policy on all 3,700 ticks. The engine alone runs that world at about
730 ticks per second, so the policy round trip is not the limit.

## Rejected

- **Document `player-mcp --watch` and stop.** It cannot hold an action
  without a key or an arbitrary value, and a script would need an MCP
  client and 600-tick moves.
- **Replay a growing prefix** through `moment`, `trace` or `eng run`.
  This is the 100-second planner.
- **`eng live`.** It reads the input log once at startup, takes no
  `--levels` and has no command that holds an action.
- **A native command that holds named actions**, for example
  `act TICKS 1:fwd 1:turn=60` in `eng player`. It would remove the
  generated table, the restarts, the 12-key limit and the zero-value
  gap. It needs an engine change, which this task excluded. It remains
  the better long-term base and the launcher interface would not change.
- **Loading the policy inside the launcher.** A stuck function could
  not be stopped and a print would corrupt the JSON report.
- **A Node policy.** The launcher and its tests use only the Python
  standard library. Node is present for the TypeScript compiler only.
- **Adding the case to `auteur.json` automatically.** The author picks
  the name, expectation and checks. The report prints the entry.

## Limits

- 36,000 ticks, 1–600 ticks per decision and 12 digital controls at once.
- A held value of zero cannot be expressed. `name=0` releases the control.
- A third valued action restarts once per distinct value.
- Indexing cannot see an action name built at run time. Declare it.
- The policy's determinism is the author's. The header digest and a
  second run show whether a log can be regenerated.
- The session starts at tick 0 of the campaign. Use `player-mcp` for a
  handoff from an existing take.

## Checks

```sh
AUTEUR_ENGINE=$PWD/target/release/eng python3 -B -m unittest authoring.test_drive
```
