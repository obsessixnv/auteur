# Last train to the pasture

Carriage 07 is climbing the pass. Two porters have one first-class ticket
and a wheel of Emmental with very definite ideas about where to get off.

## Share a keyboard

From the repository root, with a built `eng`, run

```sh
s=scenes/look/crossing
d="$s/dispatch"
e=target/debug/eng
"$e" play "$s/dispatch.world" --rules "$d/rules" --dialogue "$d/dispatch.dialogue" --render pbr
```

One porter handles the ticket inspector with Up, Down and Enter, or clicks
a reply. Take as long as you like. You can hand the conversation to the
passenger or change the booking. For Czech, add `--strings "$d/cs.strings"`.
Names and replies come from [English](dispatch.strings) or [Czech](cs.strings).
The coach markings CIMA ALTA, 07 and 1912 are painted scenery. Rebuilding
the [crossing](../README.md) reads them from `../carriage.strings`. They
stay the same when you switch dialogue languages.

The other porter drives. **Wait for the panel to close**, then hold A for
left or D for right. Aim for the far end of the track before the cheese
leaves the rack. A catch needs a quarter second on the cart floor. The
first porter can also play both parts. Escape closes the window.

## Film a trip home

```sh
"$e" film "$s/dispatch.world" --rules "$d/rules" --dialogue "$d/dispatch.dialogue" \
  --inputs "$d/pasture.log" --ticks 960 --render pbr --size 1280x720 \
  --out target/dispatch-film --hashes target/dispatch-film.hashes
```

All four recordings last 16 seconds with this command. Use a fresh output
path and replace the input log to see another ending.

| Recording | Ending | What to watch |
| --- | --- | --- |
| [pasture.log](pasture.log) | `pasture` | The cheese asks for a visit home. Player 2 catches it on the right. |
| [fondue.log](fondue.log) | `fondue` | A pointer order for the hut. The porters share a keyboard and catch lunch on the left. |
| [express.log](express.log) | `summit` | Return to the ticket inspector, then send the entire rack up the lift. |
| [valley.log](valley.log) | `valley` | Order lunch but steer right. Watch the wheel drop below the bridge. |

## Check the routes

```sh
python3 -B "$d/trials.py" --eng "$e" --out target/dispatch-check --jobs 3
```

[The check](trials.py) plays 20 variations per ending with 30 seconds per
process. It saves logs, traces, hashes, replies and `results.tsv` in a fresh
directory. Each missed catch repeats a successful conversation with either
no steering or the steering reversed. The check compares the reported
ending against the actual motion of body 2300 and counts consecutive
ticks seated in the cart.

The [station rule](rules/station.ts) positions the train, rack and cart.
The cheese rolls under gravity using a ball collider. Its painted rind
comes from the [local recipe](props/emmental.recipe). Run
`python3 -B "$d/stage.py"` to rebuild the [world](../dispatch.world), wheel,
maps and four PCM sounds from the existing crossing and Python standard
library. The fixture uses seed 51027 and costs zero. The sound brief is
a mountain breeze with two bird calls, a double bell, a latch and an
ascending chord. No external service is involved.
