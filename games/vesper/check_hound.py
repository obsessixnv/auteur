"""Check one hound in a native Vesper Road trace using only Python's standard library.

Run eng with --details spatial --trace take.tsv. Pass a contiguous range in
which the chosen hound is active. The check uses the generated glTF vertices
and the exported ground, including individual treads where configured.
"""
import base64,csv,json,math,re,struct
from argparse import ArgumentParser
from pathlib import Path


def points(model):
    a=json.loads(model.read_bytes())
    k=a["meshes"][0]["primitives"][0]["attributes"]["POSITION"]
    attr=a["accessors"][k]
    v=a["bufferViews"][attr["bufferView"]]
    buf=base64.b64decode(a["buffers"][v["buffer"]]["uri"].split(",",1)[1])
    start=attr.get("byteOffset",0)+v.get("byteOffset",0)
    stride=v.get("byteStride",12)
    assert attr["componentType"]==5126 and attr["type"]=="VEC3"
    p=set(struct.unpack_from("<3f",buf,start+i*stride)for i in range(attr["count"]))
    return max(math.hypot(*q)for q in p),p


def clearance(body,shape,ground):
    x,y,z,a,b,c,d=body
    r,mesh=shape
    patches=[g for g in ground if g[0]<=x+r and g[2]>=x-r and g[1]<=z+r and g[3]>=z-r]
    if not patches:
        raise ValueError(f"No ground for {body}")
    a0=2*(a*b+c*d)
    b0=1-2*(a*a+c*c)
    c0=2*(b*c-a*d)
    if len(patches)==1 and patches[0][4]==patches[0][5]:
        return y-patches[0][4]+min(a0*i+b0*j+c0*k for i,j,k in mesh)
    u=1-2*(b*b+c*c),2*(a*b-c*d),2*(a*c+b*d)
    w=2*(a*c-b*d),2*(b*c+a*d),1-2*(a*a+b*b)
    low=math.inf
    for i,j,k in mesh:
        p=x+u[0]*i+u[1]*j+u[2]*k
        q=z+w[0]*i+w[1]*j+w[2]*k
        for g in patches:
            if g[0]<=p<=g[2] and g[1]<=q<=g[3]:
                t=(q-g[1])/(g[3]-g[1])
                if len(g)>6:
                    t=(min(g[6]-1,math.floor(t*g[6]))+.5)/g[6]
                low=min(low,y+a0*i+b0*j+c0*k-g[4]-t*(g[5]-g[4]))
                break
    return low


def check(args):
    script=(args.game/"rules/main.ts").read_text()
    areas=re.search(r"\bconst\s+areas\s*(?::\s*District\s*\[\s*\]\s*)?=\s*",script)
    if not areas:
        raise ValueError("No district table in the exported game")
    ground=json.JSONDecoder().raw_decode(script,areas.end())[0][0]["ground"]
    first=10000+100*args.actor
    world=(args.game/"scene.world").read_text()
    parts=dict(line.split(".model ")for line in world.splitlines()if ".model " in line)
    names=[parts[str(first+i)]for i in range(23)]
    assert names[0].endswith("host_ribs.gltf")
    meshes={n:points(args.game/n)for n in set(names)}
    if not 0<=args.start<=args.end:
        raise ValueError("Expected 0 <= start <= end")
    pose={}
    peak=0
    worst=(math.inf,0,0)
    count=0
    contact=0
    csv.field_size_limit(8*1024*1024)
    with args.trace.open() as f:
        for row in csv.DictReader(f,delimiter="\t"):
            tick=int(row["tick"])
            if tick>args.end:
                break
            terms=row["static_updates"].split()
            for off in range(0,len(terms),8):
                idx=int(terms[off])-first
                if 0<=idx<23:
                    pose[idx]=tuple(map(float,terms[off+1:off+8]))
            if tick<args.start:
                continue
            assert len(pose)==23 and pose[0][1]>-22, (tick,"inactive hound")
            assert tick==args.start+count
            for i in range(4):
                for a,b,n in ((4,8,.354),(8,18,.343),(18,12,.155 if i<2 else .229)):
                    peak=max(peak,abs(math.dist(pose[a+i][:3],pose[b+i][:3])-n))
            y=[clearance(pose[i],meshes[name],ground)for i,name in enumerate(names)]
            worst=min(worst,(min(y),tick,y.index(min(y))))
            contact+=min(y)<=.011
            count+=1
    print(f"{count} poses, {contact} touching within 11 mm, worst clearance {1000*worst[0]:.2f} mm"
          f" at {worst[1]} on {names[worst[2]]}, link error {1000*peak:.3f} mm")
    assert count==args.end-args.start+1 and contact>0
    assert worst[0]>=-.014 and peak<.0005


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("game",type=Path)
    parser.add_argument("trace",type=Path)
    for name in ("actor","start","end"):
        parser.add_argument(name,type=int)
    check(parser.parse_args())
