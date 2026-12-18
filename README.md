# ![Auteur](docs/brand/auteur.svg)

**Auteur is a PC game engine built for coding agents.** You direct a game by playing it. Press **F8** when a camera angle hides an enemy, a parry misses or a line of dialogue lands too late. Your agent can open that exact moment, trace it to the rules, change the game and play both versions back to you.

[Build Auteur](BUILD.md#quick-start) · [Connect an agent](BUILD.md#connect-an-agent) · [Make a game](START.md) · [Engine guide](docs/game-author.md) · [Roadmap](docs/plan.md)

[![A wreck diver in a crimson mantle looks across the deck toward the three towers of a flooded castle. Watch the gameplay film.](docs/showcase/shroudtide.png)](docs/showcase/shroudtide.mp4)

**[Shroudtide](games/shroudtide/README.md)** · [Watch 29 seconds of gameplay](docs/showcase/shroudtide.mp4) · [Read the brief](games/shroudtide/BRIEF.md) · [Build and play](games/shroudtide/README.md#play-the-game)

## Why use Auteur with Codex or Claude Code?

A coding agent can write a targeting system. The hard part is showing it **which enemy you meant** when you said the fight felt wrong.

We gave two agents [one brief](games/toll/BRIEF.md) and 105 minutes each. One chose C++ and OpenGL. The other used Auteur. Both built a playable game, then handled the same change to the boss fight. [Watch them side by side](docs/showcase/toll.mp4) or [build both versions](games/toll/README.md).

The reviewer preferred the C++ camera and questioned a hit in the Auteur game. We replayed the inputs and [measured the moving weapon](docs/decisions/0227-impact-poses.md). Its shaft reached the player while the head was still half a metre away. The next agent can use that same check on any weapon. [See the timings, costs and limits of the comparison](games/toll/STUDY.md).

1. **Point to a moment.** Your [in-game note](docs/game-author.md#leaving-a-note-in-play) keeps your words, the picture, the simulation snapshot and the inputs that got you there.
2. **Test an explanation.** Ask your agent to find the first changed state, inspect the contacts, [check the camera](authoring/AGENT.md#check-the-camera) or [listen with one cue muted](docs/decisions/0128-soundcheck.md).
3. **Try the change yourself.** [Take the controls](authoring/AGENT.md#take-a-players-controls) just before the mistake. In co-op, the recording can keep playing your partner.
4. **Keep the decision.** Save the take and its checks with the project. A different agent can replay it months later without the original chat.

You can use a shell or connect your agent through the [Model Context Protocol](BUILD.md#connect-an-agent). Most checks return a few numbers. Send your model a clip with sound when you need an opinion on timing. With the toolchain and assets installed, development can run offline. **The shipped game needs no model or AI account.**

## Games built with Auteur

| [Vesper Keep](games/vesper/README.md) | [Saltline](games/saltline/README.md) |
| --- | --- |
| [<img alt="A keeper winds up an attack in a candlelit courtyard" src="docs/showcase/vesper-keep.png" width="480">](docs/showcase/vesper-keep.mp4) | [<img alt="A recovery truck on a flooded causeway" src="docs/showcase/saltline.png" width="480">](docs/showcase/saltline.mp4) |
| Follow a stolen voice across six districts. Both endings have [complete input recordings](games/vesper/README.md#replay-the-campaign). [Watch a fight · 14s](docs/showcase/vesper-keep.mp4) | Winch an ambulance out of the tide. Drive alone or have a second player tend the cable. [Watch the rescue](docs/showcase/saltline.mp4) |

| [Breakwater](games/breakwater/README.md) | [Rift Courier](games/rift/README.md) |
| --- | --- |
| [<img alt="A demolition ball brings down a tower by the sea" src="docs/showcase/breakwater.jpg" width="480">](docs/showcase/breakwater.mp4) | [<img alt="A rescue ship approaches a flooded refinery at night" src="docs/showcase/rift-courier.jpg" width="480">](docs/showcase/rift-courier.mp4) |
| Bring down the tower and keep the relay online. One winning replay hid a [302 m/s peak speed](docs/decisions/0141-breakwater.md). [Watch the demolition](docs/showcase/breakwater.mp4) | Two people need evacuation. You have one seat and 75 seconds. [Watch the flight](docs/showcase/rift-courier.mp4) |

## What we're testing now

**18 December 2026 · Two games from [one brief](games/shroudtide/BRIEF.md#the-prompt).** A wreck diver enters a fortress flooding from the inside. Each implementation started in an empty Auteur project with its own artwork, game rules, controls and recordings.

[![The Last Sounding, opening shot on the wreck at low tide](docs/showcase/sounding.png)](games/sounding/README.md)

In **[The Last Sounding](games/sounding/README.md#play-a-local-build)**, the chain harpoon tears open a guard, carries you across a breach or interrupts your sister's attack. [Watch 29 seconds of High Water](docs/showcase/sounding.mp4). The latest Linux build, Undertow, matched **96,542 states** and **32 checkpoint restarts** across [eight recordings](games/sounding/README.md#undertow-playtest).

An agent playing from pictures and audio saw the harpoon hit empty air. The recording showed that Ora's hand had clipped a wall, then moved clear **before the barb arrived**. [Follow the throw through ten pictures](games/sounding/UNDERTOW.md#what-moved-before-the-barb-arrived) or [trace two missed drinks back to their inputs](games/sounding/VISIT.md#separating-the-two-missed-drinks).

In **[Shroudtide](games/shroudtide/README.md#play-the-game)** the boss's oar uses the same [swing trajectory](games/shroudtide/widow_arc.ts) for animation and damage. The hit follows the moving blade across 23 frames, so the timing of your dodge depends on where you stand.

| Question | What the tests show |
| --- | --- |
| Can the packaged game reproduce the editable project? | [Harbour Watch](games/shroudtide/HARBOUR.md#what-shipped) matched **56,820 states** in five recordings, including both endings and recovery after defeat. All **18 restarts** on the winning routes matched. |
| What did a new player find? | An [agent playing from pictures alone](games/shroudtide/VISIT.md) won the first build in six minutes of simulated time. Opening with a heavy attack solved too many fights. Four guards now [step clear and counter](games/shroudtide/HARBOUR.md#try-baiting-a-guard). The **15–30 minute** target still needs a live human test. |
| What changed in the engine? | The first lock-on exposed a [shader compilation stall](docs/decisions/0209-window-shaders.md). Preparing the shaders before play reduced the median worst gameplay frame from **117 to 28 ms** in the opening PBR test. First launch, district changes and checkpoint loading still cost time. |

## Try a recorded game

After [building the engine on Linux](BUILD.md#quick-start), run these commands from the repository root. Choose an unused project directory.

```sh
./auteur new projects/first-take
cd projects/first-take
./game check --case duo
./game probe --case lift-00-slip
```

The first check plays **Two Bells Home** without a window. Both characters should deliver the parcel and finish with **160 points**. The probe finds a one-tick break in the grip at tick 720 and tries holding through it. The current rule forgives that interruption. [Change the rule and compare six recordings](START.md#replay-the-grip-experiment).

Run `./game play --fresh` to play, or give your agent a task in the generated folder.

> Give both players two ticks of grace when they let go. Find the shortest release that still drops the parcel. Replay the clean and interrupted carries, then let me try the lift myself.

[Start from a blank world](START.md#build-an-original-game-from-the-empty-template) · [Edit a scene](START.md#edit-a-scene-or-a-shot) · [Package a native game](START.md#make-a-playable-zip)

## How it works

| Part | Design |
| --- | --- |
| **Project** | [Text worlds](docs/game-author.md), typed rules, controls, assets, timelines and recorded inputs live together. Stable object IDs let a note, a camera and a test refer to the same thing. |
| **Simulation** | [Rust, Bevy and Avian](crates/kernel/) advance at 60 ticks per second. [TypeScript rules](crates/script/api/engine.d.ts) run in V8. State stays in the world so rules can reload during play. |
| **Picture and sound** | The player and film renderer share [materials, lighting and weather](docs/game-author.md#lighting-and-motion). Cameras, animation and positional sound follow the simulation clock. A [film frame](docs/decisions/0185-journey-reel.md) can lead back to playable input. |
| **Authoring** | The [CLI and project server](authoring/AGENT.md) expose source, replays and checks. A [separate playtester](docs/decisions/0207-player-mouse.md) can use the keyboard and mouse with only rendered pictures and optional sound. Games can [add their own tools](docs/extension-tools.md). |
| **Delivery** | [Build a standalone folder](docs/game-author.md#building-a-game-folder), move it and [replay the same journey](authoring/AGENT.md#verify-a-shipped-game) against source and package. |

## Where we're going

The goal is for a small team to take a game from a first idea through hundreds of changes and into players' hands. A new collaborator should be able to pick up a scene, discover why it works the way it does and improve it without losing earlier decisions.

The next tests cover faster checkpoint loading, grounded character animation, larger worlds and sustained frame pacing. [Gesture controls](docs/decisions/0125-gestures.md) and [arm capture](docs/milestones/arm-capture/measurements.md) are early experiments. The longer-term multiplayer test is four players completing 20 minutes across separate networks. Current network tests run on loopback.

[Engineering plan and exit criteria](docs/plan.md#ordered-work-and-exit-criteria) · [Design decisions](docs/decisions/README.md) · [Test reports](docs/milestones/) · [All examples](games/) · [Brand assets](docs/brand/README.md)
