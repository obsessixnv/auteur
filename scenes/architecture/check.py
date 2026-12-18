"""Exercise the district's exported support and sightlines in a release engine."""
import argparse
import json
from math import dist
from pathlib import Path
import shutil
import subprocess
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from authoring.art_direction.buffer import decode
from authoring.project import ENGINE, Project, destination, digest, read, require, require_engine


TICKS = (1, 1350, 1590, 1860, 2620, 3600)


def inspect(stage, out, pictures):
    require_engine(ENGINE)
    scene = stage/"scene.world"
    plan = read(stage/"navigation.json")
    report = read(stage/"report.json")
    require(plan["version"] == 1 and len(plan["sights"]) == 10 and len(plan["junctions"]) == 3,
            "Expected the district route with ten sights and three junctions")
    ids = {m["id"] for m in report["models"]}
    bodies = [b for deck in plan["surfaces"] for b in deck["bodies"]]
    bodies.extend(box["body"] for box in plan["obstacles"])
    require(len(bodies) == len(set(bodies)) and set(bodies) <= ids, "Missing or duplicate route body")
    require(all(10000 <= i < 20000 and not 19501 <= i <= 19550 for i in ids), "Reserved body ID")
    require(report["triangles"] < 1_200_000, "District exceeds the triangle budget")

    def native(command, *args):
        subprocess.run([ENGINE, command, scene, *args], env=Project.environment(), timeout=90, check=True)

    def sample(folder, tick):
        return decode((folder/f"tick_{tick:06d}.survey").read_bytes())

    rules, walk = out/"rules", out/"walk"
    rules.mkdir()
    shutil.copyfile(Path(__file__).with_name("route.ts"), rules/"route.ts")
    shutil.copyfile(stage/"navigation.ts", rules/"navigation.ts")
    native("run", "--rules", rules, "--ticks", str(TICKS[-1]), "--hashes", out/"states.log")
    native("survey", "--rules", rules, "--out", walk, "--pictures", ",".join(map(str, TICKS)),
           "--view", "1", "--size", "1280x720", "--step", "7", "--render", "pbr" if pictures else "geometry")
    states = (out/"states.log").read_bytes()
    require(len(states.splitlines()) == TICKS[-1]+1 and states == (walk/"states.log").read_bytes(),
            "Native replay changed while inspecting the walk")

    # The static world hash excludes lens moves. Check the actual projected views.
    motion = []
    for tick in TICKS:
        s = sample(walk, tick)
        visible = 1 - s.slots.count(0)/len(s.slots)
        require(visible >= .5, f"Less than half the frame contains geometry at tick {tick}")
        motion.append(dict(tick=tick, eye=s.header["eye"], visible=visible))
    eyes = [m["eye"] for m in motion]
    require(dist(eyes[0], eyes[-1]) < .1, "The walk does not return to the court")
    levels = [p[1] for deck in plan["surfaces"] for p in deck["boundary"]]
    for extreme in (min, max):
        require(abs(extreme(p[1] for p in eyes) - 1.67 - extreme(levels)) < .01,
                "The inspection did not reach both levels")

    sights = []
    for item in plan["sights"]:
        view = str(item["view"])
        path = out/("view_"+view)
        native("survey", "--view", view, "--out", path, "--pictures", "0",
               "--size", "1280x720", "--step", "5", "--render", "geometry")
        s = sample(path, 0)
        h = s.header
        u, v = item["frame"]
        x, y = int(u*h["width"]/h["step"]), int(v*h["height"]/h["step"])
        # Copper and tracery can occupy less than a sample interval. The
        # exact continuous ray must agree with a nearby native surface ID.
        found = [s.owners[s.slots[j*h["columns"]+i]]["id"]
                 for j in range(max(y-1, 0), min(h["rows"], y+2))
                 for i in range(max(x-1, 0), min(h["columns"], x+2))]
        hit = item["hit"]
        require(str(hit["id"]) in found, f"View {view} misses {hit['source']} near {item['frame']}")
        sights.append(dict(name=item["name"], view=view, id=hit["id"], source=hit["source"],
                           samples=found.count(str(hit["id"]))))
    files = {f.name: digest(f) for f in (ENGINE, scene, stage/"navigation.json", rules/"navigation.ts",
                                        rules/"route.ts", out/"states.log")}
    result = dict(version=1, files=files, triangles=report["triangles"], motion=motion, sights=sights)
    (out/"inspection.json").write_text(json.dumps(result, indent=2)+"\n")
    print(f"Checked {len(states.splitlines())} states and {len(sights)} sights")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", type=Path, help="directory built from district.json")
    parser.add_argument("output", type=Path, help="new directory for the inspection")
    parser.add_argument("--pictures", action="store_true", help="also save six native PBR pictures of the walk")
    args = parser.parse_args()
    with destination(args.output) as staged:
        inspect(args.stage, staged, args.pictures)
