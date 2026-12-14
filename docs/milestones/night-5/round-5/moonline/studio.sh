#!/usr/bin/env bash
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export ENG=${ENG:-target/release/eng}
here=$(dirname "$0")
root=${1:?pass the folder from rebuild.sh}
python3 "$here/studio.py" "$root"
for sample in first second again sky
do
    subject="$root/$sample/studio.world"
    if test "$sample" = sky; then subject="$root/sky.world"; fi
    "$ENG" film "$subject" --timeline "$root/views.timeline" --ticks 719 --size 480x270 \
        --render judge --out "$root/studio-$sample" --hashes "$root/$sample.trace" >"$root/$sample.log"
    tail -2 "$root/$sample.log"
done
"$ENG" run "$root/first/studio.world" --timeline "$root/views.timeline" --ticks 719 --hashes "$root/studio.trace"
for take in first second again
do
    cmp "$root/studio.trace" "$root/$take.trace"
done
wc -l "$root"/{first,second,again,studio}.trace
cmp "$root"/studio-{second,again}/film.mp4
sha256sum "$root"/studio-{second,again}/film.mp4
