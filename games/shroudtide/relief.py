"""Write the triangle mesh and material subset accepted by Auteur.

A seam may have different texture coordinates and normals on the two
sides. Count connected pieces by the positions that survive the glTF
float conversion, independently of those seams.
"""
import base64
import json
from math import hypot, isfinite
from pathlib import Path
import struct
import zlib


def png(directory, name, width, height, rows):
    """Emit a single opaque RGB texture from a sequence of scan lines."""
    def block(tag, data):
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", zlib.crc32(tag+data))
    if not 0 < width <= 4096 or not 0 < height <= 4096:
        raise ValueError(f"{name} has invalid texture size {width} x {height}")
    pixels = bytearray()
    for i, raw in enumerate(rows):
        if i >= height or len(raw) != 3*width:
            raise ValueError(f"{name} has wrong size at row {i}")
        pixels.append(0)
        pixels.extend(raw)
    if len(pixels) != height*(1+3*width):
        raise ValueError(f"{name} has missing texture rows")
    header = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    data = b"\x89PNG\r\n\x1a\n" + block(b"IHDR", header)
    data += block(b"IDAT", zlib.compress(pixels, 6)) + block(b"IEND", b"")
    dest = Path(directory) / (name+".png")
    dest.parent.mkdir(exist_ok=True, parents=True)
    dest.write_bytes(data)


def unit(p):
    x,y,z = p
    size = hypot(x,y,z)
    if not isfinite(size) or size <= 0:
        raise ValueError(f"Bad normal {p}")
    return x/size,y/size,z/size


def face(a,b,c):
    x,y,z = b[0]-a[0], b[1]-a[1], b[2]-a[2]
    u,v,w = c[0]-a[0], c[1]-a[1], c[2]-a[2]
    return unit((y*w-z*v, z*u-x*w, x*v-y*u))


def components(points, indices):
    """Union coincident positions, then edges. UV splits stay connected."""
    parent = list(range(len(points)))
    def find(k):
        while parent[k] != k:
            parent[k] = parent[parent[k]]
            k = parent[k]
        return k
    first = {}
    for i, p in enumerate(points):
        parent[i] = first.setdefault(p, i)
    for i in range(0, len(indices), 3):
        a,b,c = indices[i:i+3]
        root = find(a)
        parent[find(b)] = root
        parent[find(c)] = root
    return sum(i == p for i,p in enumerate(parent))


class Surface:
    """One local material and a set of triangles with counterclockwise front faces."""

    def __init__(self, texture=None, normal=None, finish=None):
        if not texture and (normal or finish):
            raise ValueError("Supply the colour map with a normal or finish map")
        self.maps = texture,normal,finish
        self._indices = []
        self._lookup = {}

    @property
    def count(self):
        return len(self._indices)//3

    def tri(self, a, b, c, uv=None, normals=None, double=False):
        points = a,b,c
        flat = face(a,b,c)
        if normals is None:
            directions = (flat,)*3
        else:
            directions = tuple(unit(n) for n in normals)
        if not self.maps[0]:
            uv = ((),)*3
        elif uv is None:
            uv = ((0,1),(1,1),(1,0))
        for side in range(1+bool(double)):
            for i in ((0,1,2) if not side else (2,1,0)):
                n = directions[i]
                if side:
                    n = -n[0],-n[1],-n[2]
                key = tuple(points[i])+n+tuple(uv[i])
                idx = self._lookup.setdefault(key, len(self._lookup))
                self._indices.append(idx)

    def quad(self, a, b, c, d, uv=None, normals=None, double=False):
        points = a,b,c,d
        if uv is None:
            uv = ((0,1),(1,1),(1,0),(0,0))
        for ids in ((0,1,2),(0,2,3)):
            self.tri(*(points[i] for i in ids), tuple(uv[i] for i in ids),
                     None if normals is None else tuple(normals[i] for i in ids), double)

    def write(self, directory, name, description):
        if not 1 <= self.count <= 20000:
            raise ValueError(f"{name} has {self.count} triangles, expected 1 through 20000")
        if not description.strip() or len(description.splitlines()) != 1:
            raise ValueError(f"{name} needs a one-line description")
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        payload, views, accessors = bytearray(), [], []

        def append(data, size, kind, component, **extra):
            index = len(views)
            views.append(dict(buffer=0, byteLength=len(data), byteOffset=len(payload)))
            payload.extend(data)
            accessors.append(dict(bufferView=index, componentType=component, type=kind, count=size, **extra))
            return index

        n = len(self._lookup)
        points = b"".join(struct.pack("<3f", *v[:3]) for v in self._lookup)
        vertices = list(struct.iter_unpack("<3f",points))
        pieces = components(vertices, self._indices)
        limits = list(zip(*vertices))
        attrs = dict(POSITION=append(points,n,"VEC3",5126,min=list(map(min,limits)),max=list(map(max,limits))))
        attrs["NORMAL"] = append(b"".join(struct.pack("<3f",*v[3:6]) for v in self._lookup),n,"VEC3",5126)
        element = dict(attributes=attrs)
        root = dict(asset={"version":"2.0"}, nodes=[{"mesh":0}], scenes=[{"nodes":[0]}],
                    scene=0, meshes=[dict(primitives=[element])], bufferViews=views, accessors=accessors)
        colour, normal, finish = self.maps
        if colour:
            attrs["TEXCOORD_0"] = append(b"".join(struct.pack("<2f",*v[6:]) for v in self._lookup),n,"VEC2",5126)
            if not normal:
                normal = "neutral_normal"
                png(directory,normal,1,1,[bytes((128,128,255))])
            if not finish:
                finish = "neutral_finish"
                png(directory,finish,1,1,[bytes((0,183,0))])
            root["images"] = [{"uri":s+".png"} for s in (colour,normal,finish)]
            root["textures"] = [{"source":i} for i in range(3)]
            pbr = dict(baseColorTexture={"index":0},metallicRoughnessTexture={"index":2})
            root["materials"] = [dict(pbrMetallicRoughness=pbr,normalTexture={"index":1})]
            element["material"] = 0
        count = len(self._indices)
        element["indices"] = append(struct.pack(f"<{count}H", *self._indices),count,"SCALAR",5123)
        encoded = base64.b64encode(payload).decode("ascii")
        root["buffers"] = [dict(byteLength=len(payload),uri="data:application/octet-stream;base64,"+encoded)]
        (directory/(name+".gltf")).write_text(json.dumps(root,separators=(",",":"),allow_nan=False))
        recipe = (f"provider fixture\nprompt {description}\nseed 0\nscale 1\n"
                  f"triangles {self.count}\nparts {pieces}\ncost 0\n")
        (directory/(name+".recipe")).write_text(recipe)
        return pieces
