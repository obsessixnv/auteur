# Four seats, three games

Run these commands from the repository root with a built `eng`. Use
`target/debug/eng` if the program is outside your search path.

```sh
eng play games/sundae/game.world --rules games/sundae/rules
eng play games/piggy/game.world --rules games/piggy/rules
eng play games/tub/game.world --rules games/tub/rules
```

Choose **2**, **3** or **4** players before pressing **Enter**.
Clicking the player count cycles it. Click Start to play. Escape closes
the window. Each player uses the left and right button in their pair.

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
eng host games/sundae/game.world --rules games/sundae/rules --players 4 --pad off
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

## Piggy Airlines

[Watch the flight](../docs/milestones/night-4-films/b1-piggy.mp4).

The plane is a pig. The cabin is in the luggage. Everyone **holds** the
side called out above the wing, then changes together when the crosswind
reverses. The timer shows when the next reversal is due. A late correction
can tip the crates. Too much accumulated tilt, a lost crate or broken
stack on landing ends the flight.

## Tub Club

[Watch a team empty the bath](../docs/milestones/night-4-films/b1-tub.mp4).

Wash all four bubbles into the dark plughole. Your number marks the
quadrants you control. **Hold** left to use a side jet, right for an end
jet. The water pushes towards the middle. Release to coast. Switch from
one jet to the other to get around the orange bumpers. A bubble that
crosses the centre line changes hands.

## Repeat the checks

```sh
cargo test --locked --workspace --bin eng --test party --no-fail-fast -- --nocapture
python3 games/play_party.py
python3 games/local_party.py
```

The first Python check opens a real window for a win and a loss in each game
and checks its recorded inputs with `eng live`. It needs a display.
The Rust checks also replay the seat mappings through the gamepad event
decoder, test every team size, and take one player away at a time.
The keyboard and gamepad traces are scripted.

[party.py](party.py) rebuilds the sets. [party_inputs.py](party_inputs.py)
regenerates the input logs. `team2.log`, `team3.log` and `team4.log`
supply separate player streams. `shared.log` is the winning four-seat
keyboard layout. `idle.log` starts a four-seat game, then does nothing.

The second window check starts a host and three independent guests
with the real loopback transport. It compares all four outcomes and
displayed state hashes, checks every input transition against its
source file, then verifies a cold replay. It repeats the checks with
a host trying all the shared keyboard shortcuts while its guests idle.
Those runs must lose.
