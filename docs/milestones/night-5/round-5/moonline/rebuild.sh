#!/usr/bin/env bash
# Run from the checkout with a fresh directory under target.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
kit=scenes/look/depot
here=$(dirname "$0")
root=${1:?pass a fresh folder under target}
mkdir "$root"
cp "$kit/style.txt" "$root/line"
issue() {
    local output=$1 count=$2
    python3 -B "$kit/build.py" --style "$root/line" --out "$root/$output" --jobs "$count"
}
issue first 6
diff -rq "$kit/set/models" "$root/first/models"
for name in shots.tsv manifest.tsv show.timeline show.world; do
    cmp "$kit/set/$name" "$root/first/$name"
done
echo 'Sonnenpass agrees with the checked-in set'
cp "$kit/alternative.txt" "$root/line"
issue second 7
issue again 3
diff -rq "$root/second" "$root/again"
echo 'Moonline agrees at two worker counts'
cp "$kit/style.txt" "$root/line"
issue return 4
diff -rq "$root/first" "$root/return"
echo 'Switching back restores every byte'
python3 -B "$here/check.py" "$root"
