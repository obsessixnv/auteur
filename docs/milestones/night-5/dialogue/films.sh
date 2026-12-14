#!/usr/bin/env bash
# Use a fresh folder under target. The two sets of PNGs need about 2 GB.
set -euo pipefail
e=${ENG:-target/debug/eng}
s=scenes/look/crossing
a=$s/dispatch
p=$(mktemp -d target/pasture.XXXXXXXX)
echo "$p"
args=("$s/dispatch.world" --dialogue "$a/dispatch.dialogue" --rules "$a/rules"
      --inputs "$a/pasture.log" --ticks 960)
timeout 30 "$e" run "${args[@]}" --hashes "$p/headless.hashes" --trace "$p/headless.tsv"
for lang in dispatch cs; do
  timeout 600 "$e" film "${args[@]}" --strings "$a/$lang.strings" \
      --render pbr --size 1280x720 --out "$p/$lang" --hashes "$p/$lang.hashes" \
      --trace "$p/$lang.tsv" 2>&1 | grep -v -E 'png$'
  cmp "$p/headless.hashes" "$p/$lang.hashes"
  cmp "$p/headless.tsv" "$p/$lang.tsv"
  echo "$lang 961 matching ticks and events"
  ffprobe -v error -show_entries stream=codec_name,width,height,avg_frame_rate,duration,nb_frames,channels "$p/$lang/film.mp4"
  sha256sum "$p/$lang/film.mp4" "$p/$lang/timeline.wav" "$p/$lang.hashes" "$p/$lang.tsv"
done
cmp "$p/dispatch/timeline.wav" "$p/cs/timeline.wav"
echo "same soundtrack"
python3 -B - "$p" <<'PY'
from pathlib import Path
import sys
p=Path(sys.argv[1])
active=0
for tick in range(961):
    name=f"tick_{tick:06}.png"
    diff = (p/"dispatch"/name).read_bytes() != (p/"cs"/name).read_bytes()
    assert diff == (42<=tick<=672), (name,diff)
    active+=diff
print(active, "different panels and",961-active,"identical frames elsewhere")
PY
