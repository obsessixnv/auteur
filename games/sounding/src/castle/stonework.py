"""Small, deterministic glTF masonry and joinery workshop.

Faces use real world metres. Primitive generators can take local coordinates
with a movable frame, so the same ornament fits e.g. a pier and a gatehouse.
Only mesh origins, never the positions of individual stones, become bodies.
Assemblies continue to share an authored motion ID when they use many finishes.
"""
from __future__ import annotations

from array import array
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass
from math import cos, sin, sqrt, pi, tau
from pathlib import Path
import json
import re
import sys

import numpy as np


X,Y,Z,O = (1,0,0),(0,1,0),(0,0,1),(0,0,0)


def add(a,b):
    return a[0]+b[0], a[1]+b[1], a[2]+b[2]


def sub(a,b):
    return a[0]-b[0], a[1]-b[1], a[2]-b[2]


def mul(a,t):
    return a[0]*t, a[1]*t, a[2]*t


def offset(a,d,t):
    return a[0]+d[0]*t,a[1]+d[1]*t,a[2]+d[2]*t


def lerp(a,b,t=.5):
    return offset(a,sub(b,a),t)


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])


def length(a):
    return sqrt(dot(a,a))


def unit(a):
    l=length(a)
    return mul(a,1/l) if l>1.e-10 else Y


def combine(x,y,z,p):
    return (x[0]*p[0]+y[0]*p[1]+z[0]*p[2],
            x[1]*p[0]+y[1]*p[1]+z[1]*p[2],
            x[2]*p[0]+y[2]*p[1]+z[2]*p[2])


def fmt(p):
    return " ".join(f"{float(a):.7g}" for a in p)


def components(pos,faces):
    """Count components using the importer's equal-position seam convention."""
    lut={}
    keys=[]
    for p in pos.tolist():
        keys.append(lut.setdefault(tuple(p),len(lut)))
    parent=list(range(len(lut)))

    def root(i):
        while parent[i]!=i:
            parent[i]=parent[parent[i]]
            i=parent[i]
        return i

    n=len(lut)
    for a,b,c in faces.tolist():
        i,j,k = root(keys[a]),root(keys[b]),root(keys[c])
        if i!=j:
            parent[j]=i
            n-=1
        if k!=i and k!=j:
            parent[k]=i
            n-=1
    return n


@dataclass(frozen=True)
class Surface:
    tex:str|None=None
    metres:tuple=(4,4)
    tint:tuple|None=None
    rough:float|None=None
    detail:tuple=()


class Piece:
    def __init__(self):
        self.v=array('f')
        self.f=array('I')

    def push(self,pts,uv,normals):
        idx=len(self.v)//8
        self.v.extend(q for p,t,n in zip(pts,uv,normals) for q in (*p,*n,*t))
        if len(pts)==4:
            self.f.extend((idx,idx+1,idx+2,idx,idx+2,idx+3))
        elif len(pts)==3:
            self.f.extend((idx,idx+1,idx+2))
        else:
            for j in range(1,len(pts)-1):
                self.f.extend((idx,idx+j,idx+j+1))

    def bounds(self):
        p=np.frombuffer(self.v,dtype=np.float32).reshape(-1,8)[:,:3]
        return p.min(axis=0),p.max(axis=0)

    def extend(self,other):
        base=len(self.v)//8
        self.v.extend(other.v)
        self.f.frombytes((np.frombuffer(other.f,dtype=np.uint32)+base).tobytes())

    def export(self,folder,name,surface,origin=None):
        rows=np.frombuffer(self.v,dtype=np.float32).reshape(-1,8)
        f=np.frombuffer(self.f,dtype=np.uint32).reshape(-1,3)
        # Reuse only full vertex records. Coincident positions at a stone
        # edge retain their separate normals and texture coordinates.
        if len(rows)>20:
            keys=rows.view("V32").reshape(-1)
            _,first,mapping=np.unique(keys,return_index=True,return_inverse=True)
            if len(first)<len(rows):
                order=np.argsort(first)
                ids=np.empty(len(order),dtype=np.uint32)
                ids[order]=np.arange(len(order),dtype=np.uint32)
                rows=rows[first[order]]
                f=ids[mapping.reshape(-1)[f]]
        p=rows[:,:3]
        lo,hi=p.min(axis=0),p.max(axis=0)
        if origin is None:
            origin=np.round((lo+hi)*.5,4)
        p=np.ascontiguousarray(p-np.asarray(origin,dtype=np.float32))
        if max(hi-lo)>99.9999 or np.max(np.abs(p))>99.9999:
            raise ValueError(f"{name} exceeds glTF extent {lo}..{hi}")
        if max(hi-lo)<.01:
            raise ValueError(f"{name} too small: {lo}..{hi}")
        n=rows[:,3:6]
        uv=rows[:,6:8]
        parts=components(p,f)
        attrs={"POSITION":0,"NORMAL":1}
        arrays=[p,n]
        if surface.tex:
            arrays.append(uv)
            attrs["TEXCOORD_0"]=2
        prim={"attributes":attrs, "indices":len(arrays),"mode":4}
        arrays.append(f.reshape(-1,1))
        gltf={
            "asset":{"version":"2.0","generator":"Saltwake workshop"},
            "scene":0,"scenes":[{"nodes":[0]}],
            "nodes":[{"mesh":0}],
            "meshes":[{"primitives":[prim]}],
            "bufferViews":[],"accessors":[],
        }
        if surface.tex:
            prim["material"]=0
            gltf["materials"]=[{"pbrMetallicRoughness":{
                "baseColorTexture":{"index":0},"metallicRoughnessTexture":{"index":2}},
                "normalTexture":{"index":1}}]
            gltf["images"]=[{"uri":surface.tex+"_"+tag+".png"} for tag in "anf"]
            gltf["textures"]=[{"source":i} for i in range(3)]
        data=bytearray()
        for i,a in enumerate(arrays):
            ix=i==len(arrays)-1
            shape="SCALAR" if ix else "VEC"+str(a.shape[1])
            accessor={"bufferView":i,"componentType":5125 if ix else 5126,"count":len(a),"type":shape}
            if i==0:
                accessor.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
            gltf["accessors"].append(accessor)
            gltf["bufferViews"].append({"buffer":0,"byteOffset":len(data),
                                        "byteLength":a.nbytes,"target":34963 if ix else 34962})
            data.extend(a.astype("<u4" if ix else "<f4",copy=False).tobytes())
        gltf["buffers"]=[{"uri":name+".bin","byteLength":len(data)}]
        recipe=f"provider fixture\nprompt Saltwake {name.replace('_',' ')}\nseed 2803\nscale 1\ntriangles {len(f)}\nparts {parts}\n"
        (folder/(name+".bin")).write_bytes(data)
        (folder/(name+".gltf")).write_text(json.dumps(gltf,separators=(',',':'))+"\n")
        (folder/(name+".recipe")).write_text(recipe)
        return tuple(origin),len(f),parts


class Yard:
    """Collect and export material batches. A section can be a moving parent."""

    def __init__(self,dest,surfaces,*,batch=False):
        self.folder=Path(dest)/"models"/"stone"
        self.folder.mkdir(exist_ok=True,parents=True)
        self.surfaces=surfaces
        self.world=[]
        self.ids=set()
        self.folds=[]
        self.next_id=11000
        self.counts=Counter()
        self.files=set()
        self.origin=O
        self.axes=X,Y,Z
        self.tex_origin=(0,0)
        self.work={}
        self.section_name=None
        self.serial=Counter()
        self.pending={}
        self.batch=batch

    def id(self,requested=None):
        i=requested
        if i is None:
            i=self.next_id
            self.next_id+=1
        if i in self.ids or not 10000<=i<50000:
            raise ValueError(f"Repeated or out-of-range body ID {i}")
        self.ids.add(i)
        return i

    def body(self,name,p,finish,requested=None,parent=None):
        i=self.id(requested)
        out=self.world
        if parent is None:
            out.extend((f"{i}.body static",f"{i}.shape ball .03",f"{i}.collision off"))
        else:
            out.append(f"{i}.mount {parent}")
        out.extend((f"{i}.position {fmt(p)}",f"{i}.model models/stone/{name}.gltf"))
        mat=self.surfaces[finish]
        if mat.tint is not None and parent is None:
            out.append(f"{i}.colour {fmt(mat.tint)}")
        if mat.rough is not None and parent is None:
            out.append(f"{i}.roughness {mat.rough}")
        out.extend(f"{i}.{arg}" for arg in mat.detail)
        return i

    def lamp(self,p,rgb,lumens,radius,*,emission=None,bulb=.028,shadow=None):
        i=self.id()
        self.world.extend((f"{i}.body static",f"{i}.shape ball {bulb}",f"{i}.collision off",
                           f"{i}.position {fmt(self.point(p))}",f"{i}.colour {fmt(rgb)}",
                           f"{i}.light {fmt(rgb)} {lumens} {radius}"+(f" shadow {shadow}" if shadow else "")))
        if emission:
            self.world.append(f"{i}.emission {fmt(emission)}")
        self.counts["lamps"]+=1
        return i

    @contextmanager
    def section(self,name,*,body=None,origin=None):
        assert self.section_name is None, self.section_name
        assert re.fullmatch(r"[a-z0-9_]+",name)
        self.section_name=name
        self.work={}
        self.owner=body
        self.pin=origin
        yield
        self.flush()
        self.section_name=None

    @contextmanager
    def joint(self,name,number,pivot):
        """One articulated strip within a larger, otherwise rigid assembly."""
        old=self.section_name,self.work,self.owner,self.pin
        self.section_name=None
        try:
            with self.section(name,body=number,origin=pivot):
                yield
        finally:
            self.section_name,self.work,self.owner,self.pin=old

    def flush(self):
        for finish,pieces in self.work.items():
            for piece in pieces:
                if not piece.f:
                    continue
                tag=f"{self.section_name}_{finish}"
                self.serial[tag]+=1
                name=tag if self.serial[tag]==1 else f"{tag}_{self.serial[tag]}"
                if self.batch and self.pin is None and self.owner is None:
                    self.pending.setdefault(finish,[]).append((name,piece))
                    continue
                p,triangles,parts=piece.export(self.folder,name,self.surfaces[finish],self.pin)
                self.counts.update(triangles=triangles,parts=parts,meshes=1)
                if self.owner is None or self.owner not in self.ids:
                    self.body(name,p,finish,requested=self.owner)
                    if self.owner:
                        self.pin=p
                else:
                    self.body(name,sub(p,self.pin),finish,parent=self.owner)
                self.files.add(name)
        self.work={}

    def package(self):
        """Keep animation ownership, ocean instances and light IDs separate.

        Static sections using identical surface parameters are combined on
        output. Each batch retains the original faces, texture coordinates and
        normals, and stays within the importer bounds in all three axes.
        """
        batches={}
        for finish,pieces in self.pending.items():
            packs=[]
            pieces.sort(key=lambda t:(-len(t[1].f),t[0]))
            for name,piece in pieces:
                lo,hi=piece.bounds()
                candidates=[]
                for i,(titles,g,a,b) in enumerate(packs):
                    if len(g.f)+len(piece.f)>3*19996:
                        continue
                    u,v=np.minimum(lo,a),np.maximum(hi,b)
                    if max(v-u)>99.9:
                        continue
                    score=float(np.sum((v-u)**2)-np.sum((b-a)**2)*.75)
                    candidates.append((score,i,u,v))
                if not candidates:
                    packs.append(([name],piece,lo,hi))
                else:
                    _,i,u,v=min(candidates,key=lambda t:t[:2])
                    titles,g,a,b=packs[i]
                    titles.append(name)
                    g.extend(piece)
                    packs[i]=(titles,g,u,v)
            for i,(titles,piece,lo,hi) in enumerate(packs):
                name=f"coast_{finish}_{i+1:02d}"
                p,triangles,parts=piece.export(self.folder,name,self.surfaces[finish])
                self.counts.update(triangles=triangles,parts=parts,meshes=1)
                self.body(name,p,finish)
                self.files.add(name)
                batches[name]=titles
        self.pending.clear()
        if batches:
            (self.folder.parent.parent/"stone_batches.json").write_text(json.dumps(batches,indent=2)+"\n")
        # Only tidy older files produced by this builder in its own output area.
        for recipe in self.folder.glob("*.recipe"):
            if recipe.stem in self.files:
                continue
            if not recipe.read_text().startswith("provider fixture\nprompt Saltwake "):
                continue
            for ext in (".gltf",".bin",".recipe"):
                recipe.with_suffix(ext).unlink(missing_ok=True)

    @contextmanager
    def frame(self,p=O,*,turn=0,axes=None):
        old=(self.origin,self.axes)
        self.origin=self.point(p)
        if axes is None:
            c,s=cos(turn),sin(turn)
            axes=((c,0,-s),Y,(s,0,c))
        self.axes=tuple(combine(*self.axes,d) for d in axes)
        yield
        self.origin,self.axes=old

    @contextmanager
    def shift(self,u,v):
        old=self.tex_origin
        self.tex_origin=(u,v)
        yield
        self.tex_origin=old

    def point(self,p):
        return add(self.origin,combine(*self.axes,p))

    def poly(self,m,points,*,normal=None,normals=None,uv=None,flip=False):
        """Convex polygon fan. Counterclockwise as seen from outside."""
        assert self.section_name is not None
        count=len(points)
        if normal is None and normals is None:
            a,b,c=points[:3]
            normal=unit(cross(sub(b,a),sub(c,a)))
        if uv is None:
            n=normal if normal is not None else normals[0]
            x,y,z=abs(n[0]),abs(n[1]),abs(n[2])
            if y>=x and y>=z:
                uv=[(p[0],p[2]) for p in points]
            elif z>=x:
                uv=[(p[0],-p[1]) for p in points]
            else:
                uv=[(p[2],-p[1]) for p in points]
        if flip:
            points=list(reversed(points))
            uv=list(reversed(uv))
            if normals is None:
                normal=mul(normal,-1)
            else:
                normals=[mul(n,-1) for n in reversed(normals)]
        uv0,uv1=self.tex_origin
        su,sv=self.surfaces[m].metres
        uv=[(u/su+uv0,v/sv+uv1) for u,v in uv]
        if normals is None:
            normals=[combine(*self.axes,normal)]*count
        else:
            normals=[combine(*self.axes,n) for n in normals]
        transformed=[self.point(p) for p in points]
        batch=self.work.get(m)
        if batch is None:
            batch=self.work[m]=[Piece()]
        if len(batch[-1].f)>3*(19980-count):
            batch.append(Piece())
        batch[-1].push(transformed,uv,normals)

    def quad(self,m,a,b,c,d,**kw):
        self.poly(m,(a,b,c,d),**kw)

    def tri(self,m,a,b,c,**kw):
        self.poly(m,(a,b,c),**kw)

    def box(self,m,c,s,*,omit="",turn=0):
        if turn:
            with self.frame(c,turn=turn):
                self.box(m,O,s,omit=omit)
            return
        x,y,z=sub(c,mul(s,.5))
        u,v,w=add(c,mul(s,.5))
        if "n" not in omit:
            self.quad(m,(u,y,z),(x,y,z),(x,v,z),(u,v,z),normal=(0,0,-1))
        if "s" not in omit:
            self.quad(m,(x,y,w),(u,y,w),(u,v,w),(x,v,w),normal=Z)
        if "w" not in omit:
            self.quad(m,(x,y,z),(x,y,w),(x,v,w),(x,v,z),normal=(-1,0,0))
        if "e" not in omit:
            self.quad(m,(u,y,w),(u,y,z),(u,v,z),(u,v,w),normal=X)
        if "t" not in omit:
            self.quad(m,(x,v,w),(u,v,w),(u,v,z),(x,v,z),normal=Y)
        if "b" not in omit:
            self.quad(m,(x,y,z),(u,y,z),(u,y,w),(x,y,w),normal=(0,-1,0))

    def beam(self,m,a,b,w,d=None,*,front=Z,omit=""):
        """Rectangular member, longitudinal axis Y, cross-section X,Z."""
        delta=sub(b,a)
        dy=unit(delta)
        if abs(dot(dy,front))>.995:
            front=X if abs(dy[0])<.9 else Y
        dx=unit(cross(dy,front))
        dz=cross(dx,dy)
        with self.frame(lerp(a,b),axes=(dx,dy,dz)):
            self.box(m,O,(w,length(delta),d or w),omit=omit)

    def prism(self,m,profile,z0,z1,*,cap=True):
        """Extrude a convex CCW XY profile, front face at z1."""
        p0=[(x,y,z0) for x,y in profile]
        p1=[(x,y,z1) for x,y in profile]
        if cap:
            self.poly(m,p1,normal=Z)
            self.poly(m,list(reversed(p0)),normal=(0,0,-1))
        for i in range(len(p0)):
            self.quad(m,p0[i-1],p0[i],p1[i],p1[i-1])

    def lathe(self,m,c,profile,*,sides=12,spin=0,smooth=True,cap=True):
        """Turn a list of (height,radius) pairs around a vertical spindle."""
        ring=[(cos(spin+tau*i/sides),0,sin(spin+tau*i/sides)) for i in range(sides)]
        rows=[[add(c,(d[0]*r,y,d[2]*r)) for d in ring] for y,r in profile]
        mid=tau*max(r for y,r in profile)/sides
        v=0
        for j in range(len(rows)-1):
            y,r=profile[j]
            h,s=profile[j+1]
            v2=v-((h-y)**2+(r-s)**2)**.5
            norms=([unit((x*(h-y),r-s,z*(h-y))) for x,_,z in ring] if smooth else None)
            for i in range(sides):
                k=(i+1)%sides
                kw={}
                if smooth:
                    kw["normals"]=(norms[i],norms[i],norms[k],norms[k])
                self.quad(m,rows[j][i],rows[j+1][i],rows[j+1][k],rows[j][k],
                          uv=((i*mid,v),(i*mid,v2),((i+1)*mid,v2),((i+1)*mid,v)),**kw)
            v=v2
        if cap:
            self.poly(m,rows[0],normal=(0,-1,0))
            self.poly(m,list(reversed(rows[-1])),normal=Y)

    def pole(self,m,a,b,r,*,sides=8,r2=None,cap=True,smooth=True):
        delta=sub(b,a)
        dy=unit(delta)
        front=Z if abs(dy[2])<.985 else X
        dx=unit(cross(dy,front))
        dz=cross(dx,dy)
        with self.frame(a,axes=(dx,dy,dz)):
            self.lathe(m,O,[(0,r),(length(delta),r2 or r)],sides=sides,smooth=smooth,cap=cap)

    def ring(self,m,c,r,w,d,*,steps=36,start=0,end=tau,flush=False,back=True):
        """A raised annular strip, or a flush metal inlay seen from +Z."""
        inn=r-w*.5
        out=r+w*.5
        assert inn>0
        for i in range(steps):
            a=start+(end-start)*i/steps
            b=start+(end-start)*(i+1)/steps
            def pos(ang,rad,z):
                return add(c,(cos(ang)*rad,sin(ang)*rad,z))
            p,q,t,u=pos(a,inn,d*.5),pos(a,out,d*.5),pos(b,out,d*.5),pos(b,inn,d*.5)
            self.quad(m,p,q,t,u,normal=Z)
            if flush:
                continue
            v,h,j,k=[offset(pt,Z,-d) for pt in (p,q,t,u)]
            if back:
                self.quad(m,h,v,k,j,normal=(0,0,-1))
            self.quad(m,q,h,j,t)
            self.quad(m,v,p,u,k)
            if end-start<tau-.00001:
                if i==0:
                    self.quad(m,v,h,q,p)
                if i==steps-1:
                    self.quad(m,j,k,u,t)


def face_yaw(side):
    return {"n":0,"s":pi,"e":-pi/2,"w":pi/2}[side]
