"""Build one playable edition of the Sonnenpass freight yard."""
from argparse import ArgumentParser
import csv
from math import sin, cos
from pathlib import Path
from random import Random
from shutil import copyfile
import sys
import subprocess

HERE = Path(__file__).resolve().parent
DEPOT = HERE.parent/"depot"/"set"
STYLES = ("stylised", "semi-realistic", "realistic")

# The two outgoing loads have equal footprints, with room between the
# individual cases for an arm to reach them. Masses are in kilograms.
LOADS = (
    (("suitcase",6), ("firstaid",.72), ("helmet",.48), ("radio",2.4),
     ("bedroll",1.3), ("rope",1.1), ("rucksack",4.1), ("boot",.86),
     ("lantern",1.6), ("picnic",2.7)),
    (("churn",5), ("kettle",.93), ("turntable",4.3), ("bell",1.1),
     ("suitcase",5.5), ("stockpot",1.8), ("rucksack",4.3), ("scale",1.4),
     ("cheese",3.9), ("bedroll",1.15))
)


def cargo(out, seed):
    with (DEPOT/"manifest.tsv").open() as f:
        stock = {line["slug"]:line for line in csv.DictReader(f, delimiter="\t")}
    models = out/"goods"
    models.mkdir()
    for p in (DEPOT/"models").glob("*.png"):
        copyfile(p, models/p.name)
    rng = Random(seed)
    lines = []
    for side, row in enumerate(LOADS):
        for slot, (item, weight) in enumerate(row):
            for ext in (".gltf", ".recipe", ".bin"):
                copyfile(DEPOT/"models"/(item+ext), models/(item+ext))
            i = 400+side*10+slot
            x = (1 if side else -1)*(4.94+.747*(slot%5)+rng.uniform(-.041,.041))
            z = 1.00+1.63*(slot//5)+rng.uniform(-.26,.26)
            y = float(stock[item]["height"])/2+rng.uniform(.016,.052)
            theta = rng.uniform(-.485,.485)
            lines += [f"{i}.body dynamic",f"{i}.model goods/{item}.gltf",f"{i}.shape fit",
                      f"{i}.position {x:.7f} {y:.7f} {z:.7f}",f"{i}.mass {weight}",
                      f"{i}.rotation 0 {sin(theta/2):.7f} 0 {cos(theta/2):.7f}"]
    return lines


def build(dest, style, seed):
    import alpine
    import cast
    import station
    dest.mkdir(parents=True)
    lines = ["# Sonnenpass. The two freight bays are ready for dispatch.",
             "world.gravity 0 -9.81 0", "world.contacts fresh", "world.substeps 48",
             "world.impacts loose"]
    lines += station.build(dest, style)
    lines += cargo(dest,seed)
    lines += cast.actors(dest,style)
    lines += alpine.landscape(dest,style)
    lines += (HERE/"cameras.txt").read_text().splitlines()
    (dest/"yard.world").write_text("\n".join(lines+["world.complete",""]))
    (dest/"play.log").write_text(cast.performance(seed))
    copyfile(HERE/"show.timeline",dest/"show.timeline")
    print(f"{style} seed {seed}, {sum('.body ' in row for row in lines)} bodies, "
          f"{sum('.body dynamic' in row for row in lines)} dynamic")


if __name__=="__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--style",choices=STYLES)
    p.add_argument("--seed",type=int,default=51001)
    args = p.parse_args()
    if not args.out.resolve().is_relative_to(Path("target").resolve()):
        p.error("choose a new destination under target")
    if args.style:
        build(args.out,args.style,args.seed)
    else:
        for style in STYLES:
            subprocess.run([sys.executable,"-B",__file__,"--out",args.out/style,"--style",style,
                            "--seed",str(args.seed)],check=True)
