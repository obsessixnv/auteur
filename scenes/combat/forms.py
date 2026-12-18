"""Small surface modeller for the reference suits. Metres, +Y up, -Z forward.

The cloth is a continuous skin. Rigid items carry one weight or attach to a
separate pivot. Nothing in this generator runs during the simulation.
"""
from base64 import b64encode
import json
from math import cos, sin, sqrt, pi, tau, copysign
from struct import Struct

# A material occupies one square of the 4 by 4 tailoring atlas.
STEEL, DARK, BRASS, BRIGHT, VELVET, BLUE, COAT, LINEN, HIDE, BELT, CORD, MAIL, \
    BLACK, SILVER, GILT, LACQUER = range(16)
X, Y, Z = (1., 0., 0.), (0., 1., 0.), (0., 0., 1.)
ORIGIN, IDENTITY = (0., 0., 0.), (X, Y, Z)


def add(a,b):
    return (a[0]+b[0], a[1]+b[1], a[2]+b[2])


def sub(a,b):
    return (a[0]-b[0], a[1]-b[1], a[2]-b[2])


def scale(a,f):
    return (a[0]*f, a[1]*f, a[2]*f)


def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1], a[2]*b[0]-a[0]*b[2], a[0]*b[1]-a[1]*b[0])


def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]


def unit(a):
    n = sqrt(dot(a,a))
    if n < 1e-14:
        raise ValueError(f"No direction for {a}")
    return scale(a,1/n)


def frame(v, right=X):
    y = unit(v)
    if abs(dot(y,right)) > .998:
        right = Z if abs(y[2]) < .8 else Y
    z = unit(cross(right,y))
    return cross(y,z),y,z


def around_x(a):
    return X,(0,cos(a),sin(a)),(0,-sin(a),cos(a))


def around_y(a):
    return (cos(a),0,-sin(a)),Y,(sin(a),0,cos(a))


def around_z(a):
    return (cos(a),sin(a),0),(-sin(a),cos(a),0),Z


def rotate(basis,v):
    x,y,z = basis
    return (x[0]*v[0]+y[0]*v[1]+z[0]*v[2], x[1]*v[0]+y[1]*v[1]+z[1]*v[2],
            x[2]*v[0]+y[2]*v[1]+z[2]*v[2])


def compose(a,b):
    return tuple(rotate(a,v) for v in b)


def posed(origin,basis,p):
    return add(origin,rotate(basis,p))


def lin(n):
    return [k/(n-1) for k in range(n)]


def spow(x,power):
    return copysign(abs(x)**power,x)


def mix(a,b,x):
    return a+(b-a)*x


def smooth(x):
    t = min(1,max(0,x))
    return t*t*(3-2*t)


def texel(mat,u,v):
    if isinstance(mat,tuple):
        mat,x,y,w,h = mat
        u,v = x+w*u,y+h*v
    return ((mat%4+.03+.94*u)*.25,(mat//4+.03+.94*v)*.25)


def band(mat,top=.49,h=.085):
    return mat,0,top,1,h


def parts(positions,triangles):
    """Count components after float32 welding, including UV and normal seams."""
    pack = Struct("<fff")
    unique,ids = {},[]
    for p in positions:
        key = pack.unpack(pack.pack(*p))
        ids.append(unique.setdefault(key,len(unique)))
    labels = list(range(len(unique)))
    def root(k):
        while labels[k]!=k:
            labels[k] = labels[labels[k]]
            k = labels[k]
        return k
    for a,b,c in triangles:
        r = root(ids[a])
        labels[root(ids[b])] = r
        labels[root(ids[c])] = r
    return len({root(k) for k in labels})


class Mesh:
    def __init__(self,centres=(),bones=()):
        self.centres = centres
        self.bones = list(bones)
        self.point,self.normal,self.uv = [],[],[]
        self.joints,self.weights,self.tri = [],[],[]
        self.at(self.bones[0] if self.bones else 0)

    def at(self,slot=0,offset=ORIGIN,basis=IDENTITY):
        self.slot = slot
        self.origin = add(self.centres[slot],offset) if self.bones else offset
        self.basis = basis
        self.fit(1,1,1)
        return self

    def fit(self,x,y,z):
        """Tailor the current panel without moving a joint or scaling a bone."""
        self.factors = x,y,z
        return self

    def append(self,p,n,uv,skin):
        x,y,z = self.factors
        p = posed(self.origin,self.basis,(x*p[0],y*p[1],z*p[2]))
        n = unit((n[0]/x,n[1]/y,n[2]/z))
        self.point.append(p)
        self.normal.append(rotate(self.basis,n))
        self.uv.append(uv)
        if self.bones:
            if skin is None:
                self.joints.append((self.bones.index(self.slot),0,0,0))
                self.weights.append((1.,0.,0.,0.))
            else:
                pairs = skin(p)
                js = [self.bones.index(k) for k,val in pairs]
                ws = [val for k,val in pairs]
                self.joints.append(tuple(js+[0]*(4-len(js))))
                self.weights.append(tuple(ws+[0.]*(4-len(ws))))

    def surface(self,mat,rows,*,skin=None,closed=False,loop=False,reverse=False,
                u=None,v=None):
        """Front normal is the column tangent crossed with the row tangent."""
        h,w = len(rows),len(rows[0])
        base = len(self.point)
        if closed:
            for row in rows:
                row[-1] = row[0]
        if loop:
            rows[-1] = rows[0]
        u = lin(w) if u is None else u
        v = lin(h) if v is None else v
        def tangent(p,a,b):
            if a is None: return unit(sub(b,p))
            if b is None: return unit(sub(p,a))
            return add(unit(sub(p,a)),unit(sub(b,p)))
        for j,row in enumerate(rows):
            prev = rows[j-1] if j else (rows[h-2] if loop else None)
            after = rows[j+1] if j<h-1 else (rows[1] if loop else None)
            for i,p in enumerate(row):
                left = row[i-1] if i else (row[w-2] if closed else None)
                right = row[i+1] if i<w-1 else (row[1] if closed else None)
                dx = tangent(p,left,right)
                dy = tangent(p,prev[i] if prev else None,after[i] if after else None)
                n = unit(cross(dy,dx) if reverse else cross(dx,dy))
                self.append(p,n,texel(mat,u[i],1-v[j]),skin)
                if i and j:
                    d = base+j*w+i
                    a,b,c = d-w-1,d-w,d-1
                    self.tri.extend(((a,d,b),(a,c,d)) if reverse else ((a,b,d),(a,d,c)))

    def cap(self,mat,rim,skin,up):
        n = len(rim)-1
        center = tuple(sum(col)/n for col in zip(*rim[:-1]))
        normal = ORIGIN
        for a,b in zip(rim,rim[1:]):
            normal = add(normal,cross(sub(a,center),sub(b,center)))
        normal = unit(normal if up else scale(normal,-1))
        base = len(self.point)
        self.append(center,normal,texel(mat,.5,.5),skin)
        for i,p in enumerate(rim[:-1]):
            a = tau*i/n
            self.append(p,normal,texel(mat,.5+.48*sin(a),.5+.48*cos(a)),skin)
            left,right = base+1+i,base+1+(i+1)%n
            self.tri.append((base,left,right) if up else (base,right,left))

    def lathe(self,mat,profile,sides=16,center=ORIGIN,basis=IDENTITY,*,
              skin=None,cap=True,power=1,shape=None,angle=0,arc=tau,reverse=False):
        """Profile from base to crown, (height, half width, depth, x, z)."""
        rows = []
        for j,section in enumerate(profile):
            y,width,*extra = section
            depth = extra[0] if extra else width
            x0,z0 = extra[1:3] if len(extra)>1 else (0,0)
            row = []
            for t in lin(sides+1):
                a = angle+t*arc
                p = (x0+width*spow(sin(a),power),y,z0+depth*spow(cos(a),power))
                if shape: p = shape(p,a,j)
                row.append(posed(center,basis,p))
            rows.append(row)
        s = [0.]
        for row,prev in zip(rows[1:],rows):
            s.append(s[-1]+sum(sqrt(dot(sub(a,b),sub(a,b))) for a,b in zip(row,prev)))
        self.surface(mat,rows,skin=skin,closed=arc==tau,reverse=reverse,v=[d/s[-1] for d in s])
        if cap and arc==tau:
            if cap!="top": self.cap(mat,rows[0],skin,reverse)
            if cap!="base": self.cap(mat,rows[-1],skin,not reverse)

    def oval(self,mat,center,radii,sides=12,lat=7,basis=IDENTITY,skin=None):
        x,y,z = radii
        self.lathe(mat,[(y*sin(a),x*cos(a),z*cos(a))
                        for a in (2.91*t-1.455 for t in lin(lat))],
                   sides,center,basis,skin=skin)

    def rim(self,mat,center,radius,wire,sides=16,rows=6,basis=IDENTITY,skin=None):
        x,z = radius if isinstance(radius,tuple) else (radius,radius)
        angles = [tau*t for t in lin(sides+1)]
        profile = [(wire*sin(t*tau),wire*cos(t*tau)) for t in lin(rows+1)]
        self.surface(mat,[[posed(center,basis,((x+r)*sin(a),y,(z+r)*cos(a)))
                           for a in angles] for y,r in profile],closed=True,loop=True,skin=skin)

    def tube(self,mat,path,radius,sides=7,*,skin=None,right=X,loop=False,cap=False):
        rows = []
        along = [unit(sub(b,a)) for a,b in zip(path,path[1:])]
        for j,p in enumerate(path):
            before = along[j-1] if j or loop else along[0]
            after = along[j] if j<len(along) else along[0] if loop else along[-1]
            basis = frame(add(before,after),right)
            right = basis[0]
            r = radius[j] if isinstance(radius,(list,tuple)) else radius
            rows.append([posed(p,basis,(r*sin(a*tau),0,r*cos(a*tau))) for a in lin(sides+1)])
        self.surface(mat,rows,skin=skin,closed=True,loop=loop)
        if cap and not loop:
            self.cap(mat,rows[0],skin,False)
            self.cap(mat,rows[-1],skin,True)

    def plate(self,mat,center,size,basis=IDENTITY,bevel=.004):
        x,y,z = scale(size,.5)
        b = min(bevel,x*.68,y*.68,z*.68)
        path = [(-x+b,z),(x-b,z),(x,z-b),(x,-z+b),(x-b,-z),(-x+b,-z),
                (-x,-z+b),(-x,z-b),(-x+b,z)]
        rows = [[posed(center,basis,(i*(1-r/x),h,j*(1-r/z))) for i,j in path]
                for h,r in [(-y,b),(-y+b,0),(y-b,0),(y,b)]]
        self.surface(mat,rows,closed=True)
        for j in (0,-1):
            self.cap(mat,rows[j],None,j==-1)

    def write(self,folder,name,prompt,size=1.,occlusion=True):
        if not 0 < len(self.tri) <= 20000:
            raise ValueError(f"Mesh {name} has {len(self.tri)} triangles")
        views,access,data = [],[],bytearray()
        def pack(values,kind,component=5126):
            while len(data)%4: data.append(0)
            offset = len(data)
            row = Struct("<"+{5126:"f",5123:"H",5125:"I"}[component]*len(values[0]))
            for value in values: data.extend(row.pack(*value))
            views.append(dict(buffer=0,byteOffset=offset,byteLength=len(data)-offset))
            access.append(dict(bufferView=len(views)-1,componentType=component,type=kind,
                               count=len(values)))
            return len(access)-1
        attrs = dict(POSITION=pack(self.point,"VEC3"), NORMAL=pack(self.normal,"VEC3"),
                     TEXCOORD_0=pack(self.uv,"VEC2"))
        access[0].update(min=list(map(min,zip(*self.point))), max=list(map(max,zip(*self.point))))
        index = pack([(i,) for tri in self.tri for i in tri],"SCALAR",
                     5123 if len(self.point)<65535 else 5125)
        material = dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                        metallicRoughnessTexture=dict(index=2)),normalTexture=dict(index=1))
        if occlusion: material["occlusionTexture"] = dict(index=2)
        doc = dict(asset=dict(version="2.0"),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],
                   meshes=[dict(primitives=[dict(material=0,attributes=attrs,indices=index)])],
                   materials=[material],textures=[dict(source=i) for i in range(3)],
                   images=[dict(uri=base+".png") for base in ("dye","tooling","orm")],
                   bufferViews=views,accessors=access)
        if self.bones:
            attrs.update(JOINTS_0=pack(self.joints,"VEC4",5123), WEIGHTS_0=pack(self.weights,"VEC4"))
            centres = [self.centres[k] for k in self.bones]
            inverse = [(1,0,0,0, 0,1,0,0, 0,0,1,0, -x,-y,-z,1) for x,y,z in centres]
            count = len(centres)
            doc["skins"] = [dict(skeleton=0,joints=list(range(count)),
                                 inverseBindMatrices=pack(inverse,"MAT4"))]
            doc["nodes"] = [dict(translation=centres[0],children=list(range(1,count)))]
            doc["nodes"].extend(dict(translation=sub(p,centres[0])) for p in centres[1:])
            doc["nodes"].append(dict(mesh=0,skin=0))
            doc["scenes"][0]["nodes"].append(count)
        doc["buffers"] = [dict(byteLength=len(data),
                            uri="data:application/octet-stream;base64,"+b64encode(data).decode())]
        (folder/(name+".gltf")).write_text(json.dumps(doc,separators=(",",":"))+"\n")
        count = parts(self.point,self.tri)
        (folder/(name+".recipe")).write_text(f"provider fixture\nprompt {prompt}\nseed 2403\n"
            f"scale {size:.9f}\nparts {count}\ntriangles {len(self.tri)}\ncost 0\n")
        return len(self.tri)
