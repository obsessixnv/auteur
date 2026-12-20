# ![Auteur](docs/brand/auteur.svg)

**Auteur is a PC game engine built for coding agents.** You direct a game by playing it. Press **F8** when a camera hides an enemy, a parry misses or a line of dialogue lands too late. The note gives your agent the picture, the state of the game and the inputs that led there. The agent can try a change and hand the controls back to you just before the moment you marked.

[Build Auteur](BUILD.md#quick-start) · [Connect an agent](BUILD.md#connect-an-agent) · [Make a game](START.md) · [Engine guide](docs/game-author.md) · [Engineering plan](docs/plan.md)

[![The Grafter facing the Warden across a wet stair under the silver pear tree](docs/showcase/orchard.png)](games/briar/README.md)

*The Sable Orchard. Opening frame from the playable Spindrift build at 1920 × 1080.* [View the original concept](games/briar/design/graft-stair.png) · [Read the brief](games/briar/design/BRIEF.md) · [Follow the playtests](games/briar/design/PLAYTEST.md#spindrift)

## Play The Sable Orchard

A Grafter returns to a castle where the dead bear fruit. Two routes lead through the press and the tombs. Carry both grafts into the garden, face Avel and decide what to do with the tree.

On Linux, follow the [build guide](BUILD.md#quick-start). Run these commands from the repository root with a fresh project directory.

```sh
python3 -B games/briar/assemble.py projects/orchard
./play
```

For a faster first build, add `--draft` to the assembly command. The editable project includes controls, rules, a guide for your agent and recorded playthroughs. [See the game guide](games/briar/README.md) for alternative routes, packaging and source locations.

```sh
cd projects/orchard
./game check --case crown
./game check --case sever
```

These checks play both endings through the same controls available to a player. In the Spindrift build, the packaged Linux game reproduced all 14,346 states on the Crown route. The 32 scripted routes exercise 172,957 ticks in total. Those checks establish repeatability. A player still has to judge whether the warning before a strike is clear and the fight feels fair.

## What an agent can do with a moment

Suppose you mark an attack because you can’t see the windup. Ask your agent to try this.

> Turn the shield just enough to reveal the sword hand. Keep the impact timing and damage the same. Show me both versions from the player’s camera, then let me try the fight.

1. **Find the moment.** The [play note](docs/game-author.md#leaving-a-note-in-play) ties your words to a particular tick, camera and recording.
2. **Check the explanation.** The agent can inspect [camera visibility](authoring/AGENT.md#check-the-camera), measure [weapon motion](docs/decisions/0227-impact-poses.md) and listen to a [cue in isolation](docs/decisions/0128-soundcheck.md).
3. **Compare the change.** Replay the same approach, inspect the first changed state and [take control](authoring/AGENT.md#take-a-players-controls) before the strike. A recorded co-op partner can keep playing.
4. **Keep the decision.** Save the take, the intended behaviour and its checks with the project. A fresh agent can run those checks without the original chat.

## How it works

| Part | Technical role |
| --- | --- |
| Project | [Text worlds](docs/game-author.md), typed rules, controls, assets, timelines and recordings live together. Stable IDs identify the same object in a note, a camera and a test. |
| Simulation | [Rust, Bevy and Avian](crates/kernel/) advance at 60 ticks per second. [TypeScript rules](crates/script/api/engine.d.ts) run in V8. State stays in the world across rule reloads. |
| Picture and sound | Play and capture share materials, lighting, animation, weather, positional sound and a clock. A [film frame](docs/decisions/0185-journey-reel.md) leads back to the inputs that produced it. |
| Agent interface | The [CLI](authoring/) and [MCP server](crates/mcp/) expose the project to the agent you choose. Ask for a few measurements or a clip with sound. The engine can run checks without a window. |
| Delivery | [Build a native game](START.md#make-a-playable-zip) with its content and controls. The shipped game needs no model or AI account. |

## Start your own project

```sh
./auteur new projects/my-game --template empty
```

[Start from a blank world](START.md#build-an-original-game-from-the-empty-template) · [Generate a starter project](START.md) · [Work with an agent](authoring/AGENT.md) · [Inspect engine fixtures](fixtures/README.md)

[The Sable Orchard](games/briar/) is the active game. Previous projects remain available in [the last revision with the full catalogue](https://github.com/obsessixnv/auteur/tree/9cb816ff79d40639304e5190bb462dd814d4ee7c/games).
