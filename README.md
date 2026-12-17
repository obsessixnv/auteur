# Auteur

**Auteur is a PC game engine designed for people building games with coding agents.** You direct the game. Your agent can edit the project, play through a scene, inspect the simulation and show you what changed. You can take the controls partway through a recording.

**The design goal is to make the hundredth edit safe.** When a new collaborator picks up a game, they should be able to find the moment you mean, see why it works that way and test a change without reading the original chat. Recorded inputs, checks and review notes keep that context with the project.

[Build Auteur](BUILD.md#quick-start) · [Connect an agent](BUILD.md#connect-an-agent) · [Start a game](START.md#create-another-game) · [Authoring guide](docs/game-author.md) · [Engine plan](docs/plan.md)

[![Saltline. A recovery truck climbs a flooded causeway at dawn](docs/showcase/saltline.png)](docs/showcase/saltline.mp4)

**[Saltline](games/saltline/README.md)** · [Watch the rescue](docs/showcase/saltline.mp4) · [Drive from the cab](games/saltline/README.md#drive-from-the-cab) · [Play or edit](games/saltline/README.md#play-or-edit)

Drive across a broken causeway and winch an ambulance out of the tide. One person can drive while another handles the line. The agent can replay the same pull, inspect the load and [check that the cable clears the concrete](games/saltline/README.md#follow-the-line) even when you let it go slack.

| [Breakwater](games/breakwater/README.md) | [Rift Courier](games/rift/README.md) |
| --- | --- |
| [![A suspended ball brings down the upper floors of a tower on a wet dock](docs/showcase/breakwater.jpg)](docs/showcase/breakwater.mp4) | [![A rescue ship approaches two pickup rings in a flooded refinery](docs/showcase/rift-courier.jpg)](docs/showcase/rift-courier.mp4) |
| **Precision demolition.** Swing a 3,600 kg ball into a tower of 56 modules. Bring down the upper floors and keep the power relay online. [Watch the crane from two angles](docs/showcase/breakwater.mp4) | **Rescue flight.** Two people need evacuation. You have one seat and 75 seconds. Choose a route and manage engine heat on the way out. [Watch the flight](docs/showcase/rift-courier.mp4) |

**[Vesper Keep](games/vesper/README.md)** follows a father through six districts to recover his daughter’s voice. Fight the keepers of ten bells and face the Cantor. [Replay both endings](games/vesper/README.md#replay-the-campaign) or [change how the first fight feels](games/vesper/README.md#change-a-fight).

All four games started from the empty template. In Saltline, wheel contacts and cable forces act on two rigid bodies. In Breakwater, joints determine what falls. In Rift Courier, flight rules check clearance and scripted fragments show a collision. Vesper Keep carries a player’s decisions between worlds. They share the same replay, camera, audio and packaging tools.

## What Auteur adds to a coding agent

Codex or Claude Code can write a game. The harder question comes after a change. **Did the new rule fix the moment you saw, and what else did it change?**

An early Breakwater build awarded a win even though the ball reached 302 m/s. A test that checked only the score would have passed. On that replay, [a motion check](docs/decisions/0143-motion-limits.md) flagged joint 51 at tick 673. With [axial links](docs/decisions/0142-axial-links.md), the worst joint error fell from 77 m to 6.2 cm on the same inputs. The [stress test](games/breakwater/README.md#replay-an-irregular-drive) varies braking, depth and reversals, including [64 drives through the shift deadline](games/breakwater/README.md#carry-a-drive-through-the-deadline).

In [Vesper Keep](games/vesper/README.md#check-the-camera), a lamp post blocked the view of the player despite a clear physics path. An agent can trace the camera against visible scenery across an entire playthrough, find the first obstruction and check the same turn after moving the camera.

Auteur gives the agent three ways to investigate a change.

- **Find the moment.** Press **F8** during play to [leave a note](docs/game-author.md#leaving-a-note-in-play) with a picture, simulation snapshot and input history. The agent can follow a sound, contact or value change back to the relevant rule.
- **Test an explanation.** [Replay the same controls](START.md#replay-the-grip-experiment) on two revisions to find the first difference. Then vary [one collider](docs/decisions/0146-collision-trials.md#reproduce-the-crane-incident) or one input to see whether it explains the result. In [Willow Mill](games/mill/README.md#one-tick-on-the-brake), eleven ticks on the brake lose and twelve win.
- **Review the result.** Compare frames and stereo sound, take over one player before a mistake or [jump from a trailer shot to the playable scene](docs/decisions/0133-gameplay-reels.md#return-from-a-cut-to-the-controls). You decide whether the change feels right. A [game-specific check](docs/extension-tools.md) can preserve the timing you chose.

## Try it on a real scene

Follow the [Linux build instructions](BUILD.md#quick-start) through the release engine build. From the repository root, generate Breakwater in a fresh directory and replay a winning drive without opening a window.

```sh
python3 -B games/breakwater/make.py projects/quay
cd projects/quay
./game check --case clean
./game trace --case clean --event sound:crash --body 3 --values speed,hits --limit 1
```

The first command checks the outcome, the spin of every dynamic body and the error at each cable joint. The second finds the first crash sound and inspects the ball, body 3. In the reference run, **picture 168** shows contact with modules 132 and 136. The trace also points to the lines in `rules/main.ts` that play the cue and update the hit count.

[Take over the drive](authoring/AGENT.md#take-a-players-controls) 18 ticks before that sound. Hold **D** to resume, then release it and press **Space** to try a different braking point. **C** switches cameras.

```sh
./game takeover --case clean --at 150 --player 1 --wait-for 1:right
```

Press **Esc** to exit. To play from the beginning, run `./game play --fresh` and press **Enter**.

To try an edit, open the generated directory in your coding tool and give your agent this request.

> Find the first impact in the clean drive. Make the sound of the ball hitting the tower easier to distinguish from debris hitting the deck. Replay the clean and overrun cases. Let me hear the same moment before and after, and check that the ball followed the same path.

[Start from an empty world](START.md#build-an-original-game-from-the-empty-template) · [Explore the project commands](authoring/AGENT.md) · [Make a playable ZIP](START.md#make-a-playable-zip)

## How the engine works

A project has one editable representation. A developer, a visual tool and an agent work on the same files. At runtime the world holds persistent gameplay state. The agent runs outside the game.

| Layer | Technical contract |
| --- | --- |
| [Project files](authoring/) | `auteur.json` declares extensions and replay cases. Text files describe worlds, controls, levels and timelines. Stable IDs identify objects across edits. |
| [Gameplay](crates/script/api/engine.d.ts) | TypeScript rules run in V8. They read the world at the start of each tick and request changes. Keeping state in the world lets a live session reload rules during play. |
| [Simulation](crates/kernel/) | Rust, Bevy and Avian advance the world at 60 ticks per second. The engine applies requests in a defined order. A headless replay can check state at every tick without rendering. |
| [Rendering](docs/game-author.md#lighting-and-motion) | The player and film renderer share per-level lighting, fog, emissive materials, animated textures and optional screen-space reflections. Texture motion follows simulation time, including after a backward seek. |
| [Direction and audio](docs/game-author.md#directing-a-scene-from-a-text-file) | Timelines schedule cameras, character actions and sound cues against the simulation clock. A [gameplay reel](docs/decisions/0133-gameplay-reels.md) maps each exported frame to its recording. |
| [Agent interface](docs/decisions/authoring-mvp.md) | The command line and Model Context Protocol (MCP) expose the same project operations. A [live session](crates/mcp/) lets a client step a world, inspect bodies, reload edits and capture footage. |
| [Checks and delivery](docs/game-author.md#building-a-game-folder) | [Physical checks](docs/game-author.md#5-judges-and-the-directors-file) report the worst deviation, tick and tolerance. The release workflow bundles a native executable with game data and checks the package against recorded play. |

### Human and agent workflows

- **[Co-op playtesting](authoring/AGENT.md#watch-a-fresh-player).** Give a fresh agent the screen, controls and optional stereo sound. Hand over one role mid-game while a recording drives the other. Try it in [Two Bells Home](docs/showcase/two-bells-home.mp4), where two players carry a parcel on their forearms.
- **[Compare two plays](docs/decisions/0162-replay-diff.md).** An agent can find the first different input, check which state changed next and film both outcomes on the same clock. [In Saltline](games/saltline/README.md#recover-from-a-loose-line) the cable gauge reads zero for more than three seconds after the driver makes the choice that saves the ambulance.
- **[Reaction time](docs/decisions/0157-reaction-time.md).** Find the first picture that shows a warning, vary the player's response time and compare the results side by side. [Saltline](games/saltline/README.md#test-a-drivers-reaction-time) uses this to see whether a driver who brakes at the prompt can reach the ambulance.
- **[Visual editing](START.md#edit-a-scene-or-a-shot).** The top-down scene editor and timeline export changes an agent can also write. Auteur validates the original values and returns undo data.
- **[Sound review](docs/decisions/0128-soundcheck.md).** Listen to a warning in context, mute just that cue and compare the two mixes. [Check what a player received](docs/decisions/0127-playtest.md) when a cue falls between requested pictures.
- **[Gesture input](docs/decisions/0125-gestures.md) and [experimental arm capture](docs/decisions/0137-arm-capture.md).** Map time-stamped joint positions to controller actions or use shoulder, elbow and wrist markers to drive two physical joints. The [arm trial](docs/milestones/arm-capture/measurements.md) uses synthetic footage.
- **[Project extensions](docs/extension-tools.md).** Pin reusable TypeScript libraries and expose checks through the CLI and MCP. In [Slipstream](games/deck/README.md), a check catches a late sound cue even when the score stays the same.

You choose what to send to a model. A balance test can return numbers. A timing review can include a short clip with sound. With the toolchain and assets installed, you can edit, play, test and package offline. A shipped game needs no model subscription or AI service.

## Where the engine is going

The goal is to let a small team build and ship an ambitious PC game with its own tools and choice of agent. Auteur is an early playable engine, and the examples so far are short games. The [engineering plan](docs/plan.md#ordered-work-and-exit-criteria) sets larger tests for the product.

| Area | Next test |
| --- | --- |
| Physics and performance | Stabilize jointed loads across different solver settings. Breakwater passed [30 scheduled and 256 irregular drives](games/breakwater/README.md#replay-an-irregular-drive) at 18 substeps. At 12, [a recorded loss became a win](docs/decisions/0142-axial-links.md). The [balanced 1080p preset](games/breakwater/README.md#timing) met the 16.67 ms offscreen budget at the 95th percentile in two local trials. First-frame loading and performance on other GPUs remain open. |
| Game production | Build a ten-minute original co-op sequence with an acted opening, shared physical interaction, recovery, a second location and consequences that survive a save. |
| Animation and tools | Fit full-body performances to a rig, edit keyframes by hand and check foot contacts against sound. Give people and agents shared scene, asset and animation tools with undo. |
| Engine changes | Try a replacement solver or renderer in isolation. Compare behavior, frame time and save compatibility across games, with the old executable available for rollback. |
| Multiplayer delivery | Move from local network experiments to four players completing 20 minutes across separate networks without a crash or desynchronization. |

[Design decisions](docs/decisions/README.md) · [Engineering reports](docs/milestones/) · [Example games](games/) · [Build guide and current limits](BUILD.md)
