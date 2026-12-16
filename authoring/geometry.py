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


def collect(data, blob, *, include_meshes=True):
    require(len(blob)>=16 and blob[:8]==b"AUT3D001","Expected editor geometry version 1")
    count,models=struct.unpack_from("<II",blob,8)
    offset=16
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
    meshes=[]
    for _ in range(models):
        require(offset+16<=len(blob),"Incomplete editor mesh header")
        vertices,indices,width,height=struct.unpack_from("<4I",blob,offset)
        offset+=16
        end=offset+vertices*32+indices*4+width*height*4
        require(end<=len(blob),"Incomplete editor mesh")
        if include_meshes:
            meshes.append(dict(vertices=vertices,indices=indices,width=width,height=height,
                           deflate=b64encode(zlib.compress(blob[offset:end], 1)).decode("ascii")))
        offset=end
    require(offset==len(blob),"Unexpected editor data")
    return dict(meshes=meshes,implicit=hidden)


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
