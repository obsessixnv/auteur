"""Check the position, normal, UV, index and recipe records of each issued pair."""
from hashlib import sha256
from pathlib import Path
import csv
import json
import sys

KIT = Path("scenes/look/depot")
NAMES = ("station.png", "station-relief.png", "station-finish.png")


def same(first, second, what):
    if first != second:
        raise ValueError(f"{what} differs")


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def check(root):
    a,b = root/"first",root/"second"
    for filename in ["manifest.tsv","shots.tsv","show.timeline","show.world","empty.world"]:
        same(digest(a/filename),digest(b/filename),filename)
    a,b = a/"models",b/"models"
    same(digest(a/NAMES[0]),digest(KIT/"sources/01.png"),"first source")
    same(digest(b/NAMES[0]),digest(KIT/"sources/02.png"),"changed source")
    ware = set(next(s[7:].split() for s in (KIT/"recipes/ware/finish.recipe").read_text().splitlines()
                    if s.startswith("models ")))
    hard = tuple(n.replace("station","ware") for n in NAMES)
    for image in (*NAMES,*hard):
        ha,hb=digest(a/image),digest(b/image)
        if ha==hb:
            raise ValueError("unchanged "+image)
        print(image,ha,hb)
    with (root/"first"/"manifest.tsv").open() as f:
        rows = list(csv.DictReader(f,delimiter="\t"))
    same(len(rows),36,"asset count")
    same(len({r["slug"] for r in rows}),36,"names")
    same(len({r["sha256"] for r in rows}),36,"buffers")
    same({r["slug"] for r in rows},{p.stem for p in (KIT/"recipes").glob("*.recipe")},"inventory")
    for row in rows:
        name=row["slug"]
        for folder,job in ((a,"01"),(b,"02")):
            recipe=name+".recipe"
            model=name+".gltf"
            same((folder/recipe).read_bytes(),(KIT/"recipes"/recipe).read_bytes()+
                 f"# material source {job}.recipe\n".encode()+
                 (b"# surface recipe ware/finish.recipe\n" if name in ware else b""),name+" recipe")
            same(digest(folder/model),digest(a/model),name+" scene")
            doc=json.loads((folder/model).read_text())
            same(doc["buffers"][0]["uri"],name+".bin",name+" geometry")
            same(digest(folder/(name+".bin")),row["sha256"],name+" geometry")
            prim=doc["meshes"][0]["primitives"][0]
            m=doc["materials"][prim["material"]]
            paint=m["pbrMetallicRoughness"]
            channels=(paint["baseColorTexture"],m["normalTexture"],paint["metallicRoughnessTexture"])
            paths=tuple(doc["images"][doc["textures"][s["index"]]["source"]]["uri"] for s in channels)
            same(paths,hard if name in ware else NAMES,name+" image bindings")
    print("36/36 recipes reissued. Geometry and texture coordinates identical.")
    print("108/108 image bindings lead to changed maps. Counter and cameras identical.")


if __name__=="__main__":
    check(Path(sys.argv[1]))
