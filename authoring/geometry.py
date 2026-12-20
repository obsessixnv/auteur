"""Bundle the native importer's rigid meshes for the local browser viewport."""
from base64 import b64encode
from pathlib import Path
import struct
import subprocess
import tempfile
import zlib

from .project import digest, inventory, require
from .trace import fingerprint


BODY=struct.Struct("<QIII16f")
MOUNT=struct.Struct("<QQII10f")


def collect(data, blob, *, include_meshes=True):
    version=blob[:8]
    require(len(blob)>=16 and version in (b"AUT3D001",b"AUT3D002",b"AUT3D003",b"AUT3D004"),
            "Expected editor geometry version 1 to 4")
    count,models=struct.unpack_from("<II",blob,8)
    offset=16
    parts=0
    if version!=b"AUT3D001":
        require(len(blob)>=20,"Incomplete mounted geometry header")
        parts=struct.unpack_from("<I",blob,16)[0]
        offset=20
    lookup={o["id"]:o for o in data["objects"]}
    hidden=[]
    for _ in range(count):
        require(offset+BODY.size<=len(blob),"Incomplete editor body")
        ident,kind,mesh,shape,*v=BODY.unpack_from(blob,offset)
        offset+=BODY.size
        require(shape<3 and mesh<=models,"Invalid preview shape or mesh")
        key=str(ident)
        obj=lookup.get(key)
        if obj is None:
            # Show omitted positions at their native defaults. They have no editable line.
            obj=dict(id=key,kind="dynamic" if kind else "static",position=v[3:6])
            hidden.append(obj)
        obj.update(geometry=mesh,collider=shape,dims=v[:3],quaternion=v[6:10],rgb=v[10:13],tint=v[13:16])
    mounts=[]
    for _ in range(parts):
        require(offset+MOUNT.size<=len(blob),"Incomplete mounted mesh")
        ident,parent,mesh,shown,*v=MOUNT.unpack_from(blob,offset)
        offset+=MOUNT.size
        require(0<mesh<=models and shown<=1,"Invalid mounted mesh")
        if include_meshes:
            mounts.append(dict(id=str(ident),parent=str(parent),kind="mount",geometry=mesh,
                               offset=v[:3],rotation=v[3:7],rgb=[1,1,1],tint=v[7:],shown=bool(shown)))
    meshes=[]
    images=set()
    payload=memoryview(blob)
    for index in range(1,models+1):
        require(offset+16<=len(blob),"Incomplete editor mesh header")
        vertices,indices,width,height=struct.unpack_from("<4I",blob,offset)
        offset+=16
        stride=32
        if version==b"AUT3D004":
            require(offset+4<=len(blob),"Incomplete editor vertex stride")
            stride=struct.unpack_from("<I",blob,offset)[0]
            offset+=4
            require(stride in (32,44),"Invalid editor vertex stride")
        # From version 3, (0, n) reuses the inline colour image of mesh n.
        # Track owners even when collecting only the collision shapes.
        source=0
        if version in (b"AUT3D003",b"AUT3D004"):
            if width:
                require(height>0,"Missing editor image height")
                images.add(index)
            elif height:
                require(height in images,"Expected an earlier editor mesh with an image")
                source,height=height,0
        end=offset+vertices*stride+indices*4+width*height*4
        require(end<=len(blob),"Incomplete editor mesh")
        if include_meshes:
            mesh=dict(vertices=vertices,indices=indices,width=width,height=height,
                      deflate=b64encode(zlib.compress(payload[offset:end],1)).decode("ascii"))
            if source:
                mesh["texture"]=source
            if stride==44:
                mesh["painted"]=True
            meshes.append(mesh)
        offset=end
    require(offset==len(blob),"Unexpected editor data")
    return dict(meshes=meshes,implicit=hidden,mounts=mounts)


def preview(game,data,files, *, meshes=True):
    binary=digest(game.engine)
    with tempfile.TemporaryDirectory() as work:
        path=Path(work)/"geometry.bin"
        cmd=[game.engine,"geometry",game.worlds[data["stage"]],"--out",path]
        try:
            subprocess.run(cmd if meshes else cmd+["--meshes","off"],
                           check=True,capture_output=True,text=True,timeout=120)
        except subprocess.CalledProcessError as e:
            # Saved baselines can still pin an engine without the compact export.
            if meshes or e.stderr.strip()!="eng: unknown option --meshes":
                raise
            subprocess.run(cmd,check=True,capture_output=True,text=True,timeout=120)
        result=collect(data,path.read_bytes(),include_meshes=meshes)
        if result["mounts"]:
            from .index import lines
            records={key:args for _,(key,*args) in lines(game.worlds[data["stage"]],world=True)}
            for mount in result["mounts"]:
                key=mount["id"]
                if key+".span" in records:
                    target,*offset=records[key+".span"]
                    sag=records.get(key+".sag")
                    end=list(map(float,offset))
                    drives=records.get(key+".end_slide",())
                    for axis,name in zip(drives[::2],drives[1::2],strict=True):
                        value=float(records["value."+name][0])
                        end["xyz".index(axis[-1])] += -value if axis.startswith("-") else value
                    mount.update(target=target,end=end,
                                 section=list(map(float,records.get(key+".section",(0,1)))),
                                 sag=max(0.,float(records["value."+sag[0]][0])) if sag else 0.)
        if result["implicit"]:
            # Bodies with implicit positions have no editable line in the inspector.
            from .index import lines
            disabled={key.split(".")[0] for _,(key,*v) in lines(game.worlds[data["stage"]],world=True)
                      if key.endswith(".collision") and v==["off"]}
            for obj in result["implicit"]:
                if obj["id"] in disabled:
                    obj["collision"]="off"
        require(inventory(game.root)==files and digest(game.engine)==binary,
                "Source or engine changed during scene export")
    return dict(**result,colliders_only=not meshes,source=fingerprint(files),engine=binary)
