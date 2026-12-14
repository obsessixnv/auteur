"""An indexed cloth surface and portable glTF rig for Mara."""
from base64 import b64encode
from collections import Counter, defaultdict
from json import dumps
from math import hypot
from struct import pack


# The joints are at pivots. Tips describe the end of each extremity.
BONES = [
    ("Chest", 2, (0, .080, 0)),
    ("Head", 0, (0, .430, 0)),
    ("Hips", None, (0, .985, 0)),
    ("LeftUpperLeg", 2, (-.108, -.085, 0)),
    ("LeftLowerLeg", 3, (0, -.410, 0)),
    ("LeftFoot", 4, (0, -.400, 0)),
    ("LeftUpperArm", 0, (-.327, .359, 0)),
    ("LeftLowerArm", 6, (0, -.320, 0)),
    ("RightUpperLeg", 2, (.108, -.085, 0)),
    ("RightLowerLeg", 8, (0, -.410, 0)),
    ("RightFoot", 9, (0, -.400, 0)),
    ("RightUpperArm", 0, (.327, .359, 0)),
    ("RightLowerArm", 11, (0, -.320, 0)),
    ("Crown", 1, (0, .310, 0)),
    ("LeftSole", 5, (0, -.090, 0)),
    ("LeftHand", 7, (0, -.340, 0)),
    ("RightSole", 10, (0, -.090, 0)),
    ("RightHand", 12, (0, -.340, 0)),
]
SLOTS = list(range(13))


def origin(i):
    _, parent, t = BONES[i]
    if parent is None:
        return t
    return tuple(round(a+b, 6) for a, b in zip(origin(parent), t))


def nodes():
    result = []
    for i, (name, _, t) in enumerate(BONES):
        node = dict(name=name, translation=t)
        children = [j for j, (_, parent, _) in enumerate(BONES) if parent == i]
        if children:
            node['children'] = children
        result.append(node)
    return result + [dict(mesh=0, skin=0, name="Mara")]


def inverse(i):
    x, y, z = origin(i)
    return (1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0, -x, -y, -z, 1)


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


def cross(a, b):
    x, y, z = a
    u, v, w = b
    return y*w-z*v, z*u-x*w, x*v-y*u


def unit(a):
    s = hypot(*a)
    assert s > 1e-10
    return tuple(x/s for x in a)


class Cloth:
    """Split normals and UVs only after checking a closed weighted surface."""

    def __init__(self):
        self.points = []
        self.blends = []
        self.faces = []

    def stitch(self, p, blend):
        i = len(self.points)
        self.points.append(tuple(round(value, 7) for value in p))
        a, b, t = (blend, 0, 0.) if isinstance(blend, int) else blend
        assert a in SLOTS and b in SLOTS and 0 <= t < 1
        self.blends.append(((a, b, 0, 0), (1-t, t, 0., 0.)))
        return i

    def patch(self, ids, uv):
        assert len(ids) == len(uv)
        for k in range(1, len(ids)-1):
            order = 0, k, k+1
            self.faces.append((tuple(ids[i] for i in order), tuple(uv[i] for i in order)))

    def vertex_data(self):
        edges = Counter()
        adjacent = defaultdict(list)
        normals = []
        volume = 0.
        assert len(set(self.points)) == len(self.points)
        for face, uv in self.faces:
            a, b, c = [self.points[i] for i in face]
            volume += dot(a, cross(b, c)) / 6
            normal = unit(cross(sub(b, a), sub(c, a)))
            normals.append(normal)
            (u, v), (s, t) = sub(uv[1], uv[0]), sub(uv[2], uv[0])
            assert abs(u*t-v*s) > 1e-12
            for i, j in zip(face, face[1:] + face[:1]):
                edges[i, j] += 1
                adjacent[i].append(normal)
        assert all(n == edges[b, a] == 1 for (a, b), n in edges.items())
        assert len(adjacent) == len(self.points) and volume > 0
        assert len(adjacent)-len(edges)//2+len(self.faces) == 2

        table, indices = {}, []
        for (face, uv), normal in zip(self.faces, normals):
            for i, texel in zip(face, uv):
                # Smooth the knit and cheeks without rounding off the soles,
                # pack lid and binding. Split a corner on a sharp crease.
                near = [n for n in adjacent[i] if dot(n, normal) > .71]
                n = unit(tuple(map(sum, zip(*near))))
                vert = self.points[i], n, texel, *self.blends[i]
                indices.append((table.setdefault(vert, len(table)),))
        print(len(self.faces), "triangles,", len(adjacent), "welded vertices,",
              len(table), "split vertices,", round(1000*volume, 2), "litres")
        return list(zip(*table)), indices

    def export(self, out):
        attrs, indices = self.vertex_data()
        buffers, accessors, bin_data = [], [], bytearray()

        def accessor(data, layout, kind):
            while len(bin_data) % 4:
                bin_data.append(0)
            offset = len(bin_data)
            for record in data:
                bin_data.extend(pack("<"+layout, *record))
            buffers.append(dict(buffer=0, byteOffset=offset, byteLength=len(bin_data)-offset))
            accessors.append(dict(bufferView=len(buffers)-1, count=len(data), type=kind,
                                  componentType=5123 if layout.endswith("H") else 5126))
            return len(accessors)-1

        attributes = dict(POSITION=accessor(attrs[0], "3f", "VEC3"),
                          NORMAL=accessor(attrs[1], "3f", "VEC3"),
                          TEXCOORD_0=accessor(attrs[2], "2f", "VEC2"),
                          JOINTS_0=accessor(attrs[3], "4H", "VEC4"),
                          WEIGHTS_0=accessor(attrs[4], "4f", "VEC4"))
        accessors[0].update(min=list(map(min, zip(*self.points))), max=list(map(max, zip(*self.points))))
        primitive = dict(attributes=attributes, indices=accessor(indices, "H", "SCALAR"), material=0)
        bind = accessor([inverse(i) for i in SLOTS], "16f", "MAT4")
        material = dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                        metallicRoughnessTexture=dict(index=2)), normalTexture=dict(index=1))
        uri = "data:application/octet-stream;base64,"+b64encode(bin_data).decode()
        gltf = dict(asset=dict(version="2.0", extras=dict(auteurTint="roughness.r")),
                    nodes=nodes(), scenes=[dict(nodes=[2, 18])], scene=0,
                    skins=[dict(skeleton=2, joints=SLOTS, inverseBindMatrices=bind)],
                    meshes=[dict(primitives=[primitive])], bufferViews=buffers, accessors=accessors,
                    textures=[dict(source=i) for i in range(3)],
                    images=[dict(uri="mara"+tag+".png") for tag in ("", "-relief", "-finish")],
                    materials=[material], buffers=[dict(byteLength=len(bin_data), uri=uri)])
        (out/"mara.gltf").write_text(dumps(gltf, separators=(",", ":"))+"\n")
