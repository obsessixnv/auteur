# Editing this game with Auteur

Start with PLAY.md and `./game inspect`. Use the project's own rules, assets and controls. Keep the native runtime outside this project. The available API is in engine.d.ts. There are no model or network calls in the game. If the launcher cannot find the engine, set AUTEUR to the absolute path of the auteur executable.

1. Save a version with `./game save before-change`. Use a new label each time.
2. Edit the game. The level graph is game.levels. Worlds hold entities, assets and initial state. Rules run before physics at 60 Hz. Persist state through w.set, which becomes visible on the next tick. To add a reusable capability use `./game extend name` then edit extensions/name/name.ts. Each extension declares an API, an integer version and exact dependency versions.
3. Run `./game check` and `./game compare before-change`. Use `--case NAME` to select another recorded route. Use `./game demo` to watch the replay or `./game play --fresh` to test by hand. Keep the originals and explain any changes to expected behavior.
4. Tell the creator which files changed, the first observed difference and which checks you ran. Ask for their judgment on feel and appearance. To recover, run `./game restore before-change ../recovered` into a fresh folder.
5. Use `./game build ../release-1` for a native playable package. Outputs must be outside the source.

For the project MCP server use this directory's absolute game executable with argument mcp. For one live stage use world-mcp --stage NAME. The equivalent line-based command is live --stage NAME. Restart a live session after changing the list of sources. Existing source edits reload on sync. Checkpoint files, local versions and generated imports stay in .auteur. Use version control for long-term storage.

## Find code and content

Use `./game find grab` to discover exact keys. Follow a key with `./game dependencies action:grab`. Inspect the file and line, then follow a function or sound name. Increase `--depth` to 2 or 3 for nearby links. Check `truncated` and use a narrower key if needed. Numeric IDs can recur in other levels. A rule refers to `body:4`, while `body:freight:4` identifies the freight instance.

Source links show possible relationships. The index follows direct calls and simple local readers. Computed arguments appear under `dynamic`. Aliases and callbacks may be missed. Reproduce the event before assigning cause. The same operations are available on the project MCP server. The index rebuilds from disk on every query.
