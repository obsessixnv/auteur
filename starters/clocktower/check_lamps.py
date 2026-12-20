"""Audit Night Service's earned tower lamps in one headless replay per route."""
import argparse
import base64
import json
import math
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import zlib

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from authoring import evidence, geometry, scene, spatial
from authoring.project import Project, digest, inventory
from authoring.trace import fingerprint


EXPECTED={"hoist":(3,460),"pass-miss":(2,360),"handover":(0,158)}


def fixtures(game,files):
    """Use the native scene importer, including recipe scale and mesh transforms."""
    data=scene.source(game,"tower")
    preview=geometry.preview(game,data,files)
    lamps=[o for o in data["objects"] if o.get("model")=="cabin/lantern.gltf"]
    assert len(lamps)==(4 if "winch" in game.components else 3) and all(o["kind"]=="static" for o in lamps),lamps
    mesh,={o["geometry"] for o in lamps}
    assert mesh>0
    item=preview["meshes"][mesh-1]
    raw=zlib.decompress(base64.b64decode(item["deflate"]))
    # The viewport stores eight floats per vertex, with position first.
    points=set(struct.iter_unpack("<3f20x",raw[:32*item["vertices"]]))
    assert points
    return sorted(int(o["id"]) for o in lamps),points


def audit(rows,ids,points,case,ticks):
    count,score=(4,560) if case=="lantern" else EXPECTED[case]
    poses={}
    swung=set()
    samples=0
    left,top,right,bottom=960,540,0,0
    gap=960
    for row in rows:
        if row["level"]!="tower":
            continue
        if row["local"]==0:
            poses.clear()
        for key,*pose in spatial.poses(row):
            if int(key) in ids:
                poses[int(key)]=pose
        if row["local"]==0:
            continue  # The first rule sample follows the entry picture.
        at=(case,row["tick"])
        samples+=1
        assert len(poses)==len(ids),at
        assert float(row["values"]["first_lamp"])==ids[0],at
        assert float(row["values"]["lamps"])==count,at
        assert ("lamps" in row["controls"].split())==(count>0),at
        assert not row["clipped"],(at,row["clipped"])
        # The tower looks down -Z from the origin. Fail if that framing changes.
        x,y,z,a,b,c,fov=map(float,row["view"].split()[1:])
        assert x==y==z==a==b==0 and c<0,(at,row["view"])
        f=270/math.tan(math.radians(fov)/2)
        previous=0
        for slot,key in enumerate(ids):
            x,y,z,qx,qy,qz,qw=poses[key]
            assert qx==qy==0,(at,key)
            sn,cs=2*qz*qw,1-2*qz*qz
            if slot>=count:
                # The unused mesh must lie entirely below or behind the view.
                assert all(z+dz>=0 or f*(y+dy*cs+dx*sn)<270*(z+dz)
                           for dx,dy,dz in points),(at,key,"unearned lamp visible")
                continue
            if abs(qz)>.001:
                swung.add(key)
            assert all(z+dz<-.1 for _,_,dz in points),(at,key)
            xs,ys=zip(*((480+f*(x+dx*cs-dy*sn)/(-z-dz),270-f*(y+dy*cs+dx*sn)/(-z-dz))
                        for dx,dy,dz in points))
            # The title begins at logical x=97. Reserve the top-left 145.5 × 120 pixels.
            if slot==3:  # The bonus lamp hangs from the opposite cornice.
                assert 960-145.5<min(xs)<max(xs)<960 and 0<min(ys)<max(ys)<120,(at,key)
            else:
                assert previous<min(xs)<max(xs)<145.5 and 0<min(ys)<max(ys)<120,(at,key)
            if slot:
                gap=min(gap,min(xs)-previous)
            previous=max(xs)
            left,top=min(left,min(xs)),min(top,min(ys))
            right,bottom=max(right,previous),max(bottom,max(ys))
    assert samples>0 and swung==set(ids[:count]),(case,samples,swung)
    assert row["tick"]==ticks,(case,row["tick"],ticks)
    assert row["level"]=="tower" and row["outcome"]==f"won {score}",(case,row["outcome"])
    return dict(case=case,pictures=samples,lamps=count,result=row["outcome"],
                bounds_960x540=[round(v,3) for v in (left,top,right,bottom)] if count else None,
                min_gap_px=round(gap,3) if count>1 else None)


def check(project):
    if not __debug__:
        raise RuntimeError("Enable assertions for this check")
    game=Project(project)
    files=inventory(game.root)
    engine=digest(game.engine)
    ids,points=fixtures(game,files)
    reports=[]
    for case in [*EXPECTED,*(["lantern"] if "winch" in game.components else [])]:
        spec=game.cases[case]
        with tempfile.TemporaryDirectory() as work:
            folder=Path(work)
            trace=folder/"trace.tsv"
            game.run("run",["--inputs",game.local(spec["inputs"]),"--ticks",str(spec["ticks"]),
                            "--details","spatial","--hashes",folder/"hashes","--trace",trace],
                     stdout=subprocess.DEVNULL,timeout=300)
            with trace.open() as stream:
                reports.append(audit(evidence.frames(stream,{}),ids,points,case,spec["ticks"]))
    assert inventory(game.root)==files and digest(game.engine)==engine,"Project or engine changed"
    return dict(source=fingerprint(files),engine=engine,bodies=ids,results=reports)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project",type=Path)
    print(json.dumps(check(parser.parse_args().project),indent=2))
