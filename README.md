<p align="center">
  <img src="docs/showcase/auteur.svg" width="100%" alt="Auteur">
</p>

**Auteur is a general-purpose PC game engine designed for development with AI coding agents.** It gives an agent direct access to both the source files and the running simulation. An agent can edit a scene, advance time by one tick, inspect a moving body, replay player inputs and render the result with sound.

The goal is for a small team to work with agents such as Codex or Claude Code from the first prototype through release. Developers can edit the same project by hand, define what the game must preserve and review playable changes. The agent runs outside the game. A shipped build needs no model or AI service.

[Engine plan](docs/plan.md) · [Build Auteur](BUILD.md#quick-start) · [Choose a starter](START.md#create-another-game) · [The Night Service](games/clocktower/README.md#ride-the-night-service) · [Connect an agent](BUILD.md#connect-an-agent) · [Author a game](docs/game-author.md) · [Design decisions](docs/decisions/README.md)

## What belongs in a game project?

Alongside source code and assets, Auteur treats **playable examples of intended behavior** as part of the project. A recording captures what happened. A test defines what must still be true after an edit. A director’s note explains why it matters.

For example, a character might hesitate before jumping to give a second player time to react. The designer could protect that reaction window with a timing check while leaving the animator free to replace the entire jump. A new teammate or agent could replay the original scene and run the check without needing the conversation that led to it.

In [Slipstream](games/deck/README.md), for example, the wind should play on the turn a car earns a Tow bonus. Playing it one turn late leaves the score unchanged. The author can [attach that timing check](docs/extension-tools.md#make-a-tool-part-of-a-recordings-verdict) and the reason for it to each race recording. A new agent running the usual tests gets the exact pictures where the wind was missing.

In [Rift Courier](games/rift/README.md), two pilots try different rescue routes through a collapsing refinery. A third recording holds boost until the engines overheat. Changing the cooling curve should preserve both rescues and keep the third pilot from beating the deadline. The same recordings check the packaged game.

In [Breakwater](games/breakwater/README.md), a crane swings a suspended ball into a tower of 56 modules. An early version won a round with a physically impossible impact. The agent can replay the same inputs and reject a win when the load breaks its speed, height or cable length limits.

## How the engine works

| Component | Responsibility |
| --- | --- |
| [Project](authoring/) | `auteur.json` declares extensions and replay cases. Text files describe levels, entities, controls and timelines. Stable IDs identify objects across edits. |
| [Gameplay](crates/script/api/engine.d.ts) | TypeScript rules run in V8. They read the world at the start of a tick and request changes. Persistent state lives in the world so rules can reload during play. |
| [Simulation](crates/kernel/) | The Rust runtime uses Bevy and Avian. It applies rule changes in a defined order and advances physics at 60 ticks per second. It can run without a display. |
| [Rendering and audio](docs/game-author.md#directing-a-scene-from-a-text-file) | Timelines schedule camera moves, character actions and sound cues against the simulation clock. The same scene can run in a window or render to frames and stereo audio. |
| [Physical checks](docs/game-author.md#5-judges-and-the-directors-file) | Designers specify which hands must hold an object or which feet must stay planted. The engine reports the worst deviation, its tick and the allowed tolerance. |
| [Authoring interface](docs/decisions/authoring-mvp.md) | The command line and Model Context Protocol (MCP) share the same inspection, testing and comparison code. A separate [live session](crates/mcp/) lets a client inspect and step one world, reload edits and capture footage. |
| [Packaging](docs/game-author.md#building-a-game-folder) | The builder bundles compiled rules and game data with a native executable. Authoring tools and model access stay on the development machine. |

## Changing a co-op mechanic

<p align="center">
  <a href="docs/showcase/two-bells-home.mp4"><img src="docs/showcase/platform.png" width="32%" alt="Opening performance on an Alpine platform"> <img src="docs/showcase/delivery.png" width="32%" alt="Two characters supporting a parcel on their forearms"> <img src="docs/showcase/tower.png" width="32%" alt="Two players timing a bell duet"></a>
</p>

In [Two Bells Home](docs/showcase/two-bells-home.mp4), two players support a parcel on their forearms. Releasing either grip starts a lowering motion. A designer wants to forgive a single missed input without making deliberate releases feel sluggish.

1. **Capture.** Pressing **F8** saves a [note](docs/game-author.md#leaving-a-note-in-play) with the current frame, simulation snapshot and input history.
2. **Edit.** The agent saves a baseline and changes the [grip rule](authoring/bells/grip.ts). The [carrying motion](scenes/last-post/porters.ts) lives in a separate extension.
3. **Compare.** Auteur verifies the engine and recording, replays both versions from tick zero and compares state hashes. The report identifies the first changed values, preceding input and differences in sound cues.
4. **Review.** The designer tries the accidental slip and a deliberate release. A successful delivery can still hide a change in timing. The replay shows when lowering began, and the designer judges how it feels.

[Run this experiment locally](START.md#replay-the-grip-experiment) · [Browse the comparison code](authoring/evidence.py)

## Authoring capabilities and direction

The [project guide](authoring/AGENT.md) describes the commands available locally. The [engine plan](docs/plan.md#ordered-work-and-exit-criteria) defines the next tests for each area.

### Playable history

- **[Hand a session to your agent](START.md#give-your-agent-a-bug-you-just-played).** Run `./game play --fresh --capture ../visit`. After you close the window, Auteur replays the inputs, checks every state against the session and creates an editable copy with a named test and a baseline.
- **[Measure a timing window](games/mill/README.md#one-tick-on-the-brake).** In Willow Mill, borrow one player’s brake press from another recording. Eleven ticks lose and twelve win. Test all 60 lengths and inspect when each lantern lit in an offline chart.
- **[Change one decision](games/clocktower/README.md#change-one-lean).** In The Night Service, swap the direction of one lean and replay every other input at its original time. Both attempts win. One arrives eight ticks earlier and earns 100 fewer points.
- **Take control inside a replay.** Use `takeover` to choose a player and starting frame. Resume a few seconds before a mistake, hand one player’s controls to a human and let the other follow the recording. Keep the alternative run alongside the original.
- **[Test with a fresh agent](authoring/AGENT.md#watch-a-fresh-player).** Give a separate client the screen, controls and optionally stereo sound. Start at the opening or hand over one role mid-game. Save the attempt as a regression test.
- **Test a suspected cause.** The `probe` command finds brief releases and repeats the recording with one button held through one gap. Each trial reports the first affected state and final outcome. A broader search over partner inputs and movement is planned.
- **[Find what a player missed](docs/decisions/0127-playtest.md).** Compare a warning’s lifetime with the pictures a player requested. A bell can ring between pictures. Replay the exact audio sent with the next move and check whether an edit changed it.

### Scene, animation and sound tools

- **[Cut a trailer from gameplay](docs/decisions/0133-gameplay-reels.md).** List the parts of each recording to show. Jump from a shot in the exported film to the exact input and state behind it using the frame map.
- **[Follow a director’s note through an edit](START.md#give-an-agent-a-question-about-a-film).** An agent can start with one comment on a trailer, locate a decision left out of the cut and test an edit on the same recorded inputs. The director can compare the original and revised pictures and isolate a visual change even when every game state matches.
- **Trace a moment back to its source.** Use `trace` to find when a sound played, `requests` to identify the rule that issued it, and `source` to open the definition. Timeline cues carry their own file and line.
- **[Listen to a change](docs/decisions/0128-soundcheck.md).** Replay a warning in context. Switch between the full soundtrack and the same scene with the warning muted. An agent can request the exact timing and levels, or a few seconds of stereo audio.
- **[Gesture input](docs/decisions/0125-gestures.md).** Map time-stamped joint positions to ordinary controller actions. Inspect confidence, missed samples and the exact input tick of each press. Mark joints on local footage, try [color tracking](games/moonwell/README.md#drive-the-cards-from-a-video) or import existing pose data.
- **[Arm motion capture](docs/decisions/0137-arm-capture.md) · Experimental.** Mark a shoulder, elbow and wrist in a side view. Use the resulting angles to drive two physical joints. [Rehearse the opening](docs/milestones/arm-capture/measurements.md) and check how closely the arm follows the recording. The example uses a synthetic marker video.
- **Planned · Full-body performance.** Fit a recording to a character rig, edit keyframes by hand and check foot contacts against the audio.
- **Shared visual editing.** The top-down scene editor and timeline export the same change files an agent can write. The engine checks source values, validates the change and returns an undo token. The review player lets a director pin a note to a picture and compare both soundtracks.

### Extending the editor and runtime

[Game extensions](docs/decisions/authoring-mvp.md) are versioned TypeScript libraries with explicit dependencies. Extensions can publish [game-specific checks](docs/extension-tools.md) to the CLI and MCP. A developer can already compare two local engine binaries against the same recordings. The same approach applies to editors and the runtime.

- **Project-specific editors.** In [Last Ferry](games/ferry/README.md), a map shows which residents can still reach the boat as the tide changes. The map and the automated check share the game’s navigation rules and travel with the project.
- **Planned · Replaceable engine systems.** Test an alternative physics solver or renderer in an isolated build. Run the same games on both builds, compare contact behavior, frame times and save compatibility, and keep the original executable for rollback.

## Model choice and cost

Developers choose the agent and which data it receives. Balance tests can return a few lines of text. Animation and sound reviews can include selected clips for a multimodal model. The design keeps paid generation and remote analysis optional. With the local toolchain and assets installed, developers can edit, play and package games offline.

[Project plan](docs/plan.md) · [Build guide and current limitations](BUILD.md) · [Example games](games/) · [Engineering reports](docs/milestones/)
