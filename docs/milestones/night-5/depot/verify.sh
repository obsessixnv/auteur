#!/usr/bin/env bash
# Run from the repository root with a new folder under target.
set -euo pipefail
export ENG=${ENG:-target/debug/eng}
export PYTHONDONTWRITEBYTECODE=1
kit=scenes/look/depot
here=docs/milestones/night-5/depot
root=${1:?pass a fresh folder under target}
mkdir "$root"
stage=$root/set
python3 -B "$kit/build.py" --out "$stage"
diff -rq "$kit/set/models" "$stage/models"
for name in manifest.tsv show.world show.timeline shots.tsv
do
    cmp "$kit/set/$name" "$stage/$name"
done
python3 -B "$here/fit.py" "$stage"
python3 -B "$kit/counter.py" "$stage" --samples --ticks 20
for clip in test test-empty
do
    timeout 240 "$ENG" film "$stage/$clip.world" --timeline "$stage/test.timeline" \
        --ticks 599 --size 640x360 --out "$root/$clip" --render pbr \
        --hashes "$root/$clip.hashes" >"$root/$clip.log"
    tail -2 "$root/$clip.log"
done
timeout 90 "$ENG" run "$stage/test.world" --timeline "$stage/test.timeline" \
    --ticks 599 --hashes "$root/direct.hashes"
cmp "$root/test.hashes" "$root/direct.hashes"
timeout 120 "$ENG" look "$root/test" --against "$kit/brief" --out "$root/look"
timeout 120 "$ENG" look "$root/test-empty" --against "$kit/brief" --out "$root/empty-look"
timeout 150 "$ENG" look "$here/../films/depot.mp4" --against "$kit/brief" \
    --out "$root/review" --review "$here/assessment.md"
python3 -B "$here/counter_check.py" "$stage" "$root" "$root/review"
