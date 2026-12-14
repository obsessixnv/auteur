# A choice you can see

The original panel used a thin mesh 10.3 cm in front of the camera.
A wall inside the first three millimetres of the visible world could
cover it. The game still accepted a choice on the hidden row. The same
depth error hid the editor during typing. Even in an empty scene,
rounding at long distances damaged individual letters.

| Critic's view | Same view after the repair |
| --- | --- |
| ![A red wall covers the question](wall.png) | ![The question and both buttons are visible against the wall](wall-fixed.png) |
| ![Broken lines of text far from the origin](mountain.png) | ![The inspector and two destinations above the mountains](mountain-fixed.png) |

[The interface camera](../../../../crates/render/src/controls.rs)
looks at a fixed rectangle in the coordinates used to measure a click.
It draws after the scene, using its own depth. Changes to the main
camera do not move the interface. An ordinary label painted in a world
can still disappear behind a body.

[The new test](overlay.py) runs in both lighting modes. In each,
the 508 × 82 region containing the question and both hit rows stayed
byte identical across 20 walls at 10.04–10.25 cm, their 20 controls
one centimetre back, and 25 distances out to 19.5 km. The last shot
returns to a close wall. Clicking the lower choice sets the route to
2 on the next tick. Headless, film and paused window traces matched
throughout. [Command output](overlay.txt).

The [earlier editor](hidden.txt) accepted an invisible A. Each new
rehearsal has to show the change between a blank line and the letter,
save the original picture, and let the next tick begin without a
different result. All 132 pauses and 396 pictures passed. Each short
film or window has 180 seconds.

![A visible A and caret in the note editor against the wall](editor.png)

```sh
cargo build --locked --workspace --bin eng
python3 -B docs/milestones/night-5/round-2/overlay.py target/wall-check
```

The first verification command mistakenly supplied a rendering flag
to the headless run, which refused it. The corrected test keeps
the same active scene and inputs in all three commands. The exposures,
paired views and frame checks were unchanged. [Decision 0099](../../../decisions/0099-dialogue.md)
is provisional, chosen unattended. Restore the original world-space
panel to undo.
