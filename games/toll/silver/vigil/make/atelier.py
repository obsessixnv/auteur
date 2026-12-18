"""Foundry for hand-built solids. Coordinates in metres, Y up. No external meshes."""
from pathlib import Path
from math import *
import struct, json, os, random
import numpy as np
from PIL import Image,ImageDraw
from contextlib import contextmanager

PI=pi
TAU=2*pi
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def add(a,b):return tuple(x+y for x,y in zip(a,b))
def mul(a,q):return tuple(x*q for x in a)
def length(a):return sqrt(sum(x*x for x in a))
def unit(a):return mul(a,1/max(length(a),1e-10))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def axis(a):
    t=unit(a); n=unit(cross(t,(0,1,0) if abs(t[1])<.9 else (0,0,1)))
    return (n,t,cross(n,t))
def vprod(r,p):
    x,y,z=p; a,b,c=r
    return (a[0]*x+b[0]*y+c[0]*z,a[1]*x+b[1]*y+c[1]*z,a[2]*x+b[2]*y+c[2]*z)
def mm(a,b):return tuple(vprod(a,v) for v in b)
I=((1.,0.,0.),(0.,1.,0.),(0.,0.,1.))
def rx(a):return ((1.,0.,0.),(0.,cos(a),sin(a)),(0.,-sin(a),cos(a)))
def ry(a):return ((cos(a),0.,-sin(a)),(0.,1.,0.),(sin(a),0.,cos(a)))
def rz(a):return ((cos(a),sin(a),0.),(-sin(a),cos(a),0.),(0.,0.,1.))
def rxz(a,b):return mm(rx(a),rz(b))
def ring(i,n):return TAU*i/n
def arc(a,b,q):return a+(b-a)*q
def mix(a,b,q):return tuple(arc(x,y,q) for x,y in zip(a,b))

# Name, base sRGB, roughness, metallic, emission mask.
palette=[
('pitch','161923',.53,.1,0),('leather','392526',.46,.17,0),('red','d32c2e',.66,.08,0),('velvet','82132b',.78,.05,0),
('iron','424958',.37,.68,0),('silver','bbcad0',.32,.81,0),('gold','ebb35e',.33,.81,0),('bronze','795542',.45,.64,0),
('verdigris','467470',.54,.48,0),('ivory','e5cda9',.48,.06,0),('ash','606672',.8,.0,0),('pearl','f9e4b2',.42,.09,1),
('fire','ff892d',.5,.1,1),('ice','adfaff',.35,.2,1),('scarlet','ff1427',.48,.05,1),('teal','133f4b',.52,.34,0)]
inks={k:i for i,(k,*_) in enumerate(palette)}

def rgb(h):return tuple(int(h[i:i+2],16) for i in [0,2,4])
def saveimage(a,path): Image.fromarray(np.uint8(np.clip(a,0,255))).save('art/'+path+'.png',compress_level=3)
def fbm(side,sizes,seed=5):
    """Tileable cubic noise."""
    rng=np.random.default_rng(seed)
    ans=0.
    for n,w in sizes:
        d=3
        t=np.pad(rng.standard_normal((n,n)).astype(np.float32),d,mode='wrap')
        k=d*side//n
        src=Image.fromarray(t).resize((side+k*2,side+k*2),Image.Resampling.BICUBIC)
        ans=ans+np.array(src)[k:k+side,k:k+side]*w
    return ans
def normalmap(h,amount=1.):
    dx=(np.roll(h,1,axis=1)-np.roll(h,-1,axis=1))*amount*.5
    dy=(np.roll(h,1,axis=0)-np.roll(h,-1,axis=0))*amount*.5
    n=np.stack((dx,dy,np.ones(h.shape)),axis=-1)
    return 127.5+127.5*n/np.linalg.norm(n,axis=-1)[:,:,None]
def paints(side=256):
    r=side//4
    c=np.empty((side,side,3))
    f=np.empty_like(c)
    n=np.empty_like(c)
    for k,(name,col,rough,metal,glow) in enumerate(palette):
        v=fbm(r,[(2,.055),(4,.05),(8,.043),(16,.041),(32,.041),(64,.05)],k)
        h=fbm(r,[(2,.31),(8,.26),(16,.12),(32,.05),(64,.06)],k+50)
        if name in ['velvet','red','pitch']:
            y,x=np.mgrid[:r,:r]
            h+=np.sin((x+y)*2.6)*.092
            v+=np.cos((x+y)*2.6)*.041
        q=np.s_[(k//4)*r:(k//4+1)*r,(k%4)*r:(k%4+1)*r,:]
        c[q]=np.array(rgb(col))*(1+v[:,:,None])
        f[q]=np.stack((np.full_like(v,glow*255),np.clip(rough-v*.35,.08,.91)*255,np.full_like(v,metal*255)),axis=-1)
        n[q]=normalmap(h,.62)
    for suf,a in zip('cfn',[c,f,n]): saveimage(a,'enamel'+suf)

class Mesh:
    def __init__(self,texture='enamel',tile=1):
        self.texture=texture
        self.tile=tile
        self.ps=[]; self.ns=[]; self.uv=[]
        self.indices=[]
        self.org=(0,0,0); self.ori=I
        self.col='ivory'
        self.parent={}
        self.start=None
    def point(self,p):
        x,y,z=vprod(self.ori,p)
        return x+self.org[0],y+self.org[1],z+self.org[2]
    @contextmanager
    def at(self,p=(0,0,0),r=I):
        org,ori=self.org,self.ori
        self.org=self.point(p);self.ori=mm(self.ori,r)
        try:yield self
        finally:self.org,self.ori=org,ori
    @property
    def count(self):return len(self.indices)//3
    def _find(self,a):
        p=self.parent
        while p[a]!=a:
            p[a]=p[p[a]]; a=p[a]
        return a
    def face(self,ps,col=None,normals=None,uvs=None):
        mat=col or self.col
        ps=[self.point(p) for p in ps]
        a,b,c=ps[:3]
        normal=unit(cross(sub(b,a),sub(c,a)))
        if length(normal)<.98: raise ValueError(f'zero area {ps}')
        s=len(self.ps)
        if uvs is None:
            if self.texture=='enamel':
                if len(ps)==4:uvs=[(0,0),(1,0),(1,1),(0,1)]
                else:uvs=[(.5+sin(ring(i,len(ps)))*.5,.5+cos(ring(i,len(ps)))*.5) for i in range(len(ps))]
            else:
                axes=sorted(range(3),key=lambda j:abs(normal[j]))
                u,v=sorted(axes[:2])
                uvs=[(p[u]/self.tile,-p[v]/self.tile) for p in ps]
        if self.texture=='enamel':
            k=inks[mat]; uvs=[(k%4*.25+.018+u*.214,k//4*.25+.018+v*.214) for u,v in uvs]
        for j,p in enumerate(ps):
            self.ps.append(p)
            self.ns.append(vprod(self.ori,normals[j]) if normals else normal)
            self.uv.append(uvs[j])
        for i in range(1,len(ps)-1):
            self.indices.extend((s,s+i,s+i+1))
    def box(self,p,size,col=None,rot=I):
        x,y,z=(v/2 for v in size)
        with self.at(p,rot):
            f=self.face
            f([(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)],col)
            f([(x,-y,-z),(-x,-y,-z),(-x,y,-z),(x,y,-z)],col)
            f([(-x,-y,-z),(-x,-y,z),(-x,y,z),(-x,y,-z)],col)
            f([(x,-y,z),(x,-y,-z),(x,y,-z),(x,y,z)],col)
            f([(-x,y,z),(x,y,z),(x,y,-z),(-x,y,-z)],col)
            f([(-x,-y,-z),(x,-y,-z),(x,-y,z),(-x,-y,z)],col)
    def loft(self,paths,col=None,smooth=False,caps=True,loop=False):
        """Rows in increasing Y, ring angle i from +X towards +Z."""
        n=len(paths[0]); nrows=len(paths)
        for j in range(nrows-1+int(loop)):
            h=(j+1)%nrows
            q,a=paths[j],paths[h]
            def side(c,i):return unit(cross(sub(a[i],q[i]),sub(c[(i+1)%n],c[i-1])))
            for i in range(n):
                b=(i+1)%n
                normals=None
                if smooth:normals=[side(q,i),side(a,i),side(a,b),side(q,b)]
                self.face([q[i],a[i],a[b],q[b]],col[j] if type(col) is list else col,normals)
        if not loop and caps:
            for row,ink in [(paths[0],col[0] if type(col) is list else col),(paths[-1][::-1],col[-1] if type(col) is list else col)]:
                mid=tuple(sum(a)/len(row) for a in zip(*row))
                for i in range(len(row)):self.face([mid,row[i-1],row[i]],ink)
    def lathe(self,p,profile,col=None,n=12,smooth=False,off=0,rot=I,loop=False,flute=None):
        with self.at(p,rot):
            paths=[]
            for j,row in enumerate(profile):
                y,r=row[:2]; rz=row[2] if len(row)>2 else r
                x,z=row[3:5] if len(row)>4 else (0,0)
                path=[]
                for i in range(n):
                    a=ring(i,n)+off
                    v=(x+r*cos(a),y,z+rz*sin(a))
                    if flute:v=flute(v,i,j,a)
                    path.append(v)
                paths.append(path)
            self.loft(paths,col,smooth,loop=loop)
    def rod(self,a,b,r,col=None,n=7,end=None,smooth=False):
        d=sub(b,a)
        self.lathe(a,[(0,r),(length(d),r if end==None else end)],col,n,smooth,rot=axis(d))
    def beam(self,a,b,w,col=None,depth=None):
        d=sub(b,a)
        self.box(mix(a,b,.5),(w,length(d),w if depth==None else depth),col,axis(d))
    def oval(self,p,r,col=None,n=10,m=6,rot=I,smooth=True):
        x,y,z=r if isinstance(r,tuple) else (r,r,r)
        q=[(PI*(i/(m-1)-.5))*.91 for i in range(m)]
        self.lathe(p,[(y*sin(a),x*cos(a),z*cos(a)) for a in q],col,n,smooth,rot=rot)
    def hoop(self,p,r,w,col=None,n=24,m=6,rot=I):
        self.lathe(p,[(sin(ring(i,m))*w,r+cos(ring(i,m))*w) for i in range(m)],col,n,True,rot=rot,loop=True)
    def profile(self,p,points,d,col=None,rot=I):
        """Convex prism in the XY plane. CCW points seen from +Z."""
        if sum(points[i-1][0]*v-points[i-1][1]*u for i,(u,v) in enumerate(points))<0:
            points=points[::-1]
        with self.at(p,rot):
            back=[(u,v,-d*.5) for u,v in points]; front=[(u,v,d*.5) for u,v in points]
            self.face(front,col)
            self.face(back[::-1],col)
            for i in range(len(points)):
                self.face([front[i-1],back[i-1],back[i],front[i]],col)
    def write(self,name):
        if self.count>20000:raise ValueError((name,self.count))
        # Count separated shells exactly as exported at f32.
        parents=self.parent={}
        ps=np.asarray(self.ps,dtype='<f4')
        keys=[v.tobytes() for v in ps+np.float32(0)]
        for k in keys:parents[k]=k
        for a,b,c in zip(*[iter(self.indices)]*3):
            u,v,t=[self._find(keys[i]) for i in (a,b,c)]
            if u!=v:parents[v]=u
            if u!=t:parents[t]=u
        parts=sum(1 for k,v in parents.items() if k==v)
        prefix=Path('art')/name
        prefix.with_suffix('.recipe').write_text(f'provider fixture\nprompt Original hand-built {name}\nseed 0\nscale 1\ntriangles {self.count}\nparts {parts}\n')
        dat=bytearray()
        g={'asset':{'version':'2.0'},'scene':0,'scenes':[{'nodes':[0]}],'nodes':[{'mesh':0}],
           'bufferViews':[],'accessors':[]}
        def put(arr,kind='VEC3',position=False):
            a=np.asarray(arr,dtype='<u4' if kind=='SCALAR' else '<f4')
            j=len(g['bufferViews'])
            g['bufferViews'].append(dict(buffer=0,byteOffset=len(dat),byteLength=a.nbytes))
            d=dict(bufferView=j,componentType=5125 if kind=='SCALAR' else 5126,count=len(a),type=kind)
            if position:d.update(min=a.min(axis=0).tolist(),max=a.max(axis=0).tolist())
            g['accessors'].append(d)
            dat.extend(a.tobytes())
            return j
        attrs={'POSITION':put(ps,position=True),'NORMAL':put(self.ns)}
        prim={'attributes':attrs,'indices':put(self.indices,'SCALAR')}
        if self.texture:
            attrs['TEXCOORD_0']=put(self.uv,'VEC2')
            prim['material']=0
            g['materials']=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),metallicRoughnessTexture=dict(index=1)),normalTexture=dict(index=2))]
            g['textures']=[dict(source=i) for i in range(3)]
            g['images']=[dict(uri=self.texture+s+'.png') for s in 'cfn']
        g['meshes']=[{'primitives':[prim]}]
        g['buffers']=[dict(byteLength=len(dat),uri=name+'.bin')]
        prefix.with_suffix('.bin').write_bytes(dat)
        prefix.with_suffix('.gltf').write_text(json.dumps(g,separators=(',',':')))
        if os.getenv('STATS'):print(name,self.count,parts)

def fmt(v):
    if type(v) in (tuple,list): return ' '.join(map(fmt,v))
    if type(v) is float:return f'{v:.7g}'
    return str(v)
class Scene:
    def __init__(self):
        self.lines=[]; self.ids={}; self.n=1000; self.initial={}
    def add(self,id,field,*v):
        key=str(id)+'.'+field
        assert key not in self.ids,key
        self.ids[key]=v
        self.lines.append(key+' '+fmt(v))
    def val(self,name,v=0):
        self.initial[name]=v
    def options(self,id,**k):
        for key,v in k.items():self.add(id,key,v)
    def body(self,id,p,model=None,yaw=0,rot=None,col=None,shape='ball .01',solid=False,**k):
        self.add(id,'body','static')
        self.add(id,'shape',shape)
        if not solid:self.add(id,'collision','off')
        self.add(id,'position',p)
        if model:self.add(id,'model','art/'+model+'.gltf')
        if yaw:rot=(0,sin(yaw/2),0,cos(yaw/2))
        if rot:self.add(id,'rotation',rot)
        if col:self.add(id,'colour',col)
        self.options(id,**k)
        return id
    def prop(self,p,model=None,**k):
        self.n+=1; return self.body(self.n,p,model,**k)
    def mount(self,id,parent,model,p=(0,0,0),**k):
        self.add(id,'mount',parent)
        self.add(id,'model','art/'+model+'.gltf')
        self.add(id,'position',p)
        self.options(id,**k)
    def save(self):
        for n,v in self.initial.items():self.add('value',n,v)
        Path('scene.world').write_text('\n'.join(self.lines)+'\nworld.complete\n')
