"""Build the chapel tide bell for direct use or isolated offscreen inspection."""
import argparse
from pathlib import Path
import shutil
import sys

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring import belfry
from authoring.project import destination

ANCHOR = (0, 7.72, -24.64)
STUDIO = """world.sun -.691 .462 .873 1 .769 .557 9120
world.ambient .656 .739 .941 420
world.skylight .43
world.fog .109 .164 .197 .012
"""
# Coordinates relative to the axle, including the gameplay approach,
# mask, wheel bearing, underside and the rope at the hand.
VIEWS = [
    ((-.67,-4.32,4.89),(0,-1.03,0),53),
    ((-.239,-1.272,1.298),(-.009,-.96,.386),49),
    ((2.438,-.353,1.152),(1.382,-.088,0),47),
    ((.129,-2.678,.302),(0,-1.18,0),62),
    ((1.912,-3.499,1.017),(1.65,-3.61,.564),54),
    ((-1.719,.232,3.98),(0,-.728,-.214),45),
]


def inspect(out, district, resolution, jobs):
    with destination(out) as staged:
        unit = staged/"unit"
        report = belfry.build(unit, anchor=ANCHOR, resolution=resolution, jobs=jobs)
        for file in sorted(unit.iterdir()):
            file.rename(staged/file.name)
        unit.rmdir()
        light = STUDIO
        if district:
            shutil.copytree(district/"gate",staged/"gate")
            light = (district/"gate.fragment").read_text()
        lines = [light.rstrip(), (staged/"belfry.fragment").read_text().rstrip()]
        for i,(eye,target,fov) in enumerate(VIEWS,1):
            lines.append(f"{i}.view {fov}")
            for key, p in (("position",eye), ("target",target)):
                xyz = " ".join(f"{x+y:.8f}" for x,y in zip(p,ANCHOR))
                lines.append(f"{i}.{key} {xyz}")
        lines.extend(["world.complete",""])
        (staged/"scene.world").write_text("\n".join(lines))
        shutil.copytree(staged/"rules", staged/"review")
        (staged/"review"/"pull.ts").write_text(
            'rule("pull", w => { belfryStep(w, w.player(1).pressed("toll"), true) })\n')
        (staged/"pull.log").write_text("12 1 +toll\n13 1 -toll\n")
        (staged/"play.keys").write_text("e toll\n")
        (staged/"game.levels").write_text("levels 1\nlevel study scene.world\nlevels.complete\n")
    print(f"{out}/belfry.fragment  {report['triangles']} triangles  {len(report['models'])} batches")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("out", type=Path)
    p.add_argument("--district", type=Path, help="copy an existing district build behind the bell")
    p.add_argument("--resolution", type=int, default=1024, help="power of two, 16 to 2048")
    p.add_argument("--jobs", type=int, default=1)
    args = p.parse_args()
    inspect(args.out, args.district, args.resolution, args.jobs)
