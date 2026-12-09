# 0008: Agent interface

Status: decided for M4, inside what section 5 already fixes (an MCP server on `rmcp`). Two points need the director; they are at the end. Date: 2026-12-10.

## What was built

One set of six commands on one running world, in `crates/mcp`:

| Command | Does |
| --- | --- |
| `status` | names the world file and the rule files, counts bodies, joints and intents |
| `step <ticks>` | takes in what changed in the files, then runs ticks |
| `sync` | takes in what changed in the files, runs nothing |
| `judge <ticks>` | takes in what changed, runs ticks, and every judge measures after each tick |
| `body <id>` | state of one body |
| `snapshot <file>` | writes a snapshot |

The set is a table in code (`COMMANDS`). Two front ends read it:

- `eng live <world>`: one command per line on standard input, as built in M2.
- `eng mcp <world>`: an MCP server on standard input and output, one tool per command, with the same name and the same description.

Both call the same function, `Session::execute`, with the same line of text, and the test `m4_live_and_mcp_give_the_same_answers` compares their answers. A tool cannot exist in one and not in the other.

## Choices

1. **The agent edits files with its own tools; the server has no "set value" tool.** The world file is the one source of truth (invariant 1). A coding agent already has a good file editor, and a second way to change a value would be a second truth. The server's tools are for what an agent cannot do by itself: run the world and measure it.
2. **Every answer is plain text and ends with `ok tick T hash H` or `error ...`.** The hash lets an agent see for itself that two runs were equal. Errors are tool results with `isError`, not protocol errors, so the agent reads them and goes on.
3. **A changed file is taken in at the next command, and the answer lists each changed value** (`~ 22.anchor2 0 0.3 0 -> 0 0.03 0`). The agent sees that its edit arrived, and sees it if it changed more than it meant to.
4. **`judge` runs ticks itself.** A judge needs a run of ticks to say anything about sliding or about the worst moment. `judge 0` measures the present tick.
5. **`ServerHandler` is written by hand**, without `rmcp`'s tool macros. The macros want one Rust function per tool; here the tools come from the command table. About 60 lines.
6. **The world runs on a thread of its own.** A script runtime belongs to the thread that made it, and `rmcp` runs on an async runtime. Commands go over a channel, one at a time, in order.

## Not built

- Fork. An agent cannot yet branch a world to try two fixes. Snapshots exist (`snapshot`, `eng resume`), a `fork` command over them does not.
- Reading rule files' errors before a `step`. They come as the error of the next command.
- More than one world per server.
- Any guard on which lines an agent may change. Nothing stops an agent from "fixing" a failing judge by raising the tolerance in the world file. The diff in every answer makes it visible; it does not prevent it.

## Needs the director

- **`tokio` is a new direct dependency** of `crates/mcp` (features `rt` and `sync` only). Section 3 lists `rmcp` but not `tokio`. `rmcp` is built on it and leaves starting the runtime to its user, so there is no `rmcp` server without it. It was already in the build through `rmcp`.
- **`rmcp` 3.13.0** is pinned, the current version on crates.io on 2026-12-09. Section 3 gives no version.
