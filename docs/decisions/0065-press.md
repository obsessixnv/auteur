# 0065. Put weight back over the shoes before extending the legs

**provisional, chosen unattended**

On the sixth knockdown of [the continuous test](../../crates/cli/tests/rise.rs)
the character tore a joint apart. A closer look changed the diagnosis.
The worst separation through the first impact and the following press
was 0.325 mm. The 19.886 mm gap came at elbow 54 on step 371 after
the hit, on the **second** landing. By then the shoulders were already
falling over the toes. Further changes to collision handling would have
addressed the consequence.

Replay the first five hits and inspect the sixth with
`echo '435 610' | FOLLOW=5 TRACE=2 target/debug/examples/rise`.
At sample 300 the centre of mass was 18 cm ahead of the left shoe
and still going forward at 0.15 m/s. After the change it was 1 cm
behind that shoe, going back at 0.35 m/s. At sample 360 the chest
was at 1.26 m instead of 0.70 m.

Change two targets in [the recovery controller](../../scenes/body/rise.py).
Bring the arms under the chest over 46 ticks and request 0.04 radians
at the elbow late in the press. The old goals were 51 ticks and
−0.1542366 rad. The hinge range is unchanged at −2.4 to 0.08 rad.
The servo still supplies at most 32 N m. No timing depends on the
size of the blow or the number of earlier falls. Actual motion depends
on ground reaction and the existing feedback from the feet and trunk.

## What counts

Keep the original tests including the long, uninterrupted series.
Add full trials of every known bad starting position from the earlier
sweeps and the first repair. A still frame cannot establish recovery.
[Film the exact series](../../scenes/body/ten.py) and compare the
simulated hashes before and after adding the observing camera. Match
the engine output to the end of each of the ten measured episodes.

The [survey](../../scenes/body/recovery_survey.py) is a shorter
diagnostic. It reports every missed start. It checks posture at a
particular time, ground support, joint violations and separation.
It cannot measure two more seconds of standing. The 200 extra cases
vary load, offset and yaw together. Keep the extra set separate from
the original grids.

Two runs of the survey gave the same 941 rows. The first 741 all
cleared the short checks. In the 200 extra cases the following two
were still prone at 440 ticks. The first lost all floor support for
two ticks during the attempt. They remain open, both on oblique
impacts at over 590 N.

```sh
cargo build --workspace --locked --example rise
WORKERS=10 python3 -B scenes/body/recovery_survey.py
printf '440 591 z=4.64 turn=0.246 runway=34\n440 604 z=3.35 turn=0.219 runway=34\n' | target/debug/examples/rise
```

Undo by restoring the two phase targets in `scenes/body/rise.py` from
`cd3ac77` and running `python3 -B scenes/body/rise.py`. This restores
the failure on the sixth hit. Keep the tests.
