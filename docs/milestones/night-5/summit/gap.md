# Jump the channel

[Watch the take](../films/jump.mp4) · [Play the original](../../../../scenes/body/summit/gap/) · [Motor rule](../../../../scenes/body/summit/gap/rules/bank.ts)

Press Space or the south gamepad button. The hiker swings the arms
behind the body, compresses both legs, drives against the near
deck and tucks. The landing controller estimates where the centre
of mass will be on the way down. It draws in feet that reach too far
and gives a deep landing longer to recover. The target angles change.
Each limb still has to get there using the original motor.

This is a standing broad jump along +Z from a position near the
edge. The player supplies the press, with no change of direction in
the air. A second press within 130 ticks has no effect. The opening
extends from 0.28 to 0.5801 m. There is no third support surface.
The second jump lands on the far deck again. A repeated press is
tested, continuous jumping to the end of the platform is untested.

## What failed

- Version 1, `329b218`. [18/20](first-gap.txt). One rebound lasted
  five ticks. One anchor separated by 12.168 mm. Both crossed the
  opening. A lower trajectory alone could still cause a hard landing.
- Version 2, `937fa4f`. The legs reached down according to the
  trajectory and froze the prediction before impact. All
  [20 original cases](second-gap.txt) held, but the
  [second set](second-pair.txt) exposed two further failures.
  In 65415 the feet got too far ahead. The body pitched back, the
  legs recoiled and the fall was detected at tick 181, before the
  second request. In 65401 the second landing bounced.
- Version 3 measures both reach on approach and the depth of the
  crouch under load. Altering the knee extension late in the landing
  was insufficient on its own. In calibration, a candidate asked
  for a knee angle below the permitted range. The engine refused
  the command. The controller now bounds requests inside that range.
  The actual joint limits and the 10 mm separation check are unchanged.

## Measurements

| Run | Held | Evidence |
| --- | --- | --- |
| [Original starts](gap.txt) | 20/20 | 6,332 matching states, 26 ticks in flight and at least 5.309 cm heel clearance at rest |
| [New starts](gap-extra.txt) | 21/21 | 6,548 matching states. The generator detected identical inputs for 68275 and 68278 before scoring. Kept both origins and added 68281 to retain twenty distinct commands. |
| [Two presses, one world](pair.txt) | 20/20 | First heel margin at least 3.929 cm, second flight at least 39.155 cm forward, at most 2.206 mm separation over both jumps |
| [A painted surface](paint.txt) | 40/40 | Rebuilding the two jump boards and four ascent boards left the 28,685 state hashes unchanged |
| [Film replay](gap-film.txt) | 237/237 states | 1280×720 on this machine, mean 37.5 ms, slowest 974.6 ms |

*Is it an enormous step or a hidden push?* Each of the 41 single
jumps had 26 consecutive ticks in the air. Both soles cleared the
decks by at least 35.01 cm simultaneously. The test follows the
mass of all thirteen parts from the last contact on the near side
until the first one on the far side. Measured vertical acceleration
in flight was between −9.8101 and −9.8099 m/s². The probe checks the
edit stream, contact history, joint readings and an independent
replay. A large rebound fails. On 65415 the correction still allowed
four ticks of bounce on landing. A clean landing every time remains
a useful improvement.

## Run it

These commands start from the root of Auteur. The painted files are
generated inside `target`. Rebuild after changing either course.
Pass the original rules path to the painted world.

```sh
cargo build --locked -p cli --bin eng --example summit
p=docs/milestones/night-5/summit
python3 -B "$p/check.py" gap
python3 -B "$p/check.py" gap --fresh
python3 -B "$p/repeat.py"
python3 -B "$p/paint.py"

s=scenes/body/summit/gap
d=target/piste/gap
e=target/debug/eng
python3 -B scenes/body/summit/piste.py gap
"$e" play "$d/game.world" --rules "$s/rules"
"$e" run "$s/game.world" --rules "$s/rules" --inputs "$s/play.log" --ticks 236 --hashes target/gap.run
"$e" film "$d/game.world" --rules "$s/rules" --inputs "$s/play.log" --ticks 236 --size 1280x720 --out target/jump --hashes target/gap.draw
cmp target/gap.run target/gap.draw
```

[Decision 0097](../../../decisions/0097-summit.md) is provisional,
chosen unattended. Omit the workshop and load the helm world to undo.
The generated models use the existing local fixture code. No service
job, new dependency or director action.
