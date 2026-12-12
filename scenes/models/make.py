"""Build the small, faceted glTF test star offline. Uses only Python's standard library."""
from base64 import b64encode
from json import dumps
from math import cos, sin, tau, hypot
from pathlib import Path
from struct import pack

here = Path(__file__).parent
vertices = []
data = bytearray()


def facet(a, b, c):
    x, y, z = [p - q for p, q in zip(b, a)]
    u, v, w = [p - q for p, q in zip(c, a)]
    normal = y*w-z*v, z*u-x*w, x*v-y*u
    normal = [n / hypot(*normal) for n in normal]
    for point in (a, b, c):
        vertices.append(point)
        data.extend(pack("<6f", *point, *normal))


rim = []
for i in range(10):
    angle = tau * (i / 10 + 0.25)
    radius = 0.60 if i % 2 else 1.36
    rim.append((radius * cos(angle), radius * sin(angle), 0.0))
for a, b in zip(rim, rim[1:] + rim[:1]):
    facet((0.0, 0.0, 0.51), a, b)
    facet((0.0, 0.0, -0.51), b, a)
count = len(vertices)
index_offset = len(data)
data.extend(pack(f"<{count}H", *range(count)))
vec = dict(bufferView=0, componentType=5126, count=count, type="VEC3")
gltf = {
    "asset": {"version": "2.0", "generator": "scenes/models/make.py"},
    "scene": 0, "scenes": [{"nodes": [0]}], "nodes": [{"mesh": 0}],
    "meshes": [{"primitives": [{"attributes": {"POSITION": 0, "NORMAL": 1}, "indices": 2}]}],
    "accessors": [
        dict(vec, min=list(map(min, zip(*vertices))), max=list(map(max, zip(*vertices)))),
        dict(vec, byteOffset=12),
        dict(bufferView=1, componentType=5123, count=count, type="SCALAR"),
    ],
    "bufferViews": [
        dict(buffer=0, byteLength=index_offset, byteStride=24, target=34962),
        dict(buffer=0, byteOffset=index_offset, byteLength=count * 2, target=34963),
    ],
    "buffers": [{"uri": "data:application/octet-stream;base64," + b64encode(data).decode(),
                 "byteLength": len(data)}]
}
(here / "star.gltf").write_text(dumps(gltf, indent=2) + "\n")
print(f"star.gltf: {count // 3} faces, {count} vertices, {len(data)} bytes in buffer")
