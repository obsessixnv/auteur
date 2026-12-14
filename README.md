<p align="center">
  <img src="docs/showcase/auteur.svg" width="100%" alt="Auteur">
</p>

<h3 align="center">A game engine built for AI agents. You’re the creative director.</h3>

**We’re building Auteur so one person or a small team can make games that take an entire studio today.**

Auteur is a general-purpose PC game engine designed from the ground up for AI agents. You direct the game with an agent you choose, like Codex or Claude Code. Together, you’ll be able to build worlds, animate characters, design sound, playtest with friends and ship a finished game.

<p align="center">
  <a href="docs/showcase/two-bells-home.mp4"><img src="docs/showcase/platform.png" width="32%" alt="A character waves from an Alpine station"> <img src="docs/showcase/delivery.png" width="32%" alt="Two friends keep a heavy parcel balanced"> <img src="docs/showcase/tower.png" width="32%" alt="A duet at the bell tower"></a>
</p>

<p align="center">
  <a href="docs/showcase/two-bells-home.mp4">Watch Two Bells Home</a> &nbsp;·&nbsp;
  <a href="BUILD.md#quick-start">Quick start</a> &nbsp;·&nbsp;
  <a href="docs/game-author.md">Author guide</a> &nbsp;·&nbsp;
  <a href="docs/plan.md">Project plan</a>
</p>

## Imagine directing a game like this

> That moment when we almost dropped the parcel was the funniest part. Give my friend a chance to save me next time. Keep that ridiculous walk we do when we’re scared.

Point to the moment while you’re playing. Your agent finds it, works out what each player could have done and brings back three playable ideas. In one, your friend can brace. In another, you both have to counterstep as the weight shifts. In the third, the rules stay the same and the path gets narrower.

Take control a few seconds before the slip. Try each version with a friend. Pick the one that makes you laugh.

**That’s the creative process we’re building Auteur around.** The game should remember the moment you chose, why you chose it and what you wanted to keep. Six months later, a different agent should be able to pick up that thread.

## Why build a new engine?

A coding agent can already write game code. To direct an entire production, you also need it to understand how the pieces fit together, experience the results and see what else a change affects.

In Auteur, the running game itself will be part of the agent’s workspace. It will be able to follow a sound back to the event that triggered it, change a rule, play through a hundred variations and bring you the few worth trying yourself. Every project will inherit those tools.

### Understand the whole game

Ask what happens if the tide comes in an hour earlier. Your agent should be able to trace the answer from the flooded streets to the residents who miss the last boat, the conversations you’ll never hear and the warning bell that now rings too late.

### Work with motion, sound and space

Record yourself reaching for a door handle. Use the video as motion capture, ask your agent to line up the latch sound with the touch, then adjust the last few frames by hand. The viewport, timeline and agent will all edit the same project.

### Build the tools your game needs

A coastal mystery might need a map that shows which homes are reachable at every tide. A racing game might need a way to find corners where two cars can pass. Your agent should be able to build those tools, save them with the game and share them with the team.

We want that freedom to extend to the engine itself. If your game needs a different physics solver or renderer, ask the agent to try one on a copy. Compare playable builds before you commit to the change.

## Your game, your tools

Choose your own agent, model and budget. Use a text-only agent to balance a card game across thousands of simulated matches. Bring in audiovisual models for a performance that needs a director’s eye. Paid services should always be optional, and the game should remain editable, playable and buildable offline.

We want the same engine to serve a hand-drawn adventure, a physics comedy for friends and a large, visually ambitious 3D world. You choose how much to build by hand and how much to delegate.

---

[Build and run Auteur](BUILD.md) · [Make your first game](START.md) · [Connect an agent](BUILD.md#connect-an-agent) · [Engine design](docs/decisions/README.md)
