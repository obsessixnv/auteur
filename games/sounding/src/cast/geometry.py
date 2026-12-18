"""Small loft, plate and drawn-wire modelling tools for the Saltwake costumes.

Model local axes follow the game's world. A figure stands on +Y and looks
down -Z. A hand tool points along -Z. A garment runs down the local Y axis.
All lengths in metres, all angles in radians.
"""
from pathlib import Path
from contextlib import contextmanager
import math
import json
import numpy as np

sin, cos, pi = math.sin, math.cos, math.pi
TAU = 2*pi
X, Y, Z = np.eye(3)
ORIGIN = np.zeros(3)
ARRAY = np.asarray

# Each square has a safe inset to keep adjacent dyes out of its top mip levels.
TILES = (
    "iron", "silver", "brass", "bronze",
    "leather", "soot", "wool", "red",
    "mail", "salt", "frieze", "teal",
    "trim", "glass", "oak", "pall"
)

def units(v):
    v = ARRAY(v, float)
    n = np.linalg.norm(v, axis=-1, keepdims=True)
    return v / np.maximum(n, 1.e-15)

def column(*xyz):
    return np.stack(np.broadcast_arrays(*xyz), axis=-1)

def dot(a,b):
    return np.sum(ARRAY(a)*ARRAY(b),axis=-1)

def rx(a):
    s,c=sin(a),cos(a)
    return ARRAY(((1,0,0),(0,c,-s),(0,s,c)))

def ry(a):
    s,c=sin(a),cos(a)
    return ARRAY(((c,0,s),(0,1,0),(-s,0,c)))

def rz(a):
    s,c=sin(a),cos(a)
    return ARRAY(((c,-s,0),(s,c,0),(0,0,1)))

def frame(axis,hint=X):
    """Right handed basis with axis along +Y and hint indicating +X."""
    y = units(axis)
    if abs(dot(y, hint)) > .995:
        hint = Z if abs(y[2]) < .8 else Y
    z = units(np.cross(hint, y))
    return np.stack([np.cross(y,z), y, z], axis=1)

def signed_pow(v, p):
    return np.sign(v)*np.abs(v)**p

def uv_patch(uv,mat):
    if type(mat)==tuple:
        mat, u0,v0,u1,v1 = mat
        uv = ARRAY([u0,v0])+uv*ARRAY([u1-u0,v1-v0])
    if mat=='tress':
        uv=uv*ARRAY([1.,.303])+ARRAY([0.,.019])
        mat='trim'
    elif mat=='trim':
        uv=uv*ARRAY([1.,.628])+ARRAY([0.,.366])
    elif mat=='rim':
        uv=uv*ARRAY([1.,.112])+ARRAY([0.,.019])
        mat='frieze'
    elif mat=='frieze':
        uv=uv*ARRAY([1.,.821])+ARRAY([0.,.179])
    elif mat=='lens':
        uv=uv*ARRAY([.476,1.])+ARRAY([.524,0.])
        mat='glass'
    elif mat=='glass': uv=uv*ARRAY([.476,.647])
    elif mat=='ember':
        uv=uv*ARRAY([.443,.262])+ARRAY([.016,.724])
        mat='glass'
    if mat=='portrait': return uv*.984+.008
    if mat=='porcelain': return uv*.07+ARRAY([.147,.125])
    if mat in ('shroud_l','shroud_r','fray'):
        if mat=='fray': return uv*ARRAY([.023,.093])+ARRAY([.069,.836])
        return (uv*.982+.009)*ARRAY([.5,1.])+ARRAY([.5 if mat=='shroud_r' else 0.,0.])
    i=TILES.index(mat)
    return (ARRAY([i%4, i//4])+ .025 + uv*.95)/4

def orient2(a,b,c):
    return (b[0]-a[0])*(c[1]-a[1])-(c[0]-a[0])*(b[1]-a[1])

def triangulate(points):
    """Ear clipping of simple CCW polygons. No three collinear edges needed."""
    ids=list(range(len(points)))
    tris=[]
    while len(ids)>2:
        for i,k in enumerate(ids):
            a,c=ids[i-1],ids[(i+1)%len(ids)]
            A,B,C = points[a],points[k],points[c]
            if orient2(A,B,C)<1.e-12:
                continue
            if any(min(orient2(A,B,p),orient2(B,C,p),orient2(C,A,p))>=-1.e-12
                   for j in ids if j not in (a,k,c) for p in (points[j],)):
                continue
            tris.append((a,k,c))
            del ids[i]
            break
        else:
            raise ValueError(f'not a simple polygon: {points}')
    return ARRAY(tris,dtype=np.int32)

class Mesh:
    def __init__(self, label, scale=1):
        self.label=label
        self.shapes=[]
        self.buf=[]
        self.t=ORIGIN
        self.r=np.eye(3)*scale
        self.vertex_base=0

    @contextmanager
    def at(self, t=ORIGIN, r=None, scale=None):
        ot,orr=self.t,self.r
        self.t=ot+orr@ARRAY(t)
        if r is not None: self.r=self.r@ARRAY(r)
        if scale is not None: self.r=self.r*ARRAY(scale)
        try:
            yield self
        finally:
            self.t,self.r=ot,orr

    def _face(self, mat,p,uv,tri,smooth=None):
        p=ARRAY(p,dtype=float).reshape(-1,3)
        p=p@self.r.T + self.t
        uv=ARRAY(uv,dtype=float).reshape(-1,2)
        tri=ARRAY(tri,dtype=np.int32).reshape(-1,3)
        if np.linalg.det(self.r)<0: tri=tri[:,::-1]
        a,b,c=p[tri].transpose(1,0,2)
        fn=np.cross(b-a,c-a)
        if np.any(np.linalg.norm(fn,axis=1)<1e-12):
            raise ValueError('zero area triangle '+self.label+' '+str(mat))
        # Angle-weighted smoothing, including duplicated texture seam vertices.
        n=np.zeros_like(p)
        for k in range(3):
            u,v=(p[tri[:,(k+j)%3]]-p[tri[:,k]] for j in (1,2))
            angle=np.arccos(np.clip(dot(units(u),units(v)),-1.,1.))
            np.add.at(n, tri[:,k],units(fn)*angle[:,None])
        if smooth is not None:
            common=np.zeros_like(n)
            np.add.at(common,smooth,n)
            n=common[smooth]
        n=units(n)
        # Tight changes of direction at a chipped hem or flange need a
        # hard edge. Split their face normals, retaining the joined seam.
        hard=(dot(units(fn)[:,None,:],n[tri])<.031).any(axis=1)
        if hard.any():
            extras=tri[hard].ravel()
            tri=tri.copy()
            tri[hard]=np.arange(len(p),len(p)+len(extras)).reshape(-1,3)
            p=np.concatenate([p,p[extras]])
            uv=np.concatenate([uv,uv[extras]])
            n=np.concatenate([n,np.repeat(units(fn[hard]),3,axis=0)])
            used,ix=np.unique(tri.ravel(),return_inverse=True)
            tri=ix.reshape(-1,3)
            p,n,uv=p[used],n[used],uv[used]
        self.buf.append((p,n,uv_patch(uv,mat),tri+self.vertex_base))
        self.vertex_base+=len(p)

    def _seal(self):
        self.shapes.append(self.buf)
        self.buf=[]

    def _grid(self, mat, grid, u=None, v=None, smooth_u=False, smooth_v=False, flip=False):
        rows,n=grid.shape[:2]
        if u is None: u=np.linspace(0,1,n)
        if v is None: v=np.linspace(0,1,rows)
        uv=column(ARRAY(u), 1-ARRAY(v)[:,None])
        # Keep the hammered grain isotropic on narrow edging and plate
        # bands, reserving the full pattern for borders and woven motifs.
        if type(mat)==str and mat in TILES and mat not in ('frieze','trim','glass','lens'):
            width=np.linalg.norm(np.diff(grid,axis=1),axis=-1).sum(axis=1).mean()
            height=np.linalg.norm(np.diff(grid,axis=0),axis=-1).sum(axis=0).mean()
            ratio=max(.001,height/max(1e-7,width))
            if ratio<1:
                uv[:, :, 1]=.5+(uv[:, :, 1]-.5)*max(.036,ratio**.811)
            elif not smooth_u:
                uv[:, :, 0]=.5+(uv[:, :, 0]-.5)*max(.052,(1./ratio)**.697)
        ids=np.arange(rows*n).reshape(rows,n)
        a=ids[:-1,:-1].ravel()
        tri=np.concatenate([column(a,a+n,a+1), column(a+1,a+n,a+n+1)])
        if flip: tri=tri[:,::-1]
        if smooth_u: ids[:,-1]=ids[:,0]
        if smooth_v: ids[-1]=ids[0]
        self._face(mat,grid,uv,tri,ids.ravel())

    def rings(self, mat, rings, closed=False, capmat=None, v=None):
        """Ring loft. Each row, seen from above its axis, runs front to right."""
        rings=ARRAY(rings)
        if closed: rings=np.concatenate((rings,rings[:1]),axis=0)
        rows,n=rings.shape[:2]
        if v is None:
            arc=np.linalg.norm(np.diff(rings,axis=0),axis=-1).mean(axis=-1)
            v=np.concatenate(([0.],np.cumsum(arc)))/arc.sum()
        self._grid(mat,np.concatenate((rings,rings[:,:1]),axis=1),v=v,smooth_u=True,smooth_v=closed)
        if not closed:
            j=np.arange(n)
            uv=column(.5+.48*np.sin(j*TAU/n), .5-.48*np.cos(j*TAU/n))
            tri=column(j,(j+1)%n,n)
            for i,t in [(0,tri),(-1,tri[:,::-1])]:
                self._face(capmat or mat, np.vstack([rings[i],rings[i].mean(axis=0)]),np.vstack([uv,[.5,.5]]),t)
        self._seal()

    def loft(self, mat, profile, n=14, p=1, twist=0, warp=None, phase=0, capmat=None):
        """Profile rows (y, radiusX[, radiusZ[, x[, z]]]). Shape p<1 squares the section."""
        theta=TAU*np.arange(n)/n + phase
        rings=[]
        for i,row in enumerate(profile):
            y, a=row[:2]
            b,x,z=(tuple(row[2:])+(a,0,0)[len(row)-2:])
            angle=theta+twist*i/(len(profile)-1)
            ring=column(x+a*signed_pow(np.sin(angle),p), y, z-b*signed_pow(np.cos(angle),p))
            if warp: ring=warp(ring, theta, i)
            rings.append(ring)
        self.rings(mat,rings,capmat=capmat)

    def dome(self,mat,c,r,n=10,m=6,p=1):
        # Truncated poles keep cap UVs independent of the side seam.
        with self.at(c,scale=r):
            self.loft(mat,[(signed_pow(np.sin(a),p), cos(a)**p)
                for a in np.linspace(-pi/2+pi/(3.5*m), pi/2-pi/(3.5*m), m)],n,p,phase=pi if mat=='glass' else 0)

    def shaft(self,mat,a,b,r,n=10,r2=None,lip=0,p=1,hint=X,capmat=None):
        a,b=ARRAY(a),ARRAY(b)
        L=np.linalg.norm(b-a)
        if r2 is None: r2=r
        with self.at(a, frame(b-a,hint)):
            if lip:
                d=min(lip,L*.35,r*.45,r2*.45)
                self.loft(mat,[(0,r-d),(d,r),(L-d,r2),(L,r2-d)],n,p,capmat=capmat)
            else: self.loft(mat,[(0,r),(L,r2)],n,p,capmat=capmat)

    def tube(self,mat,path,r,n=6,loop=False,hint=X):
        path=ARRAY(path,dtype=float)
        tangent=units(np.roll(path,-1,axis=0)-np.roll(path,1,axis=0))
        if not loop:
            tangent[0]=units(path[1]-path[0])
            tangent[-1]=units(path[-1]-path[-2])
        # Transport a frame along each path to avoid twists on inclined loops.
        frames=[]
        for t in tangent:
            f=frame(t,hint)
            frames.append(f)
            hint=f[:,0]
        if loop:
            newx=frame(tangent[0],hint)[:,0]
            phi=math.atan2(-dot(newx,frames[0][:,2]),dot(newx,frames[0][:,0]))
            frames=[f@ry(-phi*i/len(frames)) for i,f in enumerate(frames)]
        a=np.arange(n)*TAU/n
        circle=column(np.sin(a),0,-np.cos(a))
        rings=path[:,None,:]+ARRAY(r).reshape(-1,1,1)*(circle@np.transpose(frames,(0,2,1)))
        self.rings(mat,rings,closed=loop)

    def hoop(self,mat,c,radius,wire,n=16,m=6,axis=Y,start=0,end=TAU,p=1):
        loop=abs(end-start-TAU)<1.e-8
        a=np.linspace(start,end,n,endpoint=not loop)
        circ=column(signed_pow(np.sin(a),p),0,-signed_pow(np.cos(a),p))
        f=frame(axis)
        path=ARRAY(c)+(circ*radius)@f.T
        self.tube(mat,path,wire,m,loop,hint=f[:,1])

    def plate(self,mat,polygon,z,thick,edge=None,bevel=0,face=None):
        """Extrude a drawing in XY around its centre plane z. Front points towards -Z."""
        xy=ARRAY(polygon,dtype=float)
        total=sum(orient2([0,0],a,b) for a,b in zip(xy,np.roll(xy,-1,axis=0)))
        if total<0: xy=xy[::-1].copy()
        n=len(xy)
        uv=(xy-xy.min(axis=0))/(xy.max(axis=0)-xy.min(axis=0))
        uv[:,1]=1-uv[:,1]
        tri=triangulate(xy)
        outer=xy
        if bevel:
            e=units(np.roll(xy,-1,axis=0)-xy)
            edge_n=column(-e[:,1],e[:,0])
            bi=units(edge_n+np.roll(edge_n,1,axis=0))
            xy=xy+bevel*bi/np.maximum(.3,dot(edge_n,bi))[:,None]
        z0,z1=z-thick*.5,z+thick*.5
        a=column(xy[:,0],xy[:,1],z0)
        b=column(xy[:,0],xy[:,1],z1)
        self._face(face or mat,a,uv,tri[:,::-1])
        self._face(mat,b,uv,tri)
        j=np.r_[0:n,0]
        arc=np.cumsum([0]+list(np.linalg.norm(np.diff(xy[j],axis=0),axis=1)))
        if bevel:
            d=min(thick*.42,bevel)
            c=column(outer[:,0],outer[:,1],z0+d)
            h=column(outer[:,0],outer[:,1],z1-d)
            for A,B in [(a,c),(c,h),(h,b)]:
                self._grid(edge or mat,ARRAY([A[j],B[j]]),u=arc/arc[-1],flip=True)
        else:
            self._grid(edge or mat,ARRAY([a[j],b[j]]),u=arc/arc[-1],flip=True)
        self._seal()

    def block(self,mat,c,size,edge=None,bevel=0):
        a,b,t=ARRAY(size)*.5
        with self.at(c): self.plate(mat,[(-a,-b),(a,-b),(a,b),(-a,b)],0,2*t,edge,bevel)

    def _parts(self):
        # Import joins shapes touching at an exactly equal float position.
        links=list(range(len(self.shapes)))
        owners={}
        def root(i):
            while links[i]!=i: i=links[i]
            return i
        for i,shape in enumerate(self.shapes):
            for patch in shape:
                p=patch[0].astype('<f4')
                p[p==0]=0
                for xyz in p.view('V12').ravel().tolist():
                    j=owners.setdefault(xyz,i)
                    if i!=j: links[root(i)]=root(j)
        return sum(i==j for i,j in enumerate(links))

    def export(self,folder:Path, atlas='loom'):
        blocks=[patch for shape in self.shapes for patch in shape]
        pos,normal,uv,indices=(np.concatenate(s,axis=0).astype(dtype)
                               for s,dtype in zip(zip(*blocks),('<f4','<f4','<f4','<u4')))
        assert len(indices)<=20000, (self.label,len(indices))
        assert np.isfinite(pos).all()
        assert np.min(np.linalg.norm(normal,axis=-1))>.999
        views=[];access=[];data=bytearray()
        for i,(a,kind) in enumerate(((pos,'VEC3'),(normal,'VEC3'),(uv,'VEC2'),(indices.ravel(),'SCALAR'))):
            views.append(dict(buffer=0,byteOffset=len(data),byteLength=a.nbytes))
            data.extend(a.tobytes())
            ac=dict(bufferView=i,componentType=5125 if i==3 else 5126,count=len(a),type=kind)
            if i==0: ac.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
            access.append(ac)
        attrs=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2)
        mat=dict(normalTexture=dict(index=1),pbrMetallicRoughness=dict(
                 baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=2)))
        gltf=dict(asset=dict(version='2.0', generator='Saltwake costume workshop'),scene=0,
            scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],
            meshes=[dict(primitives=[dict(attributes=attrs,indices=3,material=0)])],
            materials=[mat],textures=[dict(source=i) for i in range(3)],
            images=[dict(uri=f'{atlas}_{s}.png') for s in ('dye','stitch','wax')],
            accessors=access,bufferViews=views,buffers=[dict(uri=self.label+'.bin',byteLength=len(data))])
        folder.mkdir(parents=True,exist_ok=True)
        (folder/f'{self.label}.gltf').write_text(json.dumps(gltf,separators=(',',':'))+'\n')
        (folder/f'{self.label}.bin').write_bytes(data)
        parts=self._parts()
        (folder/f'{self.label}.recipe').write_text(
            'provider fixture\nprompt Saltwake '+self.label+'\nseed 17\nscale 1\n'
            f'triangles {len(indices)}\nparts {parts}\n')
        return (self.label,len(indices),parts,len(pos))
