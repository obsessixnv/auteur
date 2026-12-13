# Where the trail walk still loses its balance

**Open, measured during the round 3 review.**

The full five-flag test now includes the two falls the critic found
and one additional shift from calibration. All eight complete courses
pass. An evenly spaced sweep still finds trouble near the top of
the ramp and around the sharp left turn. Avoid extrapolating from
the eight starts to a general-purpose walker.

## Short approaches

The [calibration tool](../../crates/cli/examples/trail.rs) measures
the first four legs only. It stops early if the pelvis is
tipping, too low, off heading or off the path. Count a stop as a failure even
if the figure might recover. This sweep applies the X displacement
in single precision after loading. The 64 origins are the midpoints
of equal intervals from −3 to +3 mm.

```sh
cargo build --workspace --locked --example trail
python3 -B - <<'PY' | WORKERS=8 target/debug/examples/trail | sort -n
for plant in (.108, .111):
    for i in range(64):
        print('1828', 'origin='+str(((i+.5)/64-.5)*.006), 'plant='+str(plant))
PY
```

Rows 0–63 use the previous footprint width with the new climb.
Rows 64–127 use the final controller. Column three is the last
tick observed. The two final columns report the change in foot
height between contact with boards three and four, in metres.

| X shift in mm | Last tick out of 1828 with 22.2 cm between the soles |
| ---: | ---: |
| −2.109375 | 947 |
| −1.453125 | 1544 |
| −1.265625 | 963 |
| −0.140625 | 1422 |
| +0.140625 | 1511 |
| +1.734375 | 965 |
| +2.765625 | 916 |

For the first failing approach, this prints the pelvis, footing
and accumulated slip every six ticks.

```sh
echo '1828 origin=-0.002109375' | TRACE=6 target/debug/examples/trail
```

## Recreate the critic's second case

To reproduce the filmed start, apply the half millimetre in decimal
before converting to single precision. Applying it after loading
missed this failure. At `7c476fb` the chest landed at Y 0.54930925 m
at tick 1850. The final state was `1911ce0a1b676b6d`.

```sh
mkdir -p target/night4/step
python3 -B - <<'PY'
from decimal import Decimal
from pathlib import Path
src = Path("scenes/body/trail.world")
rows = []
for r in src.read_text().splitlines():
    key, *values = r.split()
    if key.endswith(".position") and 10 <= int(key.split(".")[0]) < 40:
        values[0] = str(Decimal(values[0]) - Decimal("0.0005"))
        r = " ".join([key, *values])
    rows.append(r)
Path("target/night4/step/decimal.world").write_text("\n".join(rows)+"\n")
PY
target/debug/eng film target/night4/step/decimal.world --rules scenes/body/trek \
  --ticks 2418 --size 960x540 --out target/night4/step/film
```

The [revised film](night-4-films/retested-step.mp4) ends at
`414376fe7c405104`. The unshifted [earlier film](night-4-films/hiker.mp4)
uses the original round 3 controller.
