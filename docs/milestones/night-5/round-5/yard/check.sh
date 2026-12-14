#!/usr/bin/env bash
# Run after film.sh with the same destination.
set -euo pipefail
export PYTHONDONTWRITEBYTECODE=1
export ENG=${ENG:-target/release/eng}
export TIMER=${TIMER:-target/release/examples/yard}
out=${1:?supply the folder from film.sh}
kit=scenes/look/yard
logs=$(dirname "$0")
cargo build --offline --locked --release -p cli --bin eng --example yard

python3 -B "$logs/cables.py" "$out"
python3 -B "$logs/cast_check.py" "$out/stylised/yard.world"
python3 -B "$logs/fittings.py" "$out/stylised/yard.world"
python3 -B "$logs/starts.py" "$out" run
python3 -B "$logs/starts.py" "$out" judge
python3 -B "$logs/starts.py" "$out" pbr
cmp "$out/proof/51001.hashes" "$out/stylised/film.hashes"

for s in stylised semi-realistic realistic; do
    d="$out/$s"
    diff <(sed -n '/^```look/,$p' "$kit/$s/look.md") <(sed -n '/^```look/,$p' "scenes/look/$s/brief/look.md")
    "$ENG" look "$d/film/film.mp4" --against "$kit/$s" --out "$d/proposal"
    # The assessor must see new pixels before attaching any opinion to them.
    wanted=$(head -n 1 "$logs/$s/assessment.md" | cut -d' ' -f2)
    if grep -Fq "Input fingerprint \`$wanted\`" "$d/proposal/report.md"; then
        "$ENG" look "$d/film/film.mp4" --against "$kit/$s" --out "$d/judged" --review "$logs/$s/assessment.md"
    else
        echo "The $s movie changed. Read the new measurements and write a fresh review."
    fi
done
python3 -B "$logs/timing.py" "$out"
