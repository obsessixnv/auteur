"""Small glTF writer and a local coordinate system for the tarn diorama."""
import base64
import json
import math
from pathlib import Path
import struct

ROOT = Path(__file__).resolve().parent
MODELS = ROOT / "models"
MODELS.mkdir(exist_ok=True)
SEED = 51013


def add(a, b):
    return tuple(x+y for x, y in zip(a, b))


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def mul(a, k):
    return tuple(x*k for x in a)


def mix(a, b, t):
    return add(a, mul(sub(b, a), t))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def norm(a):
    return mul(a, 1/math.hypot(*a))


def xyz(angle, axis):
    return (*mul(axis, math.sin(angle/2)), math.cos(angle/2))


def turn_y(angle):
    return xyz(angle, (0, 1, 0))


def turn_z(angle):
    return xyz(angle, (0, 0, 1))


def turn_x(angle):
    return xyz(angle, (1, 0, 0))


def product(p, q):
    return (*add(cross(p[:3], q[:3]), add(mul(p[:3], q[3]), mul(q[:3], p[3]))),
            p[3]*q[3]-sum(a*b for a, b in zip(p[:3], q[:3])))


def rotate(q, v):
    return add(v, mul(cross(q[:3], add(cross(q[:3], v), mul(v, q[3]))), 2))


def RGB(hexcode):
    return tuple(bytes.fromhex(hexcode))


def vec(values):
    return " ".join(f"{n:.8g}" for n in values)


class Mesh:
    """One connected triangle surface, with hard seams where faces meet."""
    def __init__(self):
        self.positions = []
        self.normals = []
        self.uv = []
        self.indices = []

    def face(self, points, uv=None, n=None):
        a, b, c = points[:3]
        normal = n or norm(cross(sub(b, a), sub(c, a)))
        k = len(self.positions)
        self.positions.extend(points)
        self.normals.extend([normal]*len(points))
        self.uv.extend(uv or [(0, 1), (1, 1), (1, 0), (0, 0)][:len(points)])
        for i in range(2, len(points)):
            self.indices.extend((k, k+i-1, k+i))

    def wash(self, points, hue, light, **kw):
        # The wash map has a dark-to-light ramp for each pigment.
        u = (hue+.5)/16
        uv = [(u+du/44, max(.01, min(.99, t))) for du, t in
            zip((-1, 1, 1, -1), light if isinstance(light, tuple) else
                (light-.02, light-.02, light+.02, light+.02))]
        self.face(points, uv[:len(points)], **kw)

    def save(self, name, finish=None):
        count = len(self.indices)//3
        assert 0 < count <= 20000, (name, count)
        assert len(self.uv) == len(self.positions) < 65536
        assert all(max(v)-min(v) <= 100 for v in zip(*self.positions))
        payload = bytearray()
        accessors = []
        views = []
        def data(values, fmt, tag):
            offset = len(payload)
            for value in values:
                payload.extend(struct.pack("<"+fmt, *value))
            views.append(dict(buffer=0, byteOffset=offset, byteLength=len(payload)-offset))
            accessors.append(dict(bufferView=len(views)-1, type=tag, count=len(values),
                                  componentType=5123 if fmt == "H" else 5126))
            return len(views)-1
        attrs = dict(POSITION=data(self.positions, "3f", "VEC3"), NORMAL=data(self.normals, "3f", "VEC3"))
        accessors[0].update(min=list(map(min, zip(*self.positions))), max=list(map(max, zip(*self.positions))))
        primitive = dict(attributes=attrs)
        out = dict(asset=dict(version="2.0"), nodes=[dict(mesh=0)], scenes=[dict(nodes=[0])], scene=0,
                 meshes=[dict(primitives=[primitive])], bufferViews=views, accessors=accessors)
        if finish:
            attrs["TEXCOORD_0"] = data(self.uv, "2f", "VEC2")
            primitive["material"] = 0
            out.update(textures=[dict(source=i) for i in range(3)],
                       images=[dict(uri=finish+k+".png") for k in ("", "-relief", "-finish")],
                       materials=[dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                                       metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1))])
        primitive["indices"] = data([(x,) for x in self.indices], "H", "SCALAR")
        uri = "data:application/octet-stream;base64,"+base64.b64encode(payload).decode()
        out["buffers"] = [dict(byteLength=len(payload), uri=uri)]
        (MODELS/(name+".gltf")).write_text(json.dumps(out, separators=(",", ":"))+"\n")
        (MODELS/(name+".recipe")).write_text(f"provider fixture\nprompt Last post at the tarn {name}\nseed {SEED}\nscale 1\ncost 0\n")
        return name

    def plank(self, size, scale):
        # Unwrap with the grain along the longest side of each face.
        for axis in range(3):
            i, j = (axis+1)%3, (axis+2)%3
            for sign in (-1, 1):
                points = []
                uv = []
                for u, v in ((-1, -1), (1, -1), (1, 1), (-1, 1)):
                    p = [0]*3
                    p[axis] = sign*size[axis]/2
                    p[i] = u*size[i]/2
                    p[j] = sign*v*size[j]/2
                    points.append(tuple(p))
                    s, t = (i, j) if size[i] >= size[j] else (j, i)
                    uv.append((p[s]/scale[0]+.5, p[t]/scale[1]+.5))
                self.face(points, uv)
        return self

IDENTITY = (0, 0, 0, 1)
ORIGIN = (0, 0, 0)
world = ["# Last post at the tarn. Generated by build.py. Distances in metres.", "world.gravity 0 -9.81 0"]
board_models = {}
bodies = []

class Frame:
    def __init__(self, point=ORIGIN, rotation=IDENTITY):
        self.p = point
        self.q = rotation

    def at(self, v):
        return add(self.p, rotate(self.q, v))

    def child(self, p, q=IDENTITY):
        return Frame(self.at(p), product(self.q, q))

    def body(self, p, size, color=None, q=IDENTITY, model=None, rough=None):
        bodies.append(model)
        i = len(bodies)
        r = product(self.q, q)
        line = [f"{i}.body static", f"{i}.shape box {vec(size)}", f"{i}.position {vec(self.at(p))}"]
        if model:
            line.append(f"{i}.model models/{model}.gltf")
        if color:
            tint = RGB(color) if isinstance(color, str) else color
            line.append(f"{i}.colour {vec(mul(tint, 1/255))}")
        if rough is not None:
            line.append(f"{i}.roughness {rough}")
        if r != IDENTITY:
            line.append(f"{i}.rotation {vec(r)}")
        world.extend(["", *line])
        return i

    def timber(self, p, size, color=None, q=IDENTITY, finish="wood"):
        key = finish, size
        if key not in board_models:
            name = finish+str(len(board_models)+1)
            scale = {"wood":(2.45, .78), "worn":(3, 1.02), "tile":(2.4, 1.8), "rock":(2.5, 1.6), "glass":(1.0, 1.2)}[finish]
            board_models[key] = Mesh().plank(size, scale).save(name, finish)
        return self.body(p, size, color, q, board_models[key])

    def beam(self, a, b, width, color, depth=None):
        v = sub(b, a)
        direction = norm(v)
        q = norm((*cross((1, 0, 0), direction), 1+direction[0]))
        self.body(mix(a, b, .5), (math.hypot(*v), width, depth or width), color, q)
