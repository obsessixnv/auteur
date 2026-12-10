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

## Added 2026-12-10: tolerances are the director's

Decided by the director. A session (`eng live` or `eng mcp`) reads the tolerances once, when it starts. After that, a world file in which any tolerance is changed, added or removed is refused as a whole: `world.joint_tolerance` and every `N.tolerance`. The answer is an error that names each such line, the world stays at the same tick with the same hash, and every later command that reads the file is refused until the old values are back. The check is in `Store::sync`, so both front ends have it and nothing else can apply a file without it. Test: `m4_a_changed_tolerance_is_refused_and_nothing_changes`.

Removing an intent removes its tolerance, and adding one adds a tolerance, so a running session takes neither.

What this does not do:

- It guards a running session, not the file. A new session reads whatever the file says. An agent that can start `eng` itself can get around it; the director's review of the diff in git is the real guard. `eng diff` shows a tolerance change like any other.
- It guards tolerances only. An agent can still change what an intent asks for (its anchors or its bodies). Marking such values as fixed is a separate item.

## Needs the director

- **`tokio` is a new direct dependency** (approved by the director on 2026-12-10) of `crates/mcp` (features `rt` and `sync` only). Section 3 lists `rmcp` but not `tokio`. `rmcp` is built on it and leaves starting the runtime to its user, so there is no `rmcp` server without it. It was already in the build through `rmcp`.
- **`rmcp` 3.13.0** is pinned, the current version on crates.io on 2026-12-09. Section 3 gives no version.

## Changed 2026-12-10: tolerances are in the director's file

Decided by the director, replacing the section above. Tolerances and `fixed` lines are no longer lines of the world file. They are in a second file beside it with the same name and the ending `.director` (`scenes/m4_handle.director`).

- **The world file cannot set them.** A world file with a `N.tolerance`, `world.joint_tolerance` or `N.fixed` line is rejected whole, by every command that reads a world file.
- **A session takes the director's file once**, when it starts. These are the approved values. It never reads the file again to use it.
- **Edits made with file tools are caught.** Every `judge` answer compares the director's file on disk with the approved values. Each line that differs is listed as `FAIL director 30.tolerance: the file says 0.5, approved is 0.02`, and counts as a fail of the run. The judges go on measuring against the approved values, so the numbers stay honest.
- **Intents cannot be added or removed in a running session**: an intent needs an approved tolerance, and an approved tolerance needs its intent.

Tests: `m4_a_changed_tolerance_is_shown_by_the_judges_and_fails_the_run`, `m4_a_tolerance_in_the_world_file_is_refused`, `m4_a_fixed_value_is_refused_and_another_fix_is_taken` (crates/cli/tests/m4.rs), on both front ends.

Limit, still open: "approved" means "what the file said when the session started". A session started after the file was changed takes the changed values. In the MCP setup the agent cannot start a session, so the director's start is the approval. Tying approval to a commit or a signature is not built.
