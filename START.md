# Make your first Auteur game

## Play Two Bells Home

Run `./play` from the root of this checkout. It opens the packaged game at the beginning. On this machine the first window can take half a minute to appear. Use **Esc** to quit. The [27-second trailer](dist/Trailer.mp4), [complete recorded run](dist/Playthrough.mp4), [Linux package](dist/Two-Bells-Home-Linux.zip) and [source archive](dist/Two-Bells-Home-Source.zip) are local outputs.

**Playing alone** — After the opening, tap **B** until the label reads SOLO. Tap **Space** in the yard for a guided walk. At the rack hold **E** to lift and add **W** to walk. At zero steps release W, then E. Use **R** to retry. At the tower tap **E**, **Enter**, or both during RING. Listen for the two bells after the score appears.

**Playing together** — Keep DUO selected. Amber can steer through the flags with WASD and hold Q for short steps. Red joins at the rack. Hold E and Enter to lift, then W and Up together to walk. Back up with S and Down. Release the directions at zero, then release the grips. Each player takes one bell at the tower. If the keyboard cannot register four keys at once, use solo or the second player's controller.

## Direct the next change

Open [the editable game](projects/two-bells-home) in your coding agent. Both Codex and Claude have local instructions. For a first experiment try this request.

> Make the last two bell calls a surprise duet. Let Red play the first note alone, then require a chord. Keep the existing opening and delivery intact. Save the original, record a new winning take alongside the old one and show me the first changed moment. Leave me both versions to play.

Run these in the editable project with or without an agent.

```sh
./game inspect
./game play --fresh
./game demo --case solo
./game save before-duet
./game check --case duo
./game compare before-duet --case duo
./game build ../my-build
```

The packaged `./play` stays fixed. The project's `./game` runs your edits. By default development play resumes at a local checkpoint. Use `--fresh` after changing rules or if an old checkpoint no longer matches. With `./game play --fresh --record takes/my-run.log`, play from the beginning and press Esc to finish. Add an entry under cases in auteur.json with the relative input filename, number of ticks and expected outcome. You can also edit worlds, levels, music, story and TypeScript directly. Read [the project guide](authoring/AGENT.md) for rollback and MCP.

## Try a change that already has evidence

This checkout includes two local versions called `first` and `strict`. The latter lowers the parcel immediately if either hand lets go. The working game waits one sample. Run these from the editable project.

```sh
./game compare strict --case lift-00-slip
./game compare strict --case lift-00-clean
./game restore strict ../immediate-grip
```

The first report identifies the input at 720 and the change to lower_at on picture 721. The original delivery fails, the new one succeeds. The clean pair both deliver but still differ at picture 1316. [Six reports and both full runs](dist/replays) are available locally. Saved versions stay outside the source distribution. For a fresh project, make a version with `./game save NAME` before editing. Restoring to a new folder leaves your current project untouched.

## Create another game

From a built checkout with Python 3.11+, Node, the installed TypeScript package and target/release/eng, run one of these. See the [build instructions](README.md#build-the-command-line-program) for a clean machine.

```sh
./auteur new projects/my-game
./auteur new projects/my-racer --template switchback
./auteur play projects/my-racer
```

The default template builds the Alpine models locally and can take a minute. Projects under projects/ are ignored by the engine's Git repo. Keep a separate backup or repository for your own game. To edit an extracted project elsewhere, set AUTEUR to the absolute path of this checkout's auteur executable. The native Linux package only needs its executable and data directory.

## What this build proves

Two Bells Home combines Auteur's existing Last Post, First Lift and bell-tower work with a new story, selectable solo assistance, a recorded walking guide, retry paths, grip forgiveness and a musical ending. It is a roughly one-minute scripted route through a local prototype. The approach and carry use separate scenes. The carry follows a straight lane. Manual steering and real-time performance still need player feedback. The project tools check input replays and source digests. A changed asset file warrants visual or audio review. A matching simulation hash alone cannot tell you whether it looks or sounds the same.

For a reproducible check run `python3 -B -m unittest -v authoring.test_project`. The [implementation note](docs/decisions/authoring-mvp.md) describes the project boundaries.
