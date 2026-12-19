"""Reproduce the model, replay and offscreen comparisons in decision 0278."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess

from . import attach
from .. import architecture, skyline
from ..art_direction import pairs
from ..art_direction.buffer import decode
from ..project import ENGINE, destination, digest, require

HOST = """world.sun .41 .53 .69 1 .73 .48 8700
world.ambient .54 .72 1 415
world.skylight .4
1.view 49
1.position 1.25 1.65 5.2
1.target .375 2 -2.5
2.body static
2.shape box 12 .5 11
2.position 1.5 -.25 .75
2.colour .32 .34 .41
3.body dynamic
3.shape ball .38
3.position -.95 1.25 .5
3.colour .96 .17 .045
3.driven .08
world.complete
"""
TICKS = 120


def fixture(folder):
    """Make an arcade with two material slots and no gameplay shapes."""
    drawing = dict(
        name="arcade", version=1, seed=528, budget=12500,
        materials=dict(
            pier=dict(slot=0, span=1.6, resolution=128, relief=True, base="c69878"),
            brass=dict(slot=1, span=.72, resolution=64, kind="metal", base="d49554",
                       emission=[.6, .25, .085])),
        assemblies=[dict(name="passage", id=400, at=[.375, 0, -2.5], material="pier", items=[
            dict(name="supports", op="courses", size=[.62, 2.4, .86], rows=6, columns=1,
                 at=[-1.81, 1.2, 0], repeat=dict(count=2, step=[3.62, 0, 0]),
                 bevel=.024, wear=.52, bed="pier"),
            dict(name="arch", op="arch", at=[0, 2.4, 0], span=3, rise=1.85,
                 thickness=.54, depth=.86, stones=9, key=.068),
            dict(name="fillet", op="arch_rail", at=[0, 2.4, .45], span=3, rise=1.85,
                 radius=.053, offset=.16, material="brass"),
            dict(name="bands", op="block", at=[-1.81, 2.36, 0], size=[.72, .11, .96],
                 repeat=dict(count=2, step=[3.62, 0, 0]), bevel=.018, material="brass")])])
    report = architecture.build(drawing, folder)
    (folder/"roll.log").write_text("0 1 +x=1\n30 1 -x\n54 1 +x=-1\n96 1 -x\n")
    return report


def replay(folder, name, world):
    source = folder/f"{name}.world"
    hashes = folder/f"{name}.hashes"
    source.write_text(world, encoding="utf-8")
    subprocess.run([ENGINE, "run", source, "--inputs", folder/"roll.log",
                    "--ticks", str(TICKS), "--hashes", hashes], check=True, timeout=30)
    states = hashes.read_text().splitlines()
    require(len(states) == TICKS+1 and all(line.startswith(f"{i} ") for i, line in enumerate(states)),
            f"Incomplete replay for {name}")
    return states


def inspect(out):
    stage = out/"stage"
    arch = fixture(stage)
    sky = skyline.build(out/"payload", source=HOST, drawing=False, jobs=2, draft=True,
                        centre=(.375, 0, -2.5), heading=-13)
    shutil.copytree(out/"payload"/"skyline", stage/"skyline")
    far = out/"payload"/"skyline.fragment"
    near = stage/"arcade.fragment"
    mounted = attach(attach(HOST, far, parent=2, replace_horizon=True), near, parent=2)
    # Keep both generated body sets unchanged as an independent placement control.
    bodies = skyline.merge(near.read_text(encoding="utf-8")+HOST, far)
    worlds = dict(before=HOST, mounted=mounted, bodies=bodies)
    states = {name: replay(stage, name, text) for name, text in worlds.items()}
    require(states["before"] == states["mounted"], "Attaching scenery changed gameplay")
    require(states["before"][0] != states["bodies"][0], "Control failed to add bodies")
    for name in worlds:
        subprocess.run([ENGINE, "survey", stage/f"{name}.world", "--view", "1",
                        "--inputs", stage/"roll.log", "--pictures", f"0,{TICKS}",
                        "--out", out/name, "--size", "960x540", "--step", "5",
                        "--render", "pbr"], check=True, timeout=120)
    report = pairs.compare(out/"compare", [("Arcade", out/"before", out/"mounted")],
                           title="Through the arcade", same_state=True)
    near_ids = {str(m["id"]) for m in arch["models"]}
    far_ids = {str(m["id"]) for m in sky["models"]}
    require([r["camera"]["tick"] for r in report["pairs"]] == [0, TICKS], "Need both pictures")
    results = []
    for row in report["pairs"]:
        tick = row["camera"]["tick"]

        def capture(name):
            shot = decode((out/name/f"tick_{tick:06d}.survey").read_bytes())
            require(shot.header["profile"] == "pbr" and
                    shot.header["state"] == states[name][tick].split()[1], f"{name} state or profile")
            return shot, [shot.owners[i]["id"] for i in shot.slots]

        _, left = capture("before")
        after, right = capture("mounted")
        control, expected = capture("bodies")
        require(right == expected and after.depths == control.depths, "A surface moved")
        picture = f"tick_{tick:06d}.png"
        require(digest(out/"mounted"/picture) == digest(out/"bodies"/picture),
                f"Mounting changed picture {tick}")
        mounted_ids = {owner["id"] for owner in after.owners if owner["kind"] == "mount"}
        require(mounted_ids == near_ids | far_ids, "Missing model or unexpected body")
        require(left.count("3") >= 100 and all(a != "3" or a == b for a,b in zip(left, right)),
                "The moving subject is missing or obscured")
        visible = dict(near=sum(i in near_ids for i in right), far=sum(i in far_ids for i in right))
        require(min(visible.values()) >= 100 and row["changed"] >= .01*row["samples"],
                "Scenery is missing or too little of the picture changed")
        results.append(dict(tick=tick, samples=row["samples"], changed=row["changed"],
                            ball=left.count("3"), **visible))
    evidence = dict(engine=digest(ENGINE), states=len(states["mounted"]),
                    final=states["mounted"][-1], models=len(near_ids | far_ids),
                    triangles=arch["triangles"]+sky["triangles"], pictures=results)
    (out/"report.json").write_text(json.dumps(evidence, indent=2)+"\n")
    return evidence


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("out", type=Path)
    with destination(parser.parse_args().out) as folder:
        print(json.dumps(inspect(folder), indent=2))
