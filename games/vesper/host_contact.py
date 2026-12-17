"""Measure the support points in host.ts from a built Vesper game's models.

Run `python3 games/vesper/host_contact.py path/to/game/models` to verify
the embedded table, adding `--write` to refresh it after a mesh change.
This uses only the standard library. The game reads the table directly.
"""
from argparse import ArgumentParser
from pathlib import Path
import base64,json,math,struct

samples={
    "pilgrim":68,"hood":52,"writ_l":23,"writ_r":18,"relic":42,"shoe":27,
    "thurible":43,"maniple":31,
    "lattice":62,"veil":55,"psalm_l":24,"lip":23,"corona":47,"chime":26,
    "harp_l":35,"harp_r":35,"fan_l":33,"fan_r":33,
    "gate":64,"visor":45,"crown":32,
    "fist_l":38,"fist_r":38,"sabat":31,"carillon":51,
    "cuirass_l":39,"cuirass_r":39,"clasp":32,"sanctus":27,"hammer":28,
    "ribs":45,"snout":24,"jaw":14,
    "pelvis":18,"collar":24,"pad":34,"switch":16,
    "stole":37,"shred":35,"caul":32,"pennant":24,"train":39,"fringe":24,"tatters":15,"tabard":26,
}

def coordinates(model):
    chart=json.loads(model.read_bytes())
    mesh=chart["meshes"][0]["primitives"][0]
    slot=chart["accessors"][mesh["attributes"]["POSITION"]]
    view=chart["bufferViews"][slot["bufferView"]]
    assert slot["type"]=="VEC3" and slot["componentType"]==5126
    raw=base64.b64decode(chart["buffers"][view["buffer"]]["uri"].split(",",1)[1])
    offset=view.get("byteOffset",0)+slot.get("byteOffset",0)
    stride=view.get("byteStride",12)
    return sorted(set(tuple(1000*v for v in struct.unpack_from("<fff",raw,offset+i*stride))
                      for i in range(slot["count"])))

def directions(n=777):
    # Cover the six axial directions and a spherical Fibonacci lattice.
    rays=[(1,0,0),(0,1,0),(0,0,1),(-1,0,0),(0,-1,0),(0,0,-1)]
    for k in range(n):
        y=1-(2*k+1)/n
        t=(math.sqrt(5)-1)*math.pi*k
        radius=math.sqrt(1-y*y)
        rays.append((radius*math.sin(t),y,radius*math.cos(t)))
    return rays

def support(cloud,n):
    rays=directions()
    tops=[]
    for a,b,c in rays:
        point=max(cloud,key=lambda p:a*p[0]+b*p[1]+c*p[2])
        tops.append(point)
    limit=[x*a+y*b+z*c for (x,y,z),(a,b,c) in zip(tops,rays)]
    # Select the omitted point which would most improve the current
    # estimate in its worst direction. Round only the final landmarks.
    result=[]
    lo=[-2000.]*len(rays)
    k=0
    for _ in range(n):
        x,y,z=tops[k]
        result.extend((round(x),round(y),round(z)))
        lo=[max(v,x*a+y*b+z*c)for v,(a,b,c)in zip(lo,rays)]
        k=max(range(len(lo)),key=lambda i:limit[i]-lo[i])
        if limit[k]-lo[k]<2.3:
            break
    return result

def cover(cloud,points,radius):
    # A stair edge can push against the waist of a non-convex shell.
    # Add points there until the surface lies near a sampled point.
    px=[points[k:k+3] for k in range(0,len(points),3)]
    def sq(p,q):return sum((a-b)**2 for a,b in zip(p,q))
    gaps=[min(sq(p,q)for q in px)for p in cloud]
    while max(gaps)>radius**2:
        q=tuple(round(x)for x in cloud[gaps.index(max(gaps))])
        points.extend(q)
        gaps=[min(g,sq(p,q))for p,g in zip(cloud,gaps)]
    return points

radii={"ribs":109,"snout":116,"switch":39,"pelvis":101,"thurible":43,"shoe":47,
       "maniple":73,"pilgrim":125,"gate":108,"carillon":86,"cuirass_l":98,
       "cuirass_r":98,"clasp":68,"hammer":68,"fist_l":69,"fist_r":69,"tabard":99,
       "visor":74,"crown":69,"lattice":119,"veil":84,"corona":77,"chime":64,
       "harp_l":94,"harp_r":94,"fan_l":93,"fan_r":93,"lip":73,"psalm_l":58,
       "stole":88,"shred":88,"caul":126,"pennant":102}
def chart(models):
    lines=["const hostContact={"]
    for key,n in samples.items():
        cloud=coordinates(models/f"host_{key}.gltf")
        numbers=support(cloud,n)
        if key in radii:cover(cloud,numbers,radii[key])
        lines.append(f"  {key}:[")
        rows=[",".join(str(k) for k in numbers[i:i+18])for i in range(0,len(numbers),18)]
        lines.append("    "+",\n    ".join(rows)+"],")
    return "\n".join(lines)+"\n}"


def main():
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("models",type=Path,help="Generated Vesper models directory")
    parser.add_argument("--write",action="store_true",help="Update the table in host.ts")
    args=parser.parse_args()
    pose=Path(__file__).with_name("host.ts")
    source=pose.read_text(encoding="utf-8")
    start=source.index("const hostContact={")
    end=source.index("\n}",start)+2
    table=chart(args.models)
    if source[start:end]==table:
        print("Verified host.ts against",args.models)
    elif args.write:
        pose.write_text(source[:start]+table+source[end:],encoding="utf-8")
        print("Updated host.ts from",args.models)
    else:
        raise SystemExit("The contact table in host.ts differs. Use --write to regenerate it.")


if __name__=="__main__":
    main()
