#!/usr/bin/env bash
# Record the same ten seconds in each finish. Run from the repository root.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
kit=scenes/look/yard
out=${1:?supply a fresh folder under target}
ENG=${ENG:-target/release/eng}
python3 -B "$kit/build.py" --out "$out"

for s in stylised semi-realistic realistic;do
 d="$out/$s"; echo "$s $d pbr"
 "$ENG" film "$d/yard.world" --rules "$kit/rules" --inputs "$d/play.log" --timeline "$d/show.timeline" --ticks 600 --out "$d/film" --hashes "$d/film.hashes" --render pbr --size 1280x720 2>&1 |grep -v 'tick_0[0-9]*.png'
 cmp "$out/stylised/film.hashes" "$d/film.hashes"
 ffprobe -v error -select_streams v -show_entries stream=codec_name,width,height,nb_frames,duration "$d/film/film.mp4" -of compact
done
