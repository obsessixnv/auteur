"""Small offline glTF and surface writer. Geometry is authored in millimetres."""
from math import cos, sin, tau, sqrt, hypot, floor
from pathlib import Path
from struct import pack
import json
import random
import zlib

ROOT = Path(__file__).resolve().parent
WORLD = ["# First ascent. Run python3 make.py to rebuild this still life.", "world.gravity 0 -9.81 0"]
SEED = 1962
rng = random.Random(SEED)
noise_table = [rng.uniform(-1, 1) for _ in range(65536)]


def noise(x, y):
    i, j = floor(x), floor(y)
    u, v = x - i, y - j
    u, v = u*u*(3-2*u), v*v*(3-2*v)
    a = (i+j*257) & 65535
    b = (a+257) & 65535
    f = noise_table
    return ((1-u)*f[a]+u*f[(a+1) & 65535])*(1-v)+v*((1-u)*f[b]+u*f[(b+1) & 65535])


def sat(x):
    return min(1., max(0., x))


def mix(x, y, t):
    return x+(y-x)*t


def blend(a, b, t):
    return tuple(mix(i, j, t) for i, j in zip(a, b))


def tint(c, gain):
    return tuple(i*gain for i in c)


def sub(a, b):
    return tuple(i-j for i, j in zip(a, b))


def cross(a, b):
    x, y, z = a
    i, j, k = b
    return y*k-z*j, z*i-x*k, x*j-y*i


def unit(a):
    s = hypot(*a)
    return tuple(t/s for t in a)


def octet(x):
    return 0 if x < 0 else 255 if x > 255 else int(x+.5)


def png(path, width, height, rows):
    def chunk(name, data):
        return pack('>I', len(data))+name+data+pack('>I', zlib.crc32(name+data))
    data = b''.join(b'\0'+bytes(line) for line in rows)
    assert len(data) == (3*width+1)*height
    path.write_bytes(b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR', pack('>IIBBBBB',width,height,8,2,0,0,0))+
                     chunk(b'IDAT', zlib.compress(data, 9))+chunk(b'IEND', b''))


def surface(name, w, h, sample):
    """Sample pigment, green roughness, blue metalness and the normal in tangent space."""
    print(name, w, h, flush=True)
    maps = [[], [], []]
    for j in range(h):
        c, r, n = bytearray(), bytearray(), bytearray()
        for i in range(w):
            rgb, rough, metal, nx, ny = sample(i, j, (i+.5)/w, (j+.5)/h)
            c.extend(octet(x) for x in rgb)
            r.extend((0,octet(rough),octet(metal)))
            n.extend((octet(128+nx),octet(128+ny),octet(128+sqrt(max(0,127**2-nx*nx-ny*ny)))))
        for arr, line in zip(maps, (c, r, n)):
            arr.append(line)
    for channel, rows in zip(("colour","finish","normal"), maps):
        png(ROOT/f"{name}-{channel}.png", w, h, rows)


def camera():
    WORLD.extend(["", "90.view 29", "90.position -0.052 0.247 0.219",
                  "90.target 0 0.009 0", "world.complete"])
    (ROOT/"show.world").write_text("\n".join(WORLD)+"\n")


def body(num, pos, shape, model=None, colour=None, rough=.42):
    def fmt(a):
        return " ".join(f"{x:.8g}" for x in a)
    WORLD.extend(["", f"{num}.body static",f"{num}.shape {shape}",f"{num}.position {fmt(tint(pos,.001))}"])
    if model:
        WORLD.append(f"{num}.model {model}.gltf")
    if colour:
        WORLD.extend([f"{num}.colour {fmt(tint(colour,1/255))}",f"{num}.roughness {rough}"])


class Mesh:
    def __init__(self):
        self.p, self.norm, self.uv, self.tris = [], [], [], []

    def grid(self, nx, ny, sample, invert=False, loop=False):
        """Surface normals follow dV cross dU. Duplicate the first column at seams."""
        p0 = len(self.p)
        for j in range(ny+1):
            for i in range(nx+1):
                p, uv = sample(i, j, i/nx, j/ny)
                self.p.append(p)
                self.uv.append(uv)
        def point(i, j):
            return self.p[p0+j*(nx+1)+i]
        for j in range(ny+1):
            for i in range(nx+1):
                dp = sub(point((i+1)%nx if loop else min(i+1,nx),j),
                         point((i-1)%nx if loop else max(i-1,0),j))
                dq = sub(point(i,min(j+1,ny)),point(i,max(j-1,0)))
                self.norm.append(unit(cross(dp,dq) if invert else cross(dq,dp)))
                if i < nx and j < ny:
                    a = p0+j*(nx+1)+i
                    b = a+nx+1
                    self.tris.extend((a,a+1,b,b,a+1,b+1) if invert else (a,b,a+1,b,b+1,a+1))

    def lathe(self, section, steps=96, warp=None, phase=0):
        """Section runs from the foot up the outside and back down the inside."""
        def spin(i,j,u,v):
            r,y,k = section[j]
            a = tau*(i % steps)/steps+phase
            xyz = r*sin(a), y, -r*cos(a)
            if warp:
                xyz = warp(*xyz)
            return xyz, (u,k)
        self.grid(steps, len(section)-1, spin, loop=True)

    def save(self, num, name, pos, material, prompt):
        print(name,len(self.tris)//3,"triangles")
        centre = [(min(axis)+max(axis))*.5 for axis in zip(*self.p)]
        pos = [x+y for x,y in zip(pos,centre)]
        coords = [tint(sub(p,centre),.001) for p in self.p]
        data = bytearray()
        views, accessors = [], []
        for field, elements, fmt in (("VEC3",coords,"3f"),("VEC3",self.norm,"3f"),
                                     ("VEC2",self.uv,"2f"),("SCALAR",[(k,) for k in self.tris],"H")):
            start = len(data)
            for x in elements:
                data.extend(pack("<"+fmt, *x))
            accessors.append(dict(bufferView=len(views), componentType=5123 if fmt=="H" else 5126,
                                  count=len(elements),type=field))
            views.append(dict(buffer=0,byteOffset=start,byteLength=len(data)-start))
        accessors[0].update(min=list(map(min,zip(*coords))),max=list(map(max,zip(*coords))))
        gltf = dict(asset=dict(version="2.0"),scene=0,scenes=[dict(nodes=[0])],nodes=[dict(mesh=0)],
                    meshes=[dict(primitives=[dict(attributes=dict(POSITION=0,NORMAL=1,TEXCOORD_0=2),
                                                  indices=3,material=0)])],
                    accessors=accessors, bufferViews=views, buffers=[dict(uri=f"{name}.bin",byteLength=len(data))],
                    materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                                                        metallicRoughnessTexture=dict(index=1)),
                                    normalTexture=dict(index=2))],
                    images=[dict(uri=f"{material}-{key}.png") for key in ("colour","finish","normal")],
                    textures=[dict(source=i) for i in range(3)])
        (ROOT/f"{name}.bin").write_bytes(data)
        (ROOT/f"{name}.gltf").write_text(json.dumps(gltf,indent=2)+"\n")
        (ROOT/f"{name}.recipe").write_text(
            f"provider fixture\nprompt {prompt}\nseed {SEED}\nscale 1\ntriangles {len(self.tris)//3}\ncost 0\n")
        # The collision box shares the centre of the visual bounds.
        w, h, d = [max(x)-min(x) for x in zip(*coords)]
        body(num,pos,"box "+" ".join(f"{max(.0002,x):.7g}" for x in (w,h,d)),model=name)
