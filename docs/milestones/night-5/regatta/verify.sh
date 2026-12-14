#!/usr/bin/env bash
# Run from the repository root with a fresh output directory under target/.
set -euo pipefail
D=${1:?supply a fresh output directory}
mkdir "$D"
export PYTHONDONTWRITEBYTECODE=1
S=scenes/look/regatta
L=$D/logs
mkdir "$L"
ENG=target/release/eng
RACE=target/release/examples/regatta
cargo build --offline --locked --release -p cli --bin eng --example regatta
python3 -B "$S/build.py" --out "$D/course"
for i in 1 2 3 full;do
 args=()
 if test "$i" = full;then args+=(--full);fi
 "$RACE" "$D/course" "${args[@]}" |tee "$L/regatta-race$i" | grep -vE '^(frame |spot )'
done
for pair in fleet:take fleet:again full:full sky:sky;do
 world="${pair%:*}"; name="${pair#*:}"
 echo "$name"
 "$ENG" film "$D/course/$world.world" --timeline "$D/course/tour.timeline" --ticks 600 --size 1920x1080 --render judge --out "$D/$name" --hashes "$D/$name.hashes"
done
"$ENG" run "$D/course/fleet.world" --ticks 600 --hashes "$D/run.hashes"
for name in take again full; do cmp "$D/$name.hashes" "$D/run.hashes";done
wc -l "$D"/{take,again,full,run}.hashes
cmp "$D/take/film.mp4" "$D/again/film.mp4"
sha256sum "$D"/{take,again}/film.mp4
for i in 1 2 3 full;do
 f=take
 if test "$i" = full;then f=full;fi
 ffmpeg -v error -threads 4 -start_number 1 -i "$D/$f/tick_%06d.png" -frames:v 600 -pix_fmt rgba -f rawvideo - | "$RACE" --compare "$L/regatta-race$i" "$D/$f.hashes"
done
python3 -B "$(dirname "$0")/inspect_fleet.py" "$D" "$L/regatta-race1"

# Both variants contain a complete set of assets. Displace every balloon
# horizontally past the frame and make sure counting meshes no longer works.
python3 -B - "$D/course" "$D/offscreen" <<'PY'
from pathlib import Path
from shutil import copytree
import sys
a, b = map(Path, sys.argv[1:])
copytree(a,b)
path = b/"fleet.world"
def offset(line):
    if not line.strip():
        return line
    head, *rest = line.split()
    if head.endswith(".position") and int(head.split(".")[0]) <= 156:
        return " ".join((head, str(1000 + float(rest[0])), *rest[1:]))
    return line
path.write_text("\n".join(map(offset,path.read_text().splitlines()))+"\n")
PY
if "$RACE" "$D/offscreen" >"$L/outside" 2>&1; then
    echo "invisible fleet accepted"
    exit 1
fi
grep 'outside body ' "$L/outside"

for i in '' 2 3;do
 "$RACE" "$D/course" --pbr|tee "$D/pbr$i.dat"| grep -vE '^(frame |spot )'
done
"$ENG" film "$D/course/fleet.world" --timeline "$D/course/tour.timeline" --ticks 600 --size 1920x1080 --render pbr --out "$D/lit" --hashes "$D/lit.hashes"| tail -3
cmp "$D/lit.hashes" "$D/run.hashes"
for i in '' 2 3;do
 ffmpeg -v error -threads 4 -start_number 1 -i "$D/lit/tick_%06d.png" -frames:v 600 -pix_fmt rgba -f rawvideo - | "$RACE" --compare "$D/pbr$i.dat" "$D/lit.hashes"
done
