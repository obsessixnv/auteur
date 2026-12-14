#!/usr/bin/env bash
# Compare with an empty counter under the B4 rules, this time in the new style.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export ENG=${ENG:-target/release/eng}
kit=scenes/look/depot
here=$(dirname "$0")
root=${1:?pass the folder from film.sh}
stage=$root/second
python3 -B "$kit/counter.py" "$stage" --samples --ticks 20
for clip in test test-empty
do
    "$ENG" film "$stage/$clip.world" --timeline "$stage/test.timeline" \
        --ticks 599 --size 640x360 --out "$root/$clip" --render pbr \
        --hashes "$root/$clip.hashes" >"$root/$clip.log"
    tail -2 "$root/$clip.log"
done
"$ENG" run "$stage/test.world" --timeline "$stage/test.timeline" --ticks 599 --hashes "$root/direct.hashes"
cmp "$root/test.hashes" "$root/direct.hashes"
"$ENG" look "$root/test" --against "$kit/moon" --out "$root/look"
"$ENG" look "$root/test-empty" --against "$kit/moon" --out "$root/empty-look"
python3 -B "$here"/../../depot/counter_check.py "$stage" "$root" "$root/proposal"
