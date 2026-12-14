"""Hold 36 assets up to an empty sky. No shelf or floor to take the light."""
from pathlib import Path
from math import radians
import csv
import sys

sys.path.insert(0,str(Path("scenes/look/depot").resolve()))
from counter import camera
from solids import vec, turn_x, turn_z


def stage(root):
    with (root/"first"/"manifest.tsv").open() as f:
        assets=list(csv.DictReader(f,delimiter="\t"))
    if len(assets)!=36:
        raise ValueError("need 36 assets")
    common=["world.gravity 0 -9.81 0","1.body static","1.shape box 1 1 1","1.position 0 -100 0"]
    props=[]
    views=[]
    timeline=["timeline 1"]
    shots=["tick\tseed\tname"]
    # Separate objects along the line perpendicular to the view.
    for i,row in enumerate(assets):
        name=row["slug"]
        rot=None
        if name=="ski":
            row["width"],row["height"]=row["height"],row["width"]
            rot=turn_z(radians(-90))
        if row["family"]=="sample":
            row["depth"],row["height"]=row["height"],row["depth"]
            rot=turn_x(radians(90))
        key=f"{10+i}."
        offset=8*(i-17.5)
        def local(p):
            x,y,z=p
            return vec((x+offset,y,z))
        props.extend([key+"body static",key+"model models/"+name+".gltf",key+"shape fit",
                      key+"position "+local((0,float(row["height"])/2,0))])
        if rot:
            props.append(key+"rotation "+vec(rot))
        distinct=set()
        for j in range(20):
            tick=20*i+j
            seed=114341+tick
            number=6000+tick
            prefix=f"{number}."
            angle,at,(first,_)=camera(row,seed,True)
            distinct.add((local(first),angle))
            views.extend([prefix+"view "+str(angle),prefix+"position "+local(first),
                          prefix+"target "+local(at)])
            timeline.append(f"cut {tick} {number}")
            shots.append(f"{tick}\t{seed}\t{name}")
        if len(distinct)!=20:
            raise ValueError("repeated camera for "+name)
    for folder in ("first","second","again"):
        (root/folder/"studio.world").write_text("\n".join(common+props+views+["world.complete",""]))
    (root/"sky.world").write_text("\n".join(common+views+["world.complete",""]))
    (root/"views.timeline").write_text("\n".join(timeline+["timeline.complete",""]))
    (root/"studies.tsv").write_text("\n".join(shots)+"\n")
    print("36 isolated subjects, 720 different seeded positions")


if __name__=="__main__":
    stage(Path(sys.argv[1]))
