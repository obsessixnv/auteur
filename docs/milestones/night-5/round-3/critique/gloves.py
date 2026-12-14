"""Reproduce the critic's right glove edits on the actual animated model."""
import base64
import hashlib
import json
from pathlib import Path
from random import Random
import shutil
import struct
import subprocess as sp
import sys
import tempfile

SRC=Path("scenes/body/signal")


def edit(model, seed):
    data=json.loads(model.read_bytes())
    header, encoded = data["buffers"][0]["uri"].split(",",1)
    raw=bytearray(base64.b64decode(encoded))
    attrs=data["meshes"][0]["primitives"][0]["attributes"]
    def read(name,fmt):
        attr=data["accessors"][attrs[name]]
        view=data["bufferViews"][attr["bufferView"]]
        start=view.get("byteOffset",0)+attr.get("byteOffset",0)
        step=struct.calcsize(fmt)
        assert view.get("byteStride",step)==step
        return start,list(struct.iter_unpack(fmt,raw[start:start+step*attr["count"]]))
    _,pos=read("POSITION","<3f")
    address,ids=read("JOINTS_0","<4H")
    _,weights=read("WEIGHTS_0","<4f")
    rng=Random(seed)
    stop=rng.uniform(.81,.893)
    slope=rng.uniform(-.45,.45)
    changed=0
    for i, (x,y,z) in enumerate(pos):
        hand=any(j==12 and amount==1 for j,amount in zip(ids[i],weights[i]))
        if hand and y+slope*(x-.327)<stop:
            struct.pack_into("<4H",raw,address+8*i,10,0,0,0)
            changed+=1
    assert changed>0
    data["buffers"][0]["uri"]=header+","+base64.b64encode(raw).decode()
    return json.dumps(data),hashlib.sha256(raw).hexdigest()[:10],changed


def test(eng, folder):
    cmd=[eng,"run",folder/"game.world","--rules",SRC/"rules",
         "--timeline",SRC/"show.timeline","--ticks","149","--hashes",folder/"states"]
    for name in ("game.world","game.director","mara.recipe","mara.png","mara-finish.png",
                 "mara-relief.png","mara.gltf"):
        shutil.copyfile(SRC/name,folder/name)
    sp.run(cmd,check=True,timeout=60)
    assert len((folder/"states").read_text().splitlines())==150
    (folder/"states").unlink()
    before = Path(__file__).with_name("gloves-before.txt")
    old={int(line.split()[0]):line.split()[1] for line in before.read_text().splitlines()}
    assert len(set(old.values()))==20
    for seed in range(92511,92531):
        model,key,n=edit(SRC/"mara.gltf",seed)
        assert old[seed]==key
        (folder/"mara.gltf").write_text(model)
        proc=sp.run(cmd,timeout=60,capture_output=True,text=True)
        assert proc.returncode and "disconnected" in proc.stderr, (seed,proc.stderr)
        assert not (folder/"states").exists()
        print(seed,key,n,proc.stderr.strip().splitlines()[-1].split("disconnected")[-1])
    print("20/20 matched original edits and refused before replay")


if __name__=="__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    with tempfile.TemporaryDirectory(dir="target") as root:
        test(Path(sys.argv[1]),Path(root))
