# 0143 · Let a winning replay fail on measured motion

A correct end screen can hide a broken simulation. In the early [crane trial](0142-axial-links.md) a winning drive first exceeded 120 mm local anchor error on joint 51 at picture 673. Joint 52 reached 77.22 m of error at picture 748. Replaying the same drive with axial links also won and its worst error was 62.4 mm.

## How to check a game

Set `physics` on a case in auteur.json. The [agent guide](../../authoring/AGENT.md#catch-impossible-motion-in-a-winning-replay) lists the units. The optional budgets apply through the declared tick count. The check fails if a requested quantity has no samples. A tie keeps the earliest picture and lowest stable ID. A report names the level and local tick across restarts.

Use `run --levels … --trace … --physics peaks` for direct access. This appends one column to the existing trace. Each of three entries contains sample count, subject ID and maximum value for that picture. The entries cover linear speed, angular speed and positional joint error in that order. The kernel provides the actual velocity and post-solve pose at each sampled tick. A finite difference between pictures would miss fast spin and could measure a level reset as motion. For distance joints the allowed range already accounts for slack. Hinges and spherical joints should have coincident anchors. The angular limits judge remains separate.

This check measures the state visible at each recorded picture. A level transition can replace the source world before that picture. These observations cannot rule out a spike within a substep or in a discarded world. No new columns are emitted for older cases. The source check and package hash comparison use the same recording.

## Regression

Run `python3 -B -m unittest authoring.test_physics`. A six-tick scored win has a 5 m/s launch, 10 rad/s spin and 250 mm of excess anchor separation on its first picture. A smaller limit rejects the win without changing a state hash. A limit equal to the peak passes. The test also compares two recordings with different budgets and rejects missing evidence.
