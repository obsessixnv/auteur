# Walking on equivalent floors

**Open, found by the round 2 critic against `82514b4`.**

The 10 m walk and stop are reproducible on the original course. Both the
[Ubuntu run](https://github.com/obsessixnv/auteur/actions/runs/49050949132/job/150879639642)
and the [macOS run](https://github.com/obsessixnv/auteur/actions/runs/49050949132/job/150879639667)
give `mean to target 1.145 m/s, 12 joints measured at every tick, hash cef9e44865c5ccda`.
The original Linux run stays up for another ten seconds. These results
do **not** establish reliable balance on another level. Moving the centre
of the 16 m long static box by 1 mm leaves the whole walk on exactly the
same flat surface. The same controller falls before the fourth metre.

Reproduce the smallest change from the repository root with a built
`eng`. Keep the director's course unmodified.

```sh
mkdir -p target/night4/flat
sed 's/^1.position 0 -0.06 5$/1.position 0 -0.06 5.001/' \
  scenes/body/walk.world >target/night4/flat/centre.world
printf 'step 360\nbody 12\nstep 420\nbody 12\nquit\n' | \
  target/debug/eng live target/night4/flat/centre.world --rules scenes/body/stride
```

```text
ok tick 360 hash 0b715c60630f26ef
position [-1.3935013, 0.38751772, 3.7607515]
ok tick 780 hash a5dbeba1db3b1ec1
position [-2.4321022, 0.114167266, 4.0066466]
```

The critic varied each of the following independently, keeping the goal,
gravity, controls, gains and starting velocities fixed.

| Change | Pelvis height at tick 780, m | Forward position, m | Hash |
| --- | ---: | ---: | --- |
| Floor centre Z +0.001 m | 0.114 | 4.007 | `a5dbeba1db3b1ec1` |
| Floor length 16.01 m | 0.114 | 9.507 | `7965c922a0e9112d` |
| Every moving part X −0.001 m | 0.564 | 5.726 | `e30d5de9fa640647` |
| Every moving part X +0.001 m | 0.121 | 6.668 | `25eb0c657527667d` |

To close this finding, require the [original walk checks](../../crates/cli/tests/stride.rs)
on all five configurations with the same controller. Changing the motion
parameters to suit a particular floor, rounding the physics state or
deleting the original course would undermine the comparison.
