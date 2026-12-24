# One game, two agents, one director

Use two visible panes in the same Herdr workspace. Start both agents in the game repository with Auteur on PATH. The director sets the brief, selects references and decides which tradeoffs to accept. Hand off a specific playable moment, with a named owner for every changed file.

## Builder

Read `auteur context` and `auteur notes`. Own the Unreal project, gameplay code, Blender sources and imports. Work on one observable change. Give important states stable names using Unreal actor tags. Record the input tape and preserve an untouched comparison take. Include the commit and any uncommitted changes when handing over.

```sh
auteur handoff builder reviewer "Review the wind-up from the stairs. Check visibility and the bell cue." \
  --evidence Takes/attack/receipt.json --evidence Takes/attack/take.mp4
```

## Reviewer

Read the brief before reading the builder's assessment. Watch at normal speed first. Inspect the trace and step through the relevant interval. Listen to the full `mix.wav` for timing outside the clip. When using a model with video or audio input, supply the media explicitly through an authorized tool. MCP returns measurements and paths only. State which evidence you actually examined.

```sh
auteur inspect Takes/attack
auteur sight Takes/attack weapon@phase=lift --limit-cm 65
auteur handoff reviewer builder "At ticks 182–185 the pillar hides the weapon. Move the pillar and repeat the same tape." \
  --evidence Takes/attack/samples.jsonl
```

Keep the reviewer independent of the builder's edits. A reviewer can propose a rule or report a failure. Only the director can approve or revise the creative goal. Use `pin --revision "reason"` to save another numbered reference when the goal changes. Keep the original available for comparison. Handoff roles are labels, with no identity verification.

## Connect a local MCP client

Use absolute paths. The process reads newline-delimited JSON-RPC on standard input. The following example exposes the game context, asset audit, take inspection and visibility checks.

```json
{
  "mcpServers": {
    "auteur": {
      "command": "/path/to/auteur/auteur",
      "args": ["--project", "/path/to/Game", "mcp"]
    }
  }
}
```

The six tools are `context`, `audit`, `inspect`, `sight`, `motion` and `gate`. Take paths must stay inside the selected project. Use the CLI for writes, builds and capture. Connect any editor automation separately. Auteur neither launches agents nor grants them editor access.

See the [production guide](production.md) for recording, motion import, blind listening and timecoded verdicts.

## When a check fails

Exit code 1 indicates a failed comparison, visibility check or asset audit. Read the report for the first changed tick. Missing evidence, unreadable files or mismatched controls can prevent a comparison entirely. Correct the setup and use a fresh output directory. Never relax tolerances just to get a pass. Review the player's experience separately after all measured rules hold.
