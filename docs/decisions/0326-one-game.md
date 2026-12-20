# 0326 · Keep one active game alongside reusable tooling

20 December 2026

## Why

The director wants a working checkout with one current game. Shipping
old builds and source projects beside it made the newest playable
hard to find. Some of those paths also supplied test cases and starter
generators. Removing every consumer of those paths would silently cut
coverage from the engine.

## Layout

- [The Sable Orchard](../../games/briar/README.md) is the only project in
  `games/`. The root `play` script launches its local packaged preview
  when present, then falls back to a checkout built in `projects/orchard`.
- [Starters](../../starters/) are source for the CLI's existing project
  templates. Delete a generated copy without losing the generator.
- [Fixtures](../../fixtures/) are small importer, replay, rendering and
  multiplayer inputs. Tests read these in place. The scanned paving
  includes the source credit and conversion references.
- The [last full catalogue](https://github.com/obsessixnv/auteur/tree/9cb816ff79d40639304e5190bb462dd814d4ee7c/games)
  preserves the previous projects and their history. Historical reports
  can point to that revision without making the examples part of a
  normal build.

## Compatibility

Local tests discover the authoring suites, starter cases, fixtures and
any current game's top-level test module. The Linux [compatibility
job](../../.github/workflows/ci.yml) also checks seven older projects,
using a sparse checkout locked to the previous catalogue. It places
them in the disposable test workspace after normal builds. A collision
with a new active project fails the job. No game downloads project
source when it runs.

The acceptance checks are the existing test tolerances and time
budgets, creation of a fresh empty project, identical recorded states
through the launcher and the previous portable build check. Keep old
hashes and logs unchanged when paths move. The [build guide](../../BUILD.md)
lists the local commands.
