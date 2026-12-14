# Answering during an agent review

The critic's rule reads the dialogue cursor to set a world value.
An ordinary review used to fail on its first tick with
`the world has no value "dialogue_node"`. The agent interfaces also
refused `--dialogue`. The [original run log](before.txt) records
the same 20 inputs succeeding under `eng run`. Keep the SHA-256
of each complete state trace to check the shared playback code.

Run [check.py](check.py) from the root with a local build. Use `before`
only against a build from before this repair. Set `ENG` to select an
executable. Add `--seed 85301` to repeat one of the cases.

```sh
cargo test --locked -p mcp --lib queue::tests::tick_zero_fork_stays_unsettled
python3 -B docs/milestones/night-5/round-2/agent-dialogue/check.py agent
python3 -B docs/milestones/night-5/round-2/agent-dialogue/recover.py
python3 -B docs/milestones/night-5/round-2/agent-dialogue/settle.py
python3 -B docs/milestones/night-5/round-2/agent-dialogue/check.py films
```

All 20 seeds must pass. Allow 30 seconds per short process and 180
seconds per film, review or agent session. Every project is disposable
and lives under `target/night5-codex/r2-dialogue`.

- Predict the cursor, rule sample, price, destination and both players'
  input contributions at every tick. Cover delayed starts, wrapping a
  selection, pointer clicks, holding Enter, changing a ticket and
  closing the panel with an action still held.
- Send actual line commands to live and JSON-RPC requests to MCP over
  standard input. Match every state hash with a fresh process. Compare
  queued trials with independent replays. Reject a missing translation,
  both reserved cursor names and a deleted assignment target. If a
  rule fails at an answer, require identical status and snapshot bytes
  and a successful retry. Never choose an option or approve a review.
- [Retry](recover.py) a failed film and an invalid rule from a held
  reply. Vary the epoch length. In ten cases fork at an epoch boundary
  so that an independent cold restart has the same solver state.
- [Fork at tick zero](settle.py). After a failed film the judge must
  still report no evidence through tick 30. Its first measured tick
  is 31. Require the same waiting time in queued alternatives.
- Use both light settings. Compare each side of CLI, live and MCP
  reviews with a separate film of that world, byte for byte from tick
  zero. Compare live and MCP films after a prefix. Change the language
  and require all hashes to match, every open panel to differ and
  every other picture to match. The agent's status and the pending
  world edit must survive each review unchanged.

The log, graph and translation stay fixed for a session. Restart to
change them. Both sides use the same conversation. Timeline cuts and
subtitles still belong to `run`, `film` and `play`.

The [film comparisons](films.txt) on the first build matched 242
before-and-after picture pairs on each of CLI, live and MCP. Each
agent film matched 192 individual pictures. Translating the dialogue
changed all 152 open panels and none of the other pictures.

The [agent trials](agent.txt) matched all 242 states on each interface,
including five immediate starts, fifteen delayed starts and eight
trips back to select a different ticket. All 80 failed answer commands
restored the opening snapshot. The [held reply trials](recover.txt)
recovered from 80 more failures and matched all 100 subsequent states
per interface. Both trial logs reproduced byte for byte after the
settling correction.

The [first attempt](settle-before.txt) lost all 40 settling intervals
after a failed film and filed 40 proposals too early. The state hashes
and snapshot bytes were identical. A saved replay starting at zero
doesn't distinguish a cold fork from an ordinary start.

The [second build](settle-after.txt) keeps the last disturbance time
alongside the replay when rolling back a command or starting a trial.
All 40 intervals held. All 40 early proposals were refused and the
same proposals succeeded when their first measured tick was 31.
The [Rust regression](../../../../../crates/mcp/src/queue.rs) also
checks the baseline and a changed value at each start from 0 to 30.
The replay file format and film path are unchanged by this correction.
