# Shroudtide

## The prompt

Build a new, original, third-person gothic action game in Auteur from an empty project. Aim for the atmosphere, tactile combat, architecture and material quality of a premium dark fantasy action RPG. A first visit should take 15–30 minutes. Include a castle the player can explore, ordinary enemies with different fighting styles, a boss fight that changes halfway through and cinematic scenes made with the actual game world. Deliver a playable build, editable source and a film of real play.

A sea fortress is filling with water from the inside. A wreck diver with a crimson mantle and a ship-breaker's blade has one low tide to reach the woman keeping the floodgates shut. Give the diver a chain harpoon. One tool should let the player haul a shield aside, cross a breach and interrupt a boss attack. Use the same physical chain and readable wind-up for all three.

* Begin on a wreck against an enormous pale sky. Show the final tower from the beach, take the player through the castle, then let them look down on their starting point. Give the castle at least three distinct traversable spaces, an optional reward, a shortcut the player opens from the far side and a resting place that survives quitting.
* Let people play with a mouse and keyboard or controller. Teach essential actions in the game. Include weighty movement, a close camera that can pull clear of masonry, target lock, a light combo, a committed heavy attack, evasive movement with a timed clean escape, healing and finite stamina. Make timing and enemy posture matter. Respect direction and reach, walls, height and recovery.
* Give at least three ordinary opponents different silhouettes and readable tactics. Let a player learn the boss by watching its hands, stance and surroundings. A miss must look and sound different from a hit. Unfair attacks through walls, attacks after interruption and invisible damage are defects.
* Create bespoke bodies, costumes, weapons, surfaces and animation. Look for convincing scale, constrained joints, grounded feet, contact between weapons and targets, cloth that responds to motion, salt in the joints of stone, worn metal, moving water, spray and weather. Keep the action readable through it. Use high-resolution material detail, directional light, depth and a restrained interface.
* Include a skippable opening, a boss entrance, a change to the arena during the fight and a consequential ending. Give the player a choice with two observable outcomes. Use original music, positional sound, audible attack cues, captions and distinct interiors. Let the player retry the boss without repeating the approach.
* It must run locally with no paid service. Aim for 60 Hz simulation and smooth play on the test PC. Show the actual timing, including dropped poses, loading stalls and the renderer used. Supply an offline Linux build with a working save, a complete replay for each ending, an ordinary defeat and recovery, a blind playtest, and gameplay footage captured in the engine.

## How to run the experiment

Freeze this brief and the starting engine revision before authoring. Start each independent run with `auteur new --template empty`. Use the engine, its public authoring tools, original work and newly sourced assets whose terms allow inclusion. Keep earlier games and their generated worlds, helpers, assets, controls, input logs and test scripts out of the new project. A reference sets a standard for quality. Design the work independently.

Preserve a playable baseline on the starting engine, including its failures. Record engine bottlenecks separately from decisions in this game. When comparing an engine change, replay identical data on both binaries first. To measure how a later agent starts from scratch, give it this same brief, a fresh directory, the upgraded public tools and no previous solution. Label those independent builds separately from revisions of a game.

Measure elapsed first-visit time without idling or unskippable padding. Report automated routes and human observations separately. A verified log demonstrates completion. It does not establish that people will enjoy the game, that the art meets the reference quality, or that a different agent would do worse without Auteur.
