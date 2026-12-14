#!/usr/bin/env bash
# Use a complete output from rebuild.sh.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export ENG=${ENG:-target/release/eng}
kit=scenes/look/depot
here=$(dirname "$0")
root=${1:?pass the folder from rebuild.sh}
d=$root/second
"$ENG" film "$d/show.world" --timeline "$d/show.timeline" --ticks 1799 \
    --size 1280x720 --render pbr --out "$root/film" --hashes "$root/movie.hashes" >"$root/film.log"
tail -2 "$root/film.log"
"$ENG" run "$d/show.world" --timeline "$d/show.timeline" --ticks 1799 --hashes "$root/logic.hashes"
cmp "$root/movie.hashes" "$root/logic.hashes"
"$ENG" run "$root/first/show.world" --timeline "$d/show.timeline" --ticks 1799 --hashes "$root/first.hashes"
cmp "$root/movie.hashes" "$root/first.hashes"
wc -l "$root"/{movie,logic,first}.hashes
"$ENG" look "$root/film/film.mp4" --against "$kit/moon" --out "$root/proposal"
python3 -B "$here"/../../depot/fit.py "$d"
