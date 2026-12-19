"""Use the gauges as travel indicators in a copy of First Lift."""

from argparse import ArgumentParser
import csv
from pathlib import Path
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from authoring.gauges import gauges
from authoring.margins import scanlines
from authoring.project import ENGINE, require, require_engine


def prepare(out):
    source = ROOT/"scenes/look/stylised"
    shutil.copytree(source/"models", out/"models")
    # Expose the cable car and camera fractions that the shot already computes.
    rule = (source/"rules/lift.ts").read_text()
    eye = "    const eye ="
    require(rule.count(eye) == 1, "Expected the First Lift camera move")
    (out/"rules").mkdir()
    (out/"rules/lift.ts").write_text(rule.replace(eye, '''    w.set("travel", t)
    w.set("pan", truck)
'''+eye))
    world = (source/"show.world").read_text().removesuffix("world.complete\n")
    world += "value.travel 0\nvalue.pan 0\n"
    art = gauges(out, life="travel", breath="pan", origin=(12, 309), bars=(132, 88),
                 colours=("ffbf53", "ee493d", "36a5af", "94ceda"))
    for name, panels in (("plain", ""), ("lift", art)):
        (out/f"{name}.world").write_text(world+panels+"world.complete\n")
        (out/f"{name}.levels").write_text(f"levels 1\nlevel valley {name}.world\nlevels.complete\n")
    fields = dict(line.split(" ", 1) for line in art.splitlines())
    return {f.split()[0]: tuple(map(float, fields[k.replace(".fill", ".panel")].split()))
            for k, f in fields.items() if k.endswith(".fill")}


def check(out):
    require_engine(ENGINE)
    out.mkdir()
    bars = prepare(out)
    ticks = [0, 60, 120, 180, 240]
    for name in ("plain", "lift"):
        args = [ENGINE, "run", name+".world", "--rules", "rules", "--levels", name+".levels",
                "--ticks", str(ticks[-1]), "--hashes", name+".hashes"]
        if name == "lift":
            args += ["--pictures", ",".join(map(str, ticks)), "--out", "frames",
                     "--size", "640x360", "--render", "judge", "--trace", "lift.tsv"]
        subprocess.run(args, cwd=out, check=True)
    states = (out/"lift.hashes").read_bytes()
    require(len(states.splitlines()) == ticks[-1]+1 and states == (out/"plain.hashes").read_bytes(),
            "Panels changed a state or replay finished early")
    with (out/"lift.tsv").open() as stream:
        values = {int(row["tick"]): dict(pair.split("=") for pair in row["values"].split())
                  for row in csv.DictReader(stream, delimiter="\t")}
    require(set(bars) == {"travel", "pan"}, "Expected both gauge bindings")
    for tick in ticks:
        png = (out/f"frames/tick_{tick:06d}.png").read_bytes()
        rows = list(scanlines(png, 640, 360, 640))
        for key, (x, y, w, h) in bars.items():
            row = rows[int(y+h/2)]
            # The enamel is brighter than the empty recess at the centre.
            lit = [max(row[4*i:4*i+3]) >= 70 for i in range(int(x), int(x+w))]
            expected = w*float(values[tick][key])
            require(lit == sorted(lit, reverse=True) and abs(sum(lit)-expected) <= 1,
                    f"Tick {tick} {key} lit {sum(lit)}, expected {expected:.2f} from the left")
            print(f"{tick:3} {key:6} {sum(lit):3}/{w:g} px, expected {expected:.2f}")
    print(f"Matched {ticks[-1]+1} states and {len(ticks)*len(bars)} fill lengths")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path, help="new directory for worlds, models and native pictures")
    check(parser.parse_args().out)
