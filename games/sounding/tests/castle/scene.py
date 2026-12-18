"""Audit the local scene assets, their control bodies and cloth pivots."""
import argparse
from collections import Counter
import json
from pathlib import Path
import numpy as np
from PIL import Image


def asset(base,uri,assets):
    path=(base/uri).resolve()
    assert path.is_relative_to(assets) and path.is_file(),path
    return path


def model(path,textures):
    data=json.loads(path.read_text())
    for item in data.get("images",[]):
        textures.add(asset(path.parent,item["uri"],path.parent))
    doc,=data["meshes"]
    tri,=doc["primitives"]
    assert tri["mode"]==4,path
    binary,=data["buffers"]
    buf=asset(path.parent,binary["uri"],path.parent).read_bytes()
    assert len(buf)==binary["byteLength"],path

    def read(key,kind,dim):
        i=tri["indices"] if key=="indices" else tri["attributes"][key]
        item=data["accessors"][i]
        view=data["bufferViews"][item["bufferView"]]
        dtype="<u4" if kind==5125 else "<f4"
        assert item["componentType"]==kind,(path,key)
        assert item["type"]==("SCALAR" if dim==1 else f"VEC{dim}"),(path,key)
        n=item["count"]*dim
        assert view["byteLength"]==n*4,(path,key)
        a=np.frombuffer(buf,dtype=dtype,offset=view["byteOffset"],count=n).reshape(-1,dim)
        assert np.isfinite(a).all(),(path,key)
        return a

    p=read("POSITION",5126,3)
    n=read("NORMAL",5126,3)
    f=read("indices",5125,1)
    assert len(n)==len(p) and (f<len(p)).all(),path
    assert np.abs(p).max()<100 and np.ptp(p,axis=0).max()<100,path
    assert np.allclose(np.linalg.norm(n,axis=1),1,atol=.0002),path
    faces=f.reshape(-1,3)
    a,b,c=faces.T
    normal=np.cross(p[b]-p[a],p[c]-p[a])
    assert (np.sum(normal*n[faces].mean(axis=1),axis=1)>0).all(),path
    if "images" in data:
        uv=read("TEXCOORD_0",5126,2)
        assert len(uv)==len(p),path
        ab,ac=uv[b]-uv[a],uv[c]-uv[a]
        assert (np.abs(ab[:,0]*ac[:,1]-ab[:,1]*ac[:,0])>1e-10).all(),path
    recipe=dict(line.split(" ",1) for line in path.with_suffix(".recipe").read_text().splitlines())
    count=int(recipe["triangles"])
    assert 0<count<=20000 and 3*count==len(f),path
    return count


def audit(source):
    source=source.resolve()
    assets=source/"models"/"stone"
    parts={}
    models=set()
    textures=set()
    fields=Counter()
    state={}
    for line in (source/"castle.world").read_text().splitlines():
        key,*values=line.split()
        owner,field=key.split(".",1)
        fields[field]+=1
        if owner=="value":
            assert field not in state,field
            state[field]=float(values[0])
            continue
        if owner=="world":
            if field in ("horizon","projections","decals"):
                textures.add(asset(source,values[0],assets))
            continue
        i=int(owner)
        assert 10000<=i<50000,i
        part=parts.setdefault(i,{})
        assert field not in part,(i,field)
        part[field]=values
        if field=="model":
            models.add(asset(source,values[0],assets))
        if field in ("position","rotation","light","projector","decal","flow"):
            assert np.isfinite(np.array(values,dtype=float)).all(),(i,field)
    for i,part in parts.items():
        assert "position" in part,i
        assert ("body" in part)!=("mount" in part),i
        if "mount" in part:
            assert "body" in parts[int(part["mount"][0])],i
        else:
            assert part["collision"]==["off"],i
    assert models==set(assets.glob("*.gltf")),sorted(set(assets.glob("*.gltf"))-models)
    triangles=sum(model(path,textures) for path in sorted(models))
    for path in sorted(textures):
        with Image.open(path) as im:
            im.verify()
    route=json.loads((source/"route.json").read_text())
    shifts=list(route["motion"].values())+[gate["parts"] for gate in route["gates"].values()]
    controls=[i for changes in shifts for i,dx,dy,dz in changes]
    assert len(set(controls))==len(controls)
    for i in controls:
        assert "model" in parts[i] and "body" in parts[i],i
    # The diver must be able to hold the bar while it rotates about its axle.
    for name,key in (("blue_handle","quench"),("gold_handle","break")):
        (i,dx,dy,dz),=route["motion"][name]
        assert dx==dy==dz==0 and "rotation" not in parts[i],name
        x,y,z=route["places"][key]
        assert np.allclose(np.array(parts[i]["position"],float),[x,y+1.07,z],rtol=0,atol=.0001),name
    # All windows start lit. The wave faces and spray must park below sea level.
    fades={p["fade"][0] for p in parts.values() if "fade" in p}
    for j in range(6):
        name=f"hearth_{j}"
        assert name in fades and state[name]==1,name
    for i,dx,dy,dz in route["motion"]["surge"]:
        y=float(parts[i]["position"][1])
        for p in [parts[i]]+[p for p in parts.values() if p.get("mount")==[str(i)]]:
            high=json.loads((source/p["model"][0]).read_text())["accessors"][0]["max"][1]
            assert y+high<-.7 and y+high+dy>0,(i,y,high,dy)
    wind=(source/"saltwind.ts").read_text()
    folds,_=json.JSONDecoder().raw_decode(wind.split("=",1)[1].lstrip())
    assert len(folds)==len({row[0] for row in folds})
    previous=-1
    for i,index,x,y,z,u,v,w,amount,phase,lag in folds:
        assert "model" in parts[i] and "body" in parts[i],i
        assert index==0 or index==previous+1,i
        assert np.allclose(np.array(parts[i]["position"],float),[x,y,z],rtol=0,atol=.0001),i
        assert abs(u*u+v*v+w*w-1)<.00001,i
        previous=index
    print(f"{len(models)} local models, {triangles:,} triangles, {len(textures)} verified images")
    print(f"{fields['body']} bodies, {fields['mount']} mounts, {len(controls)} mechanisms, {len(folds)} cloth pivots")
    print(f"{fields['light']} lights, {fields['projector']} projectors, {fields['decal']} decals")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source",type=Path)
    audit(cli.parse_args().source)
