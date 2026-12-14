# A note at the wheel · E2

[![Paused above the valley](preview.png)](../films/director-note.mp4)

[Watch the pause](../films/director-note.mp4) · [Try it in a game](../../../game-author.md#leaving-a-note-in-play) · [Limits fixed before testing](../../../decisions/0100-play-notes.md)

At tick 100 in [Cima Alta](../../../../scenes/look/crossing/README.md)
I lose the spokes. In the rehearsal I type a suggestion about the brass.
The [12.75 second film](../round-2/crossing.txt) holds the shot long enough to read it.
The 68 editor pictures are real game renders at tick 100. The motion
comes from the current C2 film with the distant paint filtered. [The cut](film.py) paces each letter
for viewing. This is scripted input in a real window. It measures
neither human typing nor the wall time to make a save.

## What makes a note useful

*A sceptic could say the keyboard advanced the game, the page shows
a picture from the wrong camera, or an agent filed a decision.*

- [20 varied games](final.txt), seeds 81981 through 82000. Two saves
  and one cancellation per game. A moving ball, falling box, camera
  change, active translated conversation and a later subtitle give
  visibly different moments. The first small pilot used a force on
  a driven ball and left it still. The scored trials drive it with
  the correct action and check the changes.
- Compare 467 states in the play window to their positions in 492 uninterrupted
  rows, including late starts. Replay the recorded inputs without
  the editor, compare all rows and every hash. The two notes in each
  game have different states and pictures. All 40 PNGs were distinct
  and byte identical to the separate films at their respective ticks.
  Even a game action called `f8` or `text_0` could not open a note.
- Resume every snapshot in another process. Check 153 states across
  the saved ticks and the remaining game inputs after the second
  save. Independently feed each input prefix to the original game,
  including its presentation scripts, and match the trace of hashes.
- Read the same 40 notes in live, MCP and the review pages. Both
  interfaces keep the current tick. MCP serves the picture as PNG
  and the self-contained page carries its own copy. A comparison
  ending at the first note still shows the second observation.
  [The page script](review.cjs) ran against a simulated DOM using
  the actual pages and 24 further seeds. It exercises enlargement,
  exact and nearest frames, past-the-end ticks and literal script
  text. The [separate comparison](compare.txt) kept the decision
  queue and pending review evidence intact. No approval or rejection
  was made. See the real browser checks below.
- [Keyboard and file checks](checks.txt) include 32 ordered Bevy
  input sequences, 32 layouts up to 160 characters, 24 clocks,
  24 cancelled drafts, 20 independent snapshot captures, swapped
  files and symbolic links. The 7.39 to 1 minimum contrast is on
  the editor palette before tone mapping. These tests feed events
  to the window adapter. No physical keyboard was operated.

The first [20-game run](first.txt) had medians of 1,999 ms for
the first save and 40 ms for the second. The [repeat](final.txt) took 2,148 ms and 38 ms.
Three games ran at once.
The initial render work can leave a pause before confirmation.
[The train](train.txt) already had its camera warmed by the editor
pictures. Its save took 224 ms for a 2.5 MiB picture and 2.7 MiB
snapshot. No recording here was made in the director's project
review directory. All observations are marked as rehearsals.

## An observation during a choice

A rule reading `dialogue_node` worked in the game and failed in review.
[Run the same graph](../round-2/agent-dialogue/README.md) by passing
`--dialogue` and the input log when starting live, MCP or review.
[Twenty more games](../round-2/joint.txt) used rules that read both
the cursor and the selected row. At the first note in each, the two
comparison films matched both the saved PNG and the hash. The story
then cut to a second camera. That later observation remained on the
page outside the comparison range. All 40 notes still restored, with
medians of 2,096 and 56 ms for the first and second save.

[Twenty damaged manifests](../round-2/notes/isolation.txt) failed with
the correct note ID. A different game with identical world bytes
continued to show the original observations. Keep the world hint
next to the four evidence files as [described here](../../../game-author.md#leaving-a-note-in-play).

The [isolated browser](../round-2/browser.py) used local files, a
disposable profile and no network. On small screens a scrollbar
stole some of the image width in [9 of 40 layouts](../round-2/zoom-before.txt).
Reserving the gutter fixed [all 40](../round-2/zoom-after.txt).
[All 40 layouts](../round-2/browser.txt) passed again with the
conversation. The browser decoded and checked both pictures,
opened and enlarged them, jumped to the first note and checked the
range warning on the other. The [editor test](../round-2/overlay.md)
also checked that a wall cannot hide the line being typed.
These were automated trials. A director has yet to try the controls.

For the latest [train rehearsal](../round-2/train.txt), the editor
was already warm. Saving took 891 ms under concurrent load. Restoring
took 282 ms including startup. Tick 100 still gave `b461552922f136df`.

## Can I get back there?

It took 19.902 seconds to restore 55,200 pose edits in the train
snapshot. Grouping distinct ordered poses within one tick produced
[the same hash in 0.345 seconds](kernel.txt). Other edits still
go through individually. The [comparison with separate edits](../../../../crates/kernel/tests/moving_set.rs)
held at 1,464 ticks over 24 starts. All 48 corrupted replays failed.
On [22 different train movements](replay.txt), 154 of 154 hashes
matched. Median time including six more ticks, process startup
and rule compilation was 0.590 seconds with four jobs at once.

## Repeat from the root

Use fresh output directories, an available window display, the
project's Node version and a built `eng`. Each command in the
20 games has a 180 second limit, reduced to 30 for a short replay.
Each train process in the separate restore check has 30 seconds.

```sh
d=docs/milestones/night-5/notes
cargo build --locked --workspace --bin eng
python3 -B "$d/check.py" target/pause-check --jobs 3
node "$d/review.cjs" target/pause-check/*/target/reviews/*.html
python3 -B "$d/check.py" target/question-check --jobs 2 --agent-dialogue
python3 -B "$d/../round-2/browser.py" target/question-check target/browser-check --dialogue
node "$d/review.cjs" target/question-check/*/target/reviews/*.html
python3 -B "$d/restore.py" target/train-check --jobs 4
cargo test --locked -p kernel --test moving_set --test edit --test contact_meter -- --include-ignored --nocapture
cargo test --locked --workspace --lib --bins -- --include-ignored --nocapture
cargo test --locked --workspace --test m4 --test m5 -- --include-ignored --nocapture
```

For the film, use a fresh project nested under `target`. Its empty
`.git` marker isolates the rehearsal. The first command trial
included `--trace`, which requires a timeline or dialogue. This
scene has neither, so the film checks the saved PNG directly.

```sh
e="$PWD/target/debug/eng"
d=docs/milestones/night-5/notes
s=scenes/look/crossing
p=target/alpine-pause
mkdir -p "$p/.git"
cp -r "$s"/show.world "$s"/rules "$s"/models "$p"
(
    cd "$p" || exit 1
    printf '100 save I lose the wheel spokes in shadow. Try a brass edge on each spoke.\n' > notes.txt
    printf '# no physical input\n' > none.keys
    printf '0 1 +pointer_inside +pointer_x=2 +pointer_y=3\n' > pointer.log
    "$e" play show.world --rules rules --rehearse-notes notes.txt \
      --note-frames editor --for 105 --keys none.keys --inputs pointer.log \
      --audio off --pad off --size 1920x1080 --render pbr
    "$e" resume review/notes/*/state.snapshot --ticks 0 --hashes restored.txt
    printf 'notes\nreview 2\nquit\n' | "$e" live show.world
)
"$e" film "$s/show.world" --rules "$s/rules" --render pbr --ticks 360 \
  --size 1920x1080 --out "$p/train"
python3 -B "$d/film.py" "$p" "$p/train" "$p/demo.mp4"
```

The test files carry checksums for detecting changed evidence.
A person with write access could create new files and checksums.
A note records an observation. It conveys no authority to make
a review decision.
