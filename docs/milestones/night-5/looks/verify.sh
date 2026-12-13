#!/bin/bash
# Render the three studies into an unused directory, compare every picture,
# replay the simulation without drawing and re-score the delivered films.
set -euo pipefail
eng=${ENG:-target/debug/eng}
base=docs/milestones/night-5
mkdir -p target
root=$(mktemp -d target/look-check-XXXXXXXX)
echo "Writing evidence under $root"
for name in stylised semi-realistic realistic; do
    scene=scenes/look/$name
    from=("$scene/show.world" --rules "$scene/rules" --ticks 240)
    for run in a b; do
        "$eng" film "${from[@]}" --out "$root/$name-$run" --size 1280x720 \
            --hashes "$root/$name-$run.hashes" >"$root/$name-$run.log" 2>&1 ||
            { tail -n 10 "$root/$name-$run.log"; exit 1; }
        tail -n 2 "$root/$name-$run.log"
    done
    "$eng" run "${from[@]}" --hashes "$root/$name.hashes"
    cmp "$root/$name.hashes" "$root/$name-a.hashes"
    cmp "$root/$name.hashes" "$root/$name-b.hashes"
    python3 -B - "$root/$name" <<'PY'
from pathlib import Path
import hashlib, sys
x, y = (Path(sys.argv[1] + "-" + c) for c in "ab")
digest = hashlib.sha256()
for i in range(241):
    frame = f"tick_{i:06}.png"
    one = (x / frame).read_bytes()
    if one != (y / frame).read_bytes():
        raise ValueError(frame)
    digest.update(one)
print("241 PNGs identical. SHA256", digest.hexdigest())
PY
    cmp "$root/$name-a/film.mp4" "$root/$name-b/film.mp4"
    "$eng" look "$root/$name-a" --against "$scene/brief" --out "$root/$name-source"
done
python3 -B "$base/looks/check.py"
python3 -B "$base/looks/compare.py"
