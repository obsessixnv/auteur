# A5. Moving the box on its rack

## Round 6 finding

The two original [deliveries](night-4-carry.txt) reproduced on
`a350b2c`. Both floor changes kept the original pickup geometry. The
critic changed just the starting Z coordinate of body 4. Both posts
are 300 mm deep and the box is 256 mm deep. A 20 mm shift still leaves
2 mm at the outside edge. There is no overhang.

| Initial offset | 20 kg result at tick 2910 | Final height (m) | Forward coordinate (m) |
| ---: | --- | ---: | ---: |
| −20 mm | On table | 1.190 | 10.819 |
| 0 mm | On table | 1.190 | 10.820 |
| +10 mm | On table | 1.190 | 10.820 |
| +11 mm | On side | 0.128 | 4.294 |
| +14 mm | On side | 0.128 | 5.424 |
| +16 mm | On side | 0.128 | 3.951 |
| +18 mm | On floor | 0.115 | 3.119 |
| +19 mm | On floor | 0.115 | 3.433 |
| +20 mm | On floor | 0.115 | 2.925 |

All positive integer millimetres up to 10 reached the table in the
critic's endpoint check. All six larger offsets tested failed. The
5 kg case reached its table on all seven starts checked, at 0, ±3,
±10 and ±20 mm. These endpoint observations alone cannot pass the
[carry judges](../decisions/0076-carry.md).

Reproduce on the round 6 revision from the repository root.

```sh
out=target/night4/load-shift
mkdir -p "$out"
cp scenes/body/tandem.director "$out/shift.director"
sed 's/^4\.position 0 1\.19 0\.322$/4.position 0 1.19 0.333/' \
    scenes/body/tandem.world > "$out/shift.world"
printf 'step 1500\nbody 4\nbody 10\nbody 110\nquit\n' |
    target/debug/eng live "$out/shift.world" --rules scenes/body/haul
```

```text
ok tick 1500 hash aa20722fd4f339a3
position [-1.297007, 0.12799744, 4.293799]
position [-6.3833284, -53.711426, 3.2444727]
position [-0.52362573, 0.3276386, 3.390952]
```

The critic reproduced this hash twice. At +20 mm I saw the lift reach
1.296 m at tick 300 but the box fell by tick 900. The finite floor
allows a fallen person to roll off it. That is why a chest can end up
far below the stage.

```text
ok tick 300 hash a4b05129cdcec7f5
position [-0.011581056, 1.2960078, 0.33625683]
ok tick 900 hash b455e761045a0f27
position [-0.038888406, 0.114997305, 2.8937964]
ok tick 2910 hash f2a8bede2b9dd72c
position [-0.034192044, 0.11499731, 2.9249153]
```

**Open at review.** Require the same unaltered support, separation,
upright, stepping, torque, distance, momentum and release checks on
actual shifted pickups. Cover the two boundary failures at +11 and
+20 mm, shifts towards the carriers and both loads. Keep every
original floor case. No moving supports, new grips or pose edits.
