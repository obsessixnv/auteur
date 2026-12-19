# Work on this game

Read PLAY.md for the player's goal. Run `./game inspect --view brief` for the levels, rule files, default recording and replay budget. If the brief includes `imported_case`, use that name to investigate the imported recording. The project MCP tool is `inspect` with `view` set to `brief`. Read GUIDE.md by heading for longer examples. Use names from this game in place of example names.

Before relying on a new feature, run `./game doctor` or the project MCP tool `doctor`. Check the selected executable against the checkout and the local rule declarations. Keep the original engine with its recordings if the project deliberately uses an older build.

## Make one change

1. Choose a recording and inspect its requirements with `./game inspect --case NAME`. Reproduce it with `./game check --case NAME`. A loss or an unfinished route can be intentional. Check the expected outcome, required events and tool checks.
2. Run `./game save before-change` with a fresh label. Use `./game find WORDS` to locate rules or a fixed part of an on-screen message. Follow the key with `./game source KEY`. If truncated, pass the returned next offset to `--start`.
3. Edit the game. The level graph is in game.levels. Worlds hold entities, assets and initial state. TypeScript rules run before physics at 60 Hz. Persist state through w.set, visible on the next tick. See engine.d.ts for the API.
4. Run `./game compare before-change --case NAME` with the original inputs. Use `./game batch` to check all recordings when there are 1–64. For a larger set or a quick subset use `./game batch --cases 'PATTERN'` and report which cases remain untested. Plain `./game check` only runs the first recording.
5. Report changed files, the first observed difference, checks run and anything that needs human judgment. Keep the original takes and expectations. Explain any intentional changes. To recover into a new folder run `./game restore before-change ../recovered`.

## Play or hand off

- `./game demo --case NAME` shows a recorded route. `./game play --fresh` starts a new session.
- Use `./game build ../playable` for a playable folder or `./game release ../handoff` for verified local ZIPs. Keep outputs outside the project. Local history and checkpoints in .auteur stay on this machine.
- Set `AUTEUR` to the absolute path of the checkout's auteur executable if needed. Follow Quick start in its BUILD.md for dependencies. Use `AUTEUR_ENGINE` for a prebuilt eng binary. Keep the runtime outside the project. For project MCP launch this folder's absolute game executable with argument `mcp`.
