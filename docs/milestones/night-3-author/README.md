# Skywire author test

A separate author agent started without the parent conversation or game examples.
It had one guide and a private work directory with an empty game folder.
The guide was the copy at `14c895e:docs/game-author.md` with SHA-256
`c355020cf326bb653d1161a7f0d8db47870d7f2ae3be215f02fb7a71ef1594dd`.
The first 29 sessions used that build. The last three film captures had an updated MCP greeting explaining that film advances time. The agent was instructed to stay
inside its workspace. This was an instruction boundary on a shared filesystem.

## Brief

Build an original visible two-player game with rules and recorded inputs
that demonstrate both players matter. Choose the concept. Use only the guide,
the new files and the responses from the supplied local MCP server. Use
ordinary file editing and a standard-library client. Keep a chronological
public log, include the gaps in the guide, preserve all checks and tolerances,
and move on after three failures of the same step. No other engine commands,
source inspection, other games, accounts, remote access or commits.

## Evidence

- [Author's account](author-notes.md) gives the steps, commands, results and discoveries.
- [Complete MCP transcript](wire.jsonl) is one JSON object per line. Each launch
  includes the game files at that point. The requests and responses are the
  actual JSON-RPC lines as strings. Each server exit has its own record.
  Paths to temporary films were local to the original run.
- [First ring at tick 179](evidence/aligned.png) and [second ring at tick 180](evidence/next.png)
  are successive MCP frames. [Win](evidence/won.png) and [loss](evidence/lost.png) show the final ring with both or neither pilot moving.
- [Final files](../../../fixtures/skywire/) contain the recorded inputs, world,
  key table and TypeScript.

The author's `python3 ../../author-server.py duet.log` was a recording
pass-through to `eng mcp game.world --rules rules --inputs duet.log`.
To repeat a session, start the command from the corresponding game directory
and send the JSON inside each `request` in sequence. For an earlier revision,
materialize that session's `files` object first. The revised guide gives an
example handshake.

The [verification script](verify.py) has the author's assertions unchanged.
This copy of the client calls eng directly. With `eng` on PATH, run
`python3 -B ../../docs/milestones/night-3-author/verify.py` from
`games/skywire` and compare with [the captured output](evidence/checks.txt).

For an interactive game, run `eng play games/skywire/game.world --rules games/skywire/rules`
at the repository root. Tap W and S for the amber pilot and the up and down
arrows for the blue pilot. The green check confirms alignment before the beat.

![The cable passes through ring one on the last tick before scoring](evidence/aligned.png)

The archived notes use the original work directory. In this checkout,
run `python3 -B ../../docs/milestones/night-3-author/frames.py` from
`games/skywire` to recreate the four pictures in `target/skywire-frames`.

## Where the original guide failed the author

| Section | What was wrong or missing | Revision |
| --- | --- | --- |
| 1, labels | A dark board hid the words. Ink, background and available signs were unspecified. | Explain dark text and the light backing it needs. |
| 2 and 6, state | The example kept the ball radius in the rule despite the guidance on settings. | Move it to a value and exercise the revised sample. |
| 4, MCP | No startup exchange, discovery, arguments, error example or picture transport. | Show the stdio exchange, text blocks, paths and error handling. |
| 4, session lifetime | “Same commands” implied a quit tool. The greeting omitted film from the commands that advance time. | Explain EOF and correct the MCP greeting. |
| 4, films | No frame count limits, mean budget or cold first frame caveat. | Explain 1–600 ticks, 40 ms mean and what a one-frame preview measures. |
| 4, status | An unchanged hash while ticks advanced was unexplained. | List what is hashed and read the tick separately. |
| 4, controls | No direct player 2 binding, no indication whether a custom table replaces defaults. | Describe distinct actions, shared-keyboard play, two windows and replacement. |

An independent check also clarified which names are legal, which players
are listed, input value limits, the effect of changing a held value, the
default score, removal of jointed bodies and when logs reload. The author
saw only the original guide throughout.
