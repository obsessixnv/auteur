# Sentence to playable

[Open the first games, results and films](first/README.md) ·
[Check the original timing and early builds](first/d3.txt) ·
[See the new games from the same ten briefs](repeat/README.md) ·
[Check the second run](repeat/d4.txt) ·
[Open the ten unseen briefs and playable results](new/README.md) ·
[Check the third run](new/d5.txt) ·
[See ten more games with all launches counted](strict/README.md) ·
[Inspect the stricter test](strict/d5.txt).

Each line of [the first list](first-briefs.txt) is one brief. An author
receives only their own sentence and the same administrative instructions.
Every invitation uses a new agent with no inherited conversation. Authors
can edit files and use standard Python as an MCP client. They receive no
client, game templates, source code, examples from other authors, hints
from the evaluator or information about the rest of the benchmark.

The only project material in a new room is a copy of
[the guide](../../game-author.md) and a launcher for the MCP server over
standard input and output. The isolation boundary is an instruction to
stay inside the room on a shared filesystem. It is not an OS sandbox.
At most three authors run concurrently. No author can see the scores while
working under those instructions.

## Author invitation

The first line gives the single brief. Substitute the absolute path of
the room for ROOM in the remaining instructions.

> You are a fresh game author. Your only room is ROOM. Read only its
> docs/game-author.md, your own new files, and outputs from its MCP server.
> Do not inspect the server, repository, other directories, links, or any
> other material. No external access, other engine commands, dependencies,
> git, or delegates. Use ordinary editing and Python 3 standard library with
> -B inside the room. From its game/ directory launch ../server
> [recording.log] for the actual stdio MCP service for game.world and
> rules/. Design a small original visible game playable by a person.
> Produce game/game.world, game/rules/*.ts, game/play.keys, game/win.log and
> game/lose.log. Verify won and lost with the same game files via separate
> cold MCP runs, ordinary playable inputs only. Include a short NOTES.md in
> the room listing controls, commands with tick counts to reproduce, visible
> results, obstacles and anything the guide missed. No private thoughts.
> After five failed attempts at one step record and leave it. Do not ask
> questions or wait. Return a concise result.

## Evidence and timing

[The recorder](studio.py) starts a monotonic timer immediately before
sending each invitation. Time includes dispatch, reading the guide,
authoring, compiling, runs, fixes and verification. It stops on the first
pair of successful MCP replies for won and lost on a single revision, in
separate processes that exit cleanly. The game may have improved after
the first playable revision. The transcript preserves the launch files,
requests, replies, edits, exit codes and elapsed nanoseconds. A cold trial
with edited files or a fork cannot establish a result. The launch revision
covers the world, keys, rules and assets. The two logs are hashed separately.
The median uses the first confirmed pairs from successful authors. Time
spent waiting in the queue for an author slot is excluded.

[The verifier](score.py) reconstructs the first playable revision from
the launch files and checks the submitted version as well. Each version
runs in two new `eng live` processes without the author. Both the score
and the state hash must agree with the corresponding recorded MCP reply at
the same tick. This only establishes reproducibility. The evaluator also
inspects each brief, the rules, playable inputs, pictures and reported
outcomes before counting it.

With the matching source revision built at `target/debug/eng`, from the
repository root, run

```sh
python3 -B docs/milestones/night-4-authors/score.py first
```

Set `ENG` to an absolute executable path to use a different local build.
The revision and guide digest for each author are in `start.json`.
For a second line of evidence, `bindings.py first` checks the recorded
actions against the key tables and the pointer and text input ranges.
It silences each member of each winning run, leaving the other inputs
alone. A victory that survives a missing participant needs investigation.
This static check cannot establish keyboard comfort or detect every
physically impossible key combination.

On a machine with a display, `windows.py first` opens real play windows
for the winning and losing logs and replays the resulting recordings.
It directs sound to the local ALSA null device on Linux. Each command
also accepts any subset of room numbers after the batch name.
To test the actual build that stopped the timer, give either
`windows.py` or `bindings.py` the extra argument `--earliest`.
These runs reconstruct each input's exact files from the launch
record, even when the author submitted a newer build.

Run `python3 -B docs/milestones/night-4-authors/timing.py first`
in a checkout with the authoring history to recalculate the median.
This independent calculation reads the raw nanoseconds, checks the
brief and hashes the version of the guide at each launch commit.
With the original working directories still in `target/`,
`--originals` also compares all ten manifests, guides and transcripts
byte for byte or, for JSON manifests, field by field. This can catch
a broken archive or a time that contradicts a server's event order.
A person with write access to every copy could still rewrite a
self-consistent history. The recorder provides no outside timestamp.

For a new experiment use a new batch of rooms. For example, before the
first invitation in a clean workspace, run

```sh
python3 -B docs/milestones/night-4-authors/studio.py start first 1
```

To use an author's recorded client commands, `studio.py open first 1`
creates a disposable copy under `target/` with the original relative
launcher name. On Linux, change into the directory it prints and follow
that room's `NOTES.md`. This opens the ordinary MCP service without
writing to the benchmark tape. `films.py first 1` draws a winning run and
checks its state against the recorded MCP answer.

After the author has finished, `score.py first 1 --collect` archives the
completed room. Collection is for the original experiment. Replay needs
only the committed files.

## Hesitating during a run

For D2, [hesitate.py](hesitate.py) takes the first ten submitted
recordings. It delays the middle press and the rest of that player's
controls by one, three or six ticks, preserving the prefix and other
players' timing. Run it with `python3 -B hesitate.py first`.
[Complete output](first/d2.txt) includes the one crash landing.
A game can arrive at the same state after different input timing.
These trials supplement the original same-revision proof. They do
not increase its numerator or measure the time until a person learns
the controls.

## Checking the guide revision

See the [original obstacles and fixes](repairs.md).
The repeat uses exactly the first ten sentences, each with a fresh
author and an empty room. Replace `first` with `repeat` in the
verification commands above. All authors in one batch receive the same
guide. The two batches can differ in game complexity and time spent
polishing the game before testing either outcome.

From the repository root, `python3 -B docs/milestones/night-4-authors/captions.py first --earliest`
reconstructs both first-playable runs in each room. It asks for status
after every tick, checks every tick hash before and after the query,
then checks the last state and score against the author. A warning
appearing on twenty ticks counts twenty times. Omit `--earliest` to
check the submitted revisions instead. This detects a caption that is
too long for its button. A label obscured by geometry still needs a
picture.

Also run `python3 -B docs/milestones/night-4-authors/harbour.py` from
the root on a machine with a display. For the two tugboat games, this
splits each recording at the player boundary. Two separate processes
supply player-one inputs on the helm and throttle windows. A guest
sends the throttle over loopback. The check compares both windows
and a cold replay against the original score and hash. It checks every
recorded key change, including the host's session size. This tests that
the two seats work while keeping the original authors' files intact.

For the rooftop game, `python3 -B docs/milestones/night-4-authors/previews.py`
reconstructs both launches where a film failed in the original author
session. It feeds the recorded requests to a new MCP server twice.
All successful tick hashes must stay the same. Both failed frames must
now render, and every PNG from the two runs must match.

The repeat author of Whistle Bay measured docking at zero heading.
[Check the repair](docking.py) with
`python3 -B docs/milestones/night-4-authors/docking.py`. The test adds
14 ticks of starboard after the throttle closes. It measures all four
hull corners from the actual body transform. The submitted game wins
with 29.27 centimetres outside the berth. A separate copy projects the
hull onto both dock axes before counting time at rest. It rejects this
route and keeps the original win and loss. This preserves the trial,
the author's submission and the full record of the defect.

## Ten unseen briefs

[See the ten games, films and author notes](new/README.md) or inspect
[the verification output](new/d5.txt). All ten first authors delivered
both endings. Four demonstrated both on the first two launches with
a named input. Five did so on the first launch of each eventual proof
file, a different count because an earlier preview may have another name.

[All ten sentences](new-briefs.txt) were committed at `a9bbf94`
before the first invitation. [The timing check](timing.py) compares
their order and spelling with that commit for every author. It also
checks that the new sentences share no exact prompt with the first
ten after removing case, spaces and punctuation differences. Human
review of the briefs still matters for originality.

One author has one room and one attempt to turn the brief into a
game. That attempt includes their first launch, any mistakes and
any revisions before they return it. The agent can test a move or
preview a picture without finishing the game. [The launch count](starts.py)
reports those partial runs along with rejected game files and the
stricter count using the first two launches with any named input.
In Reedlight the first was a four-tick preview with `check.log`.
[The follow-up](after_wait.py) checks this ordering against the tapes and
continues the unfinished hesitation runs for another eleven seconds.
A second author never steps in for a failed game.

Use `new` in the verification commands above. Run these additional checks
from the repository root in the same environment.

```sh
python3 -B docs/milestones/night-4-authors/starts.py new
python3 -B docs/milestones/night-4-authors/after_wait.py
python3 -B docs/milestones/night-4-authors/check_text.py
python3 -B docs/milestones/night-4-authors/keyboard.py new
python3 -B docs/milestones/night-4-authors/challenge.py
python3 -B docs/milestones/night-4-authors/duo.py 4 8
```

[Keyboard reconstruction](keyboard.py) works backwards through key names.
It finds a set of keys whose complete output gives each recorded held
state, then applies the table forwards to check that result. The numbers
after each version give the maximum keys held per seat and the number
of seat changes with at least one key held. Mouse and text input have
separate event checks. The command keeps a list of supported physical key
names for these games. A new keyboard layout may need a new entry.

[The extra challenges](challenge.py) leave the submitted files intact.
For example, the bakery check uses the positions and rotations of the
mouse and beams on every tick. The curling check measures the stones
after the slide. The [two-window trial](duo.py) gives each player a
separate process and checks both scores, every held input and the replay.
All window tests here use scripted players. None measures how easily
a new human player understands a game.

## First two launches including previews

[Ten further sentences](strict-briefs.txt) · [Test fixed in advance](../../decisions/0086-first-launches.md)

The [fourth trial](strict/README.md) fell short. Eight games proved
both results immediately. One had a bridge collision shortcut. Another double-counted misses.
The [original output](strict/d5.txt) and [independent review](strict/review.txt)
preserve both startup errors, the three deliveries with an edit
before exit and the six credible first attempts that remain.

This additional diagnostic includes a process started without an
input file. A preview is useful but cannot prove both endings. No
launcher error or later success can take the place of an earlier
invocation. [The counter](openings.py) reads the launch records and
checks the identities of the earliest two independent proofs. It
rejects a timeout, an edited session, a fork, a failed reply or an
unclean exit in the first two processes.

The older three trials recorded only starts that reached the relay.
They produced both results in the first two such launches for 0/10,
1/10 and 0/10 games respectively. The [new recorder](studio.py) also
marks each launcher entry before it checks the directory, arguments
or files. This adds a second timeline in `attempts.jsonl`. A launch
without a matching entry invalidates the count. The check against
the original room files is only available on the trial machine. The
archive cannot independently prove who wrote a file.

Use the commands above with `strict` for the fourth group. Also run
the following checks from the repository root.

```sh
d=docs/milestones/night-4-authors
python3 -B "$d/test_openings.py" -v
for group in first repeat new strict
do
    python3 -B "$d/openings.py" "$group"
done
python3 -B "$d/duo.py" --strict 4 8
```

The counter exits unsuccessfully if the strict group falls short of
nine pairs. Even a high count only establishes what the recordings
proved. Check the game, its pictures and what a player can actually
do before giving it credit.

### Inspect both revisions

After collecting a room, the following commands reproduce the submitted
win, give the review copy its [soundtrack](../../decisions/0087-review-sound.md)
and compare all pictures twice on the same display hardware. Run from
the repository root. Add one or more room numbers after `strict` for the
first and third commands, or after the filename for the second.

```sh
d=docs/milestones/night-4-authors
python3 -B "$d/films.py" strict
python3 -B "$d/review_audio.py"
python3 -B "$d/pictures.py" strict
```

To check the archived films without writing them, run
`python3 -B "$d/review_audio.py" --verify`. This renders the same route
in a fresh folder and checks the encoded video, sheet samples,
input and state hashes, timing and audio. It needs the original
graphics and encoder setup for an exact match.

The first two commands in the block write the reviewed films. The last puts the
comparison sheets under `target/night4/author-evidence/strict`. Each
picture corresponds to a recorded state. The first row shows tick one
and the midpoint of the winning recording. The bottom row shows the
win and loss at their measured ticks. A film includes a further half
second for reading the result. A game can report its result a tick
before the author reads it. Use the actual reply tick to match a hash.
