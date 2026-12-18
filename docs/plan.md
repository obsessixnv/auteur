# Auteur · Engine plan

This is the working plan for the engine. Keep the goals here, the implementation choices in [decisions](decisions/README.md), and measured results in [milestones](milestones/). When work moves, update the handover below and link a test or a recorded result. Preserve the [original assessment and priorities](plan-2026-12-12.md).

## Current priority

The [high-detail action programme](action-engine.md) sets the 18 December engine target. Work on design reasoning, reusable objects, material response, lighting, grounded combat and surface effects together. Use existing games as controls and one shared playable test space to find engine gaps. The programme has its own acceptance tests, with earlier product goals retained below.

## Product

Make it practical for a person or small team to build, change and ship an ambitious PC game with their own coding agent. A developer can also work by hand. The engine provides a common model of the game to editors, tools, test players and the agent. The director owns creative decisions. The agent can try alternatives, gather evidence, and build tools specific to a game.

**The test of the product is the hundredth edit.** A new agent should be able to find a moment, explain what affected it, try a change across the game, show the consequences, and keep earlier decisions intact. A developer should be able to take over, undo a change or switch agents without losing the project.

The first customer is a small team making a physics comedy for friends. The engine must also serve turn-based games, narrative systems and high-fidelity 3D. A game may use a simple art style by choice. No genre, art style, model provider or online service is a runtime requirement.

## What to build on

The [build guide](../BUILD.md), [author manual](game-author.md) and [repository map](../AGENTS.md) describe the implementation. At the start of this plan, revision `a7e335b` includes deterministic simulation, live TypeScript, rules and world checks, input recording, sound, cinematics, local networking, director notes, native packaging and project-level CLI and MCP tools. The [first authoring workflow](decisions/authoring-mvp.md) can create two templates, pin a source version and compare it to working files on one recorded input stream.

- The [Night 5 report](milestones/night-5-report.md) records the physical limits of the current controllers. [Corner resistance](decisions/0115-corner-resistance.md) fixed the reference replay. Sprint braking, restarting and foot sliding still need qualification. Keep strict measurements even when a game uses assistance.
- [Two Bells Home](../authoring/bells/PLAY.md) is a short test scene with a story, a shared load and a duet. It reuses earlier art and mechanics. A new game from an empty project is a separate production test.
- The [director’s notes](director.md) describe the original workflow problems. The earlier assessment is historical. New creative approval, spending, publication and distribution decisions belong to the director.

## Technical boundaries

| Boundary | Contract |
| --- | --- |
| Game source | Plain versioned files hold worlds, stable IDs, controls, levels, rules, asset recipes, source assets, story, test cases and approved intent. Generated indexes and caches can be deleted. Runtime state lives in the world. |
| Runtime | Rust, Bevy and Avian provide a fixed 60 Hz simulation. V8 runs TypeScript rules before physics. Rendering, input devices, audio and network pacing must not change simulation results. Keep stable author-facing types independent of Bevy. |
| Authoring | A headless command line and MCP expose the same operations. A human editor should use the same validated changes, undo data and conflict detection. Return structured answers and source locations. Keep expensive film and model work optional. |
| Extensions | Libraries are local, versioned and pinned. Allow project-defined queries, generators, checks and eventually overlays. Include usage examples, tests, performance budgets and a migration path. Keep game behavior outside the kernel. |
| Engine experiments | Run changes to rendering, physics or networking on a copy with a pinned executable and fixtures. Retain the old build, save files and recordings. Cross-version checks compare declared behavior and costs when trajectories intentionally differ. |
| Agents and providers | The engine never calls a model. The connected agent chooses how to reason about source, traces, images, video or audio. A provider adapter should expose inputs, price where known, limits, provenance and reusable outputs. Remote jobs require opt-in. |

## Ordered work and exit criteria

Each row is a product outcome. The examples below are acceptance targets, not claims about the current release. Develop a real game alongside the tools. Prefer one verified workflow over a collection of speculative APIs.

| Work | What should be possible | Evidence to advance |
| --- | --- | --- |
| 0 · Reproducible baseline | Save a runnable revision, verify hashes and keep known failures visible. Check Linux, Windows and macOS, including build artifacts and the scale traces. | No altered reference data or relaxed budgets. Distinguish cancellation, missing evidence, divergence and slow playback. Test a clean install and rerun the previous failure. |
| 1 · Understand the project | Query a level, actor, action, event, extension or asset. Follow a source reference through rules to the player-visible effect. Index declared and observed links separately. | A fresh agent locates a grip rule, both input bindings, the corresponding value and the sound file through public commands. Editing a source invalidates stale results. Report dynamic or unresolved links explicitly. |
| 2 · Understand a moment | Find events, value changes, positions, contacts and cues across levels. Bind the input, rule decision, displayed picture and audio sample to the same run. | Reproduce an undisclosed brief input release and a separate timing fault. Include a control. Report the first observed difference and distinguish it from a demonstrated cause. |
| 3 · Experiment safely | Isolate alternatives, run bounded parallel trials, replay the same inputs, compare events and render aligned pictures and audio on demand. Resume before a failure and let either player take control. | Run the six parcel cases below. Refuse missing or stale takes. Detect an asset-only visual or audio change even with identical state hashes. A cancelled trial leaves the original game and saves intact. |
| 4 · Extend the game and engine | Add project tools through a documented SDK, discover dependencies and costs and reuse them across sessions. Test an alternative native subsystem without updating other projects. | A fresh session can discover and run a game-specific check without custom glue. A failed physics experiment can be discarded. A working one includes compatibility, migration and timing evidence. |
| 5 · Produce a new game | Start empty. Build a ten-minute original co-op sequence with an acted opening, freely controlled characters, shared physical interaction, recovery, a second location and consequences that survive a save. | Ship a test folder to a second local directory. Run without dev tools. Show two outcomes, a two-minute film, frame times on named hardware and the worst failure. Obtain the director’s own verdict before recording acceptance. |
| 6 · Assets, acting and sound | Import or generate models, materials and animation. Rig and retarget performances, fit collision, handle positional sound and check audio against motion. Support video-based motion capture and gestures as optional input. | Replace an important prop late. Verify sockets, contacts, camera framing, timing and existing saves. Compare reference footage in motion. Rebuild accepted assets offline. Test stylised and realistic scenes. |
| 7 · Human development tools | Implement a viewport, scene and property inspector, animation timeline, asset library, director notes, physics overlays, review and undo. Generate the same source changes as an agent. | Move a prop and adjust a keyframe by hand. A text-only agent can continue. Detect simultaneous edits to the same property. Preserve instance overrides through a shared asset change. |
| 8 · Generality and economics | Repeat meaningful changes in a deck builder and a branching mystery with fresh agents. Support text-only, fully manual and audiovisual workflows. | Ten substantial revisions, matched tasks on the agent’s preferred alternative and blind play review. Record cost, time, regressions, abandoned attempts and director intervention. |
| 9 · Delivery | Profile CPU, GPU, memory, imports and load times. Qualify authoritative networking, prediction, reconnect, controller support, save upgrades and clean native installations. | Two newcomers install, play, change and rebuild. Test separate networks, packet loss and reconnects. Final target is four players completing 20 minutes without a crash or desynchronisation. Steam integration and public release have separate approval. |

## Acceptance scenarios

### A. From a dropped parcel to a new mechanic

1. Reproduce the [grip experiment](../START.md#replay-the-grip-experiment) with recorded routes 00, 01 and 19. Compare immediate release against one sample of grace from a verified start. Interrupted routes first differ at 721, 831 and 831. On the original recording set, clean runs differ once at 1,316, 1,340 and 1,439 despite equal outcomes. Revalidate on new engine or game revisions. Preserve old traces.
2. With the fault withheld, search around failures for the smallest relevant input change. Keep the exact recording, failed attempts, search range and budget. A finite search can establish that a run was found. It cannot establish that all alternatives fail.
3. Build three ways a friend could save the delivery. Try bracing, shifting the load with a counterstep and changing the path. Include one successful rescue, a failure without intervention and a deliberate release. Show what each player saw and heard. The director judges timing and comedy.
4. Replace the cargo with a bulkier moving load and revisit the depot, lift and a new route. Identify affected materials, controls, tutorial cues, cutscenes, sounds and saves. Compare an old save to a fresh playthrough. Record the reason for the chosen behavior and its exceptions.

### B. A game that develops its own editor

Start with a coastal town. The tide determines which roads are usable and a boat leaves each evening. Ask the agent to build a reachable-homes query, a designer overlay and a regression check using the same game rules. Move high tide earlier. Locate stranded residents, dialogue changes and warning sounds that have become misleading. Preserve a shortcut that the director likes. A racing game can exercise the same interfaces with passing zones instead of tides.

### C. Keep the workflow affordable

Build a small deck game offline, change a card effect, replay recorded matches and package it with no service calls. A text-only agent gets compact state and outcomes. Only send selected clips for optional analysis when the question involves timing, acting, art direction or sound. Log provider usage where available, unknown costs as unknown and local compute separately. A conventional artist must be able to replace any generated asset.

### D. Compare player experience

Replay identical inputs first. Then give a test player the same objective and only the information the real player could perceive. Moving a door can break a route while improving the design. Compare accessible actions, timing, outcome, camera, sound and resource use. Distinguish measured results, agent interpretation and human approval. Keep rare successes as well as failures.

## Measurement and decisions

- Record engine and project revisions, inputs, seed, platform, wall time, test budget and thresholds, output digest, worst failure and unresolved issues. Keep generated footage outside the source tree unless selected for review.
- Use ten matched edits with alternating fresh sessions and held-out briefs. Measure time to an acceptable revision, human explanation and repair time, missed regressions and blind preference. Initial targets are three times faster accepted changes and half the director time at comparable quality. The longer-term ambition is a tenfold reduction in director time. No claim is earned before measurement.
- Treat old recordings, timed checks, examples of preferred feel and mandatory behavior as different things. Only a director decision can promote a preference into a requirement. Leave existing decision queues intact.
- Still open for the director are the commercial game, art direction, release channels, revenue terms, paid providers, acceptable assistance and final playtest decisions. Keep dependency and toolchain pins under the existing repository rules.

## Handover

Use [the engineering log](milestones/authoring.md) for completed increments, reproducible commands, known gaps and the next open test. Update it with each verified change. Keep this plan as the durable scope, independent of chat history.
