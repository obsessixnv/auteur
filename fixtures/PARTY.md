# Four seats, three games

## Pick a game

Each pitch fits on one page. The films show scripted four-player
sessions on the last course. All players ran on this machine.

| When you want to… | Pitch | 30 seconds with sound |
| --- | --- | --- |
| Take turns under pressure | [Sundae Relay](sundae/PITCH.md) | [Bring the scoop home](../docs/milestones/night-4-films/sundae.mp4) |
| Try to move as one | [Piggy Airlines](piggy/PITCH.md) | [Watch the yellow pilot](../docs/milestones/night-4-films/piggy.mp4) |
| Pass a problem to a friend | [Tub Club](tub/PITCH.md) | [Clear the eighth bath](../docs/milestones/night-4-films/tub.mp4) |

## Start a game

Run these commands from the repository root with a built `eng`. Use
`target/debug/eng` if the program is outside your search path.

```sh
eng play fixtures/sundae/game.world --rules fixtures/sundae/rules
eng play fixtures/piggy/game.world --rules fixtures/piggy/rules
eng play fixtures/tub/game.world --rules fixtures/tub/rules
```

Choose **2**, **3** or **4** players before pressing **Enter**.
Clicking the player count cycles it. Before starting, the host uses **A**
or **D**, the stick or the arrows on the menu to change the course.
Click Start or press Enter to play. Escape closes the window. Each
player uses the left and right button in their pair.

| Player | Shared keyboard | Own window |
| --- | --- | --- |
| 1 | A and D | A and D |
| 2 | J and L | A and D |
| 3 | V and N | A and D |
| 4 | Left and Right arrows | A and D |

On a Linux or Windows controller, use the stick, D-pad or west and north
face buttons. East changes the team size. South or Start begins the game.
The controller shares the first seat in its window. Use `--pad 1` for
a second device or `--pad off` for keyboard alone.

## Four linked windows

From the repository root, open one terminal per window. Start the first
command once and run the second in each of the other three terminals.

```sh
eng host fixtures/sundae/game.world --rules fixtures/sundae/rules --players 4 --pad off
eng join
```

Guest controllers default to 0, 1 and 2 in connection order. Override
with `--pad 0` through `--pad 3` or `--pad off` for keyboard alone.
Only the focused window gets the keyboard. For the other games replace both instances of
`sundae` with `piggy` or `tub`. Guests get their seats in connection
order, shown in their titles. The host starts the game after the last
window opens. Each window uses its own A and D or controller. The
session fixes the number of players. The shared keyboard shortcuts
are disabled in a linked session. Audio plays on the host.

Each player operates a physical figure. Allow a moment for the arm to
reach the pan or pump, or for the pilot's weight to shift. The four
operators have the same masses and drive limits as the
[walking character](../docs/milestones/night-4-films/walk.mp4).
An unoccupied station has a resting operator.

## Sundae Relay

[Watch a four-cook service](../docs/milestones/night-4-films/b1-sundae.mp4).

Pass one scoop along four pans into the green cup. Take turns from left
to right. With two cooks you each work two pans. With three, the first
cook gets the last pan too. Look for your number at the top. After the
scoop lands, **tap** left for a low toss under the hanging candy or right
for a high toss over the other sticks. A premature tap gets you nothing.
Syrup slows the scoop, but the pan melts it if you wait too long.

On the second course, pass the scoop back from the cup to the home
pan. The third course takes two round trips and changes the starting
cook after every turn. Follow the number at the top even if another
cook was at that pan on the outward run. The pan gets hotter with
each course. Listen for a low or high note as the scoop lands.

## Piggy Airlines

[Watch the flight](../docs/milestones/night-4-films/b1-piggy.mp4).

The plane is a pig. The cabin is in the luggage. Everyone **holds** the
side called out above the wing, then changes together when the crosswind
reverses. The timer shows the time to the next gust. Look at NEXT to
see which way to lean, then listen for a low note for left and a high
note for right. The note gives you 26 ticks (just over 0.4 seconds)
before the wind starts to build. Keep holding through two calls to the
same side. A late correction can tip the crates. Too much
accumulated tilt, a lost crate or broken stack on landing ends the flight.

The first course has four even gusts. The second has eight gusts of
different lengths. The storm has sixteen faster gusts and sometimes
hits twice from the same side.

## Tub Club

[Watch a team empty the bath](../docs/milestones/night-4-films/b1-tub.mp4).

Wash all four bubbles into the dark plughole. Your number marks the
quadrants you control. **Hold** left to use a side jet, right for an end
jet. The water pushes towards the middle. Release to coast. Switch from
one jet to the other to get around the orange bumpers. A bubble that
crosses the centre line changes hands.

The second course refills twice and swaps the two jets at every refill.
The third gives you eight baths in 35 seconds. Each operator can have
different plumbing. The arrow beside your number always shows your
**across** button. Use the other to wash up or down. Use one jet at
a time and listen for a chime as each bubble reaches the drain.

## Repeat the checks

```sh
cargo test --locked --workspace --bin eng --test party --no-fail-fast -- --nocapture
cargo test --locked --workspace --test levels -- --nocapture
python3 fixtures/play_party.py target/debug/eng --levels
python3 fixtures/local_party.py
python3 -B fixtures/check_party_sound.py
python3 -B fixtures/check_crews.py
```

The first Python check opens a real window for a win and a loss in each game
and checks its recorded inputs with `eng live`. With `--levels` it
also plays through the two harder courses of every game. It needs a display.
The Linux sound check uses a private ALSA output to verify the two notes.
The last check plays every advanced course with two and three seats.
The Rust checks also replay the seat mappings through the gamepad event
decoder, test every team size, and take one player away at a time.
The keyboard and gamepad traces are scripted.

[party.py](party.py) rebuilds the sets. [party_inputs.py](party_inputs.py)
regenerates the input logs. The sounds come from [chimes.py](shared/chimes.py).
`level2.log` and `level3.log` play the two advanced courses with four seats. `team2.log`, `team3.log` and `team4.log`
supply separate player streams. `shared.log` is the winning four-seat
keyboard layout. `idle.log` starts a four-seat game, then does nothing.

The second window check starts a host and three independent guests
with the real loopback transport. It compares all four outcomes and
displayed state hashes, checks every input transition against its
source file, then verifies a cold replay. It repeats the checks with
a host trying all the shared keyboard shortcuts while its guests idle.
Those runs must lose.

## Measuring the controls

The [scripted teams](party_players.rs) read the visible captions after
each tick. Compare a team following them with one making a consistent
mistake. The [experiment design](../docs/decisions/0060-scripted-teams.md)
gives the reaction times. These results measure the scripts. A human
playtest is still needed.

From the repository root, build the CLI and the experiment. The second
number in the trial command is the number of workers. It changes how
many independent worlds run at once.

```sh
cargo build --locked --workspace --bin eng --example party_trials
cargo test --locked --workspace --test players
target/debug/examples/party_trials 100 4 target/party-trials
python3 -B fixtures/party_replay.py --collect target/party-trials
```

This plays each level 100 times for each strategy, saves a log per
session and checks three replays per group in separate processes.
The last command writes `target/party-trials/night-4-players.csv` with
a row per trial. The finish column is the first tick with an outcome.
The hash is from the following tick, when the tally appears. Replace
the vertical bars in the last column with line breaks to get a normal
input log.

To check the [saved night 4 runs](../docs/milestones/night-4-players.csv)
without running the teams again, use `python3 -B fixtures/party_replay.py`.
Add `--all` for every replay. [Watch trial 98](../docs/milestones/night-4-films/choices.mp4)
with four seats on the first level of each game.

For a short diagnostic run, append a game name and optionally a level
number to the trial command. Use a separate output directory. The CSV
check always requires all games, levels, strategies and 100 trials each.

## Record and cut the finals

`python3 -B fixtures/record_finals.py` opens four local windows per game
and writes new recordings in `target/party-finals`. It uses separate
player streams and checks every change, every participant's final state
and a cold replay. The checked-in copies are the three `final.log` files.

```sh
eng highlight fixtures/piggy/game.world --rules fixtures/piggy/rules \
  --inputs fixtures/piggy/final.log --seconds 30 --include result \
  --out target/piggy-cut --size 960x540 --hashes target/piggy.hashes
python3 -B fixtures/check_finals.py
```

The check needs FFmpeg, ffprobe and a working graphics adapter. It
runs each recording from the beginning and cuts each film twice.
It verifies every picture, the source ticks, both audio streams in
the two copies, all uncompressed samples and the outcome. It also
checks the result of changing only the last pilot's final lean.
