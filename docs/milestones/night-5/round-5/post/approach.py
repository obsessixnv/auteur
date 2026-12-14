"""Steer through the yard, leave Amber idle or omit the return turn."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import math
import os
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[5]
SCENE = ROOT/"scenes/last-post"
sys.path.insert(0,str(SCENE))
import walk

ENGINE = Path(os.environ.get("ENG",ROOT/"target/release/eng")).resolve()
LIMIT = 910


def values(row):
    return {k:float(v) for k,v in (pair.split("=") for pair in row["values"].split())}


def states(row):
    parts = row["bodies"].split()
    return {int(parts[i]):tuple(float(w) for w in parts[i+1:i+8])
            for i in range(0,len(parts),8) if int(parts[i]) in (4,10,12,22,32,110,112)}


def examine(out, kind):
    with out.with_suffix(".tsv").open() as f:
        rows = list(csv.DictReader(f, delimiter="\t", quoting=csv.QUOTE_NONE))
    hashes = out.with_suffix(".hash").read_text().splitlines()
    assert len(rows)==1+LIMIT and hashes == [r["tick"]+" "+r["hash"] for r in rows]
    end = next((t for t,row in enumerate(rows) if row["event"].startswith("exit ")),len(rows))
    run = rows[:end]
    assert all(r["level"]=="yard" for r in run)
    frames = [states(row) for row in run]
    start = values(run[0])
    x,z = -start["walk_lane"],start["walk_z"]
    red = max(math.hypot(s[112][0]+x,s[112][2]-z) for s in frames)
    assert red < .05, (out,red)
    assert all(s[110][1]>1 and 1-2*(s[110][3]**2+s[110][5]**2)>.8 for s in frames)
    gate = next((t for t,row in enumerate(run) if "walk_gate=1" in row["values"]),0)
    if gate:
        p = frames[gate-1][12]
        assert abs(p[0]-start["walk_flag_x"])<.52 and abs(p[2]-start["walk_flag_z"])<.075
        assert "bell" in rows[gate]["sounds"]
    if kind=="absent":
        assert not gate and end==len(rows)
        drift=max(math.hypot(s[12][0]-frames[0][12][0],s[12][2]-frames[0][12][2]) for s in frames)
        assert drift<.05, (out,drift)
        return len(run),drift
    if kind=="straight":
        assert gate and end==len(rows), (out,gate,end)
        return len(run),gate
    assert 0<gate<end<=LIMIT and rows[end]["level"]=="freight"
    assert values(rows[end])["order"]==1 and values(run[-1])["walk_ready"]==9
    for s in frames:
        assert s[10][1]>1 and 1-2*(s[10][3]**2+s[10][5]**2)>.8, (out,s[10])
        assert abs(s[4][1]-frames[0][4][1])<.01
    yaw = max(2*(s[10][3]*s[10][5]+s[10][4]*s[10][6]) for s in frames)
    assert yaw>.3
    previous = frames[end-2]
    dx,dz = abs(previous[12][0]-x),abs(previous[12][2]-z)
    assert dx<.135 and dz<.14
    assert 1-2*(previous[10][3]**2+previous[10][4]**2)>.971
    assert max(previous[b][1] for b in (22,32))<.055
    return end,gate,dx,dz,red


def trial(options, seed):
    route = walk.sequence(seed)
    controls = {
        "walk":route,
        "absent":route.replace(" 1 "," 2 "),
        "straight":"".join(r for r in route.splitlines(keepends=True) if "right" not in r),
    }
    result={}
    for kind in options.kinds:
        out = options.out/f"{kind}-{seed:02}"
        log = out.with_suffix(".log")
        log.write_text(controls[kind])
        cmd=[ENGINE,"run",options.levels.parent/"yard.world","--rules",SCENE/"rules",
             "--levels",options.levels,"--inputs",log,"--ticks",str(LIMIT),
             "--trace",out.with_suffix(".tsv"),"--hashes",out.with_suffix(".hash")]
        test = subprocess.run(cmd,text=True,capture_output=True,timeout=180)
        out.with_suffix(".txt").write_text(test.stdout+test.stderr)
        assert test.returncode==0,(out,test.stderr[-500:])
        result[kind]=examine(out,kind)
    print(seed, result, flush=True)
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("levels",type=Path)
    p.add_argument("out",type=Path)
    p.add_argument("--jobs",type=int,default=2)
    p.add_argument("--kinds",nargs="+",choices=["walk","absent","straight"],
                   default=["walk","absent","straight"])
    args=p.parse_args()
    args.out.mkdir(parents=True)
    assert len(set(map(walk.sequence, range(20)))) == 20
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        results=list(pool.map(lambda seed:trial(args,seed),range(20)))
    for kind in args.kinds:
        rows=[item[kind] for item in results]
        print(kind, len(rows),"/20 held,",sum(s[0] for s in rows),"yard rows",
              "minima", *map(min,zip(*rows)), "maxima", *map(max,zip(*rows)))
