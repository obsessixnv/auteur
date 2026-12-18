"""Write an editable linear glTF copy on the 60 Hz simulation clock."""
import argparse
from base64 import b64encode
import json
from pathlib import Path
from struct import Struct

from authoring.project import require
from . import _sample, gltf


SAMPLES = """
const dataRows = options.channels.map(([index,path]) => {
    const node = data.nodes[index], rows = []
    const width = path === "rotation" ? 4 : 3
    for (let i=0; i<=intervals; ++i) {
        const t = data.duration * (i / intervals)
        const track = width === 4 ? node.orientation : node.translation
        const v = clipValue(track,t,width)
        if (width === 4) {
            const q = motionNormalize(motionQuat(v[0],v[1],v[2],v[3]))
            const prev = rows[i-1]
            const k = prev && q.x*prev[0]+q.y*prev[1]+q.z*prev[2]+q.w*prev[3] < 0 ? -1 : 1
            rows.push([k*q.x,k*q.y,k*q.z,k*q.w])
        } else rows.push(v)
    }
    return rows
})
console.log(JSON.stringify(dataRows))
"""


def bake(file, out, *, ticks, animation=None, scale=1.):
    """Resample an action into ticks+1 poses. Its new duration is ticks/60.

    This is a transform-only copy. Fold the same static scale into metres
    as the runtime importer, and preserve the original neutral transforms.
    """
    out = Path(out)
    require(out.suffix.lower()==".gltf" and not out.exists() and not out.is_symlink(),
            "Choose a new .gltf output")
    clip = gltf.load(file,animation,scale=scale)
    roots,nodes,targets = [],[],[]
    for i,node in enumerate(clip["nodes"]):
        parent = node["parent"]
        if parent < 0:
            roots.append(i)
        else:
            nodes[parent].setdefault("children",[]).append(i)
        nodes.append(dict(name=node["name"],translation=list(node["position"].values()),
                          rotation=list(node["rotation"].values())))
        if "translation" in node:
            targets.append((i,"translation"))
        if "orientation" in node:
            targets.append((i,"rotation"))
    require(type(ticks) is int and (ticks+1)*len(targets) <= gltf.MAX_KEYS,
            "The sampled clip would exceed the key budget")
    curves = _sample(clip,ticks,SAMPLES,channels=targets)
    data,views,accessors = bytearray(),[],[]

    def store(rows):
        offset = len(data)
        width = len(rows[0])
        entry = Struct("<"+"f"*width)
        for row in rows:
            require(all(x is not None and abs(x) <= 3.4028235e38 for x in row),
                    "A sampled coordinate is outside the float32 range")
            data.extend(entry.pack(*row))
        view = dict(buffer=0,byteOffset=offset,byteLength=len(data)-offset)
        acc = dict(bufferView=len(views),componentType=5126,count=len(rows),
                   type={1:"SCALAR",3:"VEC3",4:"VEC4"}[width])
        if width==1:
            acc.update(min=[0],max=[ticks/60])
        views.append(view)
        accessors.append(acc)
        return len(accessors)-1

    times = store([(t/60,) for t in range(ticks+1)])
    channels,samplers = [],[]
    for (i,key),rows in zip(targets,curves,strict=True):
        channels.append(dict(sampler=len(samplers),target=dict(node=i,path=key)))
        samplers.append(dict(input=times,output=store(rows),interpolation="LINEAR"))
    action = dict(name=clip["name"],samplers=samplers,channels=channels)
    uri = "data:application/octet-stream;base64,"+b64encode(data).decode()
    doc = dict(asset=dict(version="2.0",generator="Auteur motion samples"),
               scene=0,scenes=[dict(nodes=roots)],nodes=nodes,animations=[action],
               buffers=[dict(uri=uri,byteLength=len(data))],bufferViews=views,accessors=accessors)
    out.parent.mkdir(exist_ok=True,parents=True)
    with out.open("x",encoding="utf-8") as stream:
        json.dump(doc,stream,indent=2,allow_nan=False)
        stream.write("\n")
    return out


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("file",type=Path,help="local .gltf or .glb")
    parser.add_argument("out",type=Path,help="new .gltf file")
    parser.add_argument("--ticks",type=int,required=True,help="interval count on a 60 Hz clock")
    parser.add_argument("--animation",help="exact source action name, required for multiple actions")
    parser.add_argument("--scale",type=float,default=1.,help="multiplier on source metres")
    try:
        print(bake(**vars(parser.parse_args())))
    except (ValueError,OSError) as error:
        parser.error(str(error))
