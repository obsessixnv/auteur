"""Inspect a built assembly with the actual renderer's mount trace and audio mix."""
from array import array
import argparse
import csv
import json
from math import cos, dist, hypot, sin
from pathlib import Path
import subprocess
import sys
import wave

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring.art_direction.buffer import decode
from authoring.belfry.dimensions import DROP, PIN, WHEEL, clearance
from authoring.project import ENGINE, Project, destination, digest, read, require, require_engine


TICKS = 480
RESUME = 34


def energy(m, a, b, u, v):
    kinetic = .5*m["axle"]*u*u + .5*m["hammer"]*v*v + m["coupling"]*cos(a-b)*u*v
    potential = 9.81*(m["moment"]*(1-cos(a))+m["arm"]*(1-cos(b)))
    return kinetic + potential


def positions(row):
    fields = list(map(float, row["mounts"].split()))
    return {int(fields[i]): fields[i+1:i+8] for i in range(0,len(fields),8)}


def named(line):
    return {key:float(v) for key,v in (s.split("=") for s in line.split())}


def verify_trace(report, rows):
    x,y,z = report["anchor"]
    m = report["mechanism"]
    mounts = {record["id"]:record for record in report["models"] if record["id"] != m["anchor"]}
    hits, angles, gaps, energy_left = [], [], [], []
    pose_error = 0.
    for row in rows:
        values = named(row["values"])
        a,b,u,v = (values["belfry_"+key] for key in ("angle","hammer","speed","rate"))
        t = int(row["tick"])
        if t >= RESUME:
            energy_left.append(energy(m,a,b,u,v))
        angles.append(a)
        gaps.append(clearance(abs(a-b))[0])
        if "belfry_toll" in row["sounds"]:
            hits.append(t)
        seen = positions(row)
        require(seen.keys() == mounts.keys(), f"Missing assembly part at {t}")
        stretch = named(row["stretch"])
        for identity,pose in seen.items():
            group = mounts[identity]["assembly"]
            if group == "line":
                pose_error = max(pose_error,abs(stretch[str(identity)]-DROP-WHEEL*a))
            elif group == "grip":
                pose_error = max(pose_error,abs(pose[1]-y+DROP+WHEEL*a))
            elif group == "clapper":
                pin = [x, y-PIN*cos(a), z-PIN*sin(a)]
                pose_error = max(pose_error, dist(pose[:3],pin),abs(pose[3]-sin(b*.5)))
            elif group == "shell":
                pose_error = max(pose_error,dist(pose[:3],[x,y,z]),abs(pose[3]-sin(a*.5)))
    require(pose_error < .00002, f"Mount error {pose_error}")
    require(.43 < max(angles) < .54 and -.42 < min(angles) < -.3, "Missing return swing")
    require(min(gaps) >= -1e-8, "Ball passed through the sound bow")
    require(len(hits) == 1 and 31 <= hits[0] <= 47 and gaps[hits[0]] < .003,
            f"Contact and sound disagree at {hits}")
    require(max(b-a for a,b in zip(energy_left, energy_left[1:])) < .1 and
            energy_left[-1] < .05*energy_left[0], "Undriven bell did not lose energy")
    return dict(angle=[min(angles),max(angles)], hit=hits[0], nearest_gap=min(gaps),
                max_pose_error=pose_error, remaining_energy=energy_left[-1]/energy_left[0])


def verify_mix(path, tick):
    with wave.open(str(path),"rb") as stream:
        samples = array("h", stream.readframes(stream.getnframes()))
        if sys.byteorder != "little":
            samples.byteswap()
        per_tick = stream.getframerate()//60*stream.getnchannels()
    first = next((i for i,v in enumerate(samples) if v), -1)
    peak = max(map(abs,samples))
    require(first//per_tick == tick and 2000 < peak < 31000, "Missing, clipped or mistimed toll")
    return dict(peak=peak, first_sample=first)


def inspect(stage, out, pictures):
    require_engine(ENGINE)
    report = read(stage/"report.json")
    require(report["triangles"] <= 100_000, "Bell exceeds the model budget")
    world = stage/"scene.world"
    controls = ["--rules",stage/"review","--inputs",stage/"pull.log"]

    def run(*args):
        subprocess.run([ENGINE,*args], timeout=90, env=Project.environment(), check=True)

    campaign = ["run",world,*controls,"--levels",stage/"game.levels","--ticks",str(TICKS)]
    run(*campaign,"--hashes",out/"states.log","--trace",out/"poses.tsv","--details","mounted")
    run(*campaign,"--hashes",out/"audio.log","--soundtrack",out/"mix")
    require((out/"states.log").read_bytes() == (out/"audio.log").read_bytes(),
            "Native soundtrack changed the replay")
    with (out/"poses.tsv").open() as stream:
        rows = list(csv.DictReader(stream,delimiter="\t"))
    require(len(rows) == TICKS+1, "Incomplete trace")
    stats = verify_trace(report,rows)
    stats["mix"] = verify_mix(out/"mix"/"timeline.wav",stats["hit"])
    run("snapshot",world,*controls,"--at-tick",str(RESUME),"--out",out/"before.snapshot")
    run("resume",out/"before.snapshot","--rules",stage/"review","--ticks",str(TICKS-RESUME),
        "--hashes",out/"restored.log")
    restored = (out/"restored.log").read_text().splitlines()
    expected = [f"{r['tick']} {r['state']}" for r in rows[RESUME:]]
    require(restored == expected, "Exact restore changed the strike")

    # A full rotation about X can only lower a point by its radial distance.
    # A clapper in turn hangs below the moving pin. Reserve the entire sweep.
    reach = max(hypot(y,z) + (PIN if part["assembly"] == "clapper" else 0)
                for part in report["models"] if part["assembly"] in ("shell", "clapper")
                for y in part["bounds"][1] for z in part["bounds"][2])
    require(reach < 1.90, "Moving sculpture leaves less than the reserved headroom")
    stats.update(engine=digest(ENGINE), triangles=report["triangles"], resumed=len(restored),
                 vertical_reach=reach, views=[])
    # Inspect the actual mounted metal and rope. The background can be
    # either the district or the empty studio. Only bell samples count.
    kinds = {str(m["id"]):m["assembly"] for m in report["models"]}
    views = ((1,.055,"shell",.02), (2,.51,"shell",.25), (3,.31,"shell",.11),
             (4,.43,"clapper",.009), (5,.04,"grip",.04), (6,.12,"frame",.031))
    for view, threshold, subject, minimum in views:
        folder = out/f"view_{view}"
        ticks = [0,stats["hit"],56,128] if view == 1 else [0]
        run("survey",world,*controls,"--out",folder,"--view",str(view),"--step","7",
            "--pictures",",".join(map(str,ticks)),"--size","1280x720",
            "--render","pbr" if pictures else "geometry")
        for tick in ticks:
            s = decode((folder/f"tick_{tick:06d}.survey").read_bytes())
            groups = [kinds.get(s.owners[i]["id"]) for i in s.slots]
            visible = 1-groups.count(None)/len(groups)
            detail = groups.count(subject)/len(groups)
            require(visible >= threshold, f"Bell covers only {visible:.3f} of view {view} at tick {tick}")
            require(detail >= minimum, f"View {view} misses the {subject} at tick {tick}")
            require(s.header["state"] == rows[tick]["state"], "Inspection changed bell motion")
            stats["views"].append(dict(id=view,tick=tick,visible=visible,subject=subject,detail=detail))
    (out/"inspection.json").write_text(json.dumps(stats,indent=2)+"\n")
    print(f"Checked {len(rows)} pictures and {len(restored)} restored states with a toll at {stats['hit']}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--pictures",action="store_true",help="also save offscreen PBR pictures")
    args = parser.parse_args()
    with destination(args.output) as tmp:
        inspect(args.stage,tmp,args.pictures)
