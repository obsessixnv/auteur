"""Indexed metric surfaces. Inspect the actual float32 mesh before writing it."""

import json
from hashlib import sha256
from dataclasses import dataclass, field
from math import sqrt
from struct import Struct, pack
from pathlib import Path

from .space import X, Z, Frame, cross, dot, length, sub, unit
from .wash import coat

VERTEX = Struct("<8f")
MAX_TRIANGLES = 20_000
# Each assembly names the start of its ID range. Every material reserves a
# separate run, so adding a detail to one never renumbers another material.
BATCHES_PER_SLOT = 16


def source_key(model, data, description):
    """Bind the drawing's feature names to the ordered triangle data."""
    digest = sha256(data)
    fields = ("id", "model", "assembly", "material", "triangles", "ranges")
    record = [description, *(model[field] for field in fields)]
    digest.update(json.dumps(record, sort_keys=True, separators=(",", ":")).encode())
    return digest.hexdigest()


@dataclass
class Batch:
    identity: int
    material: str
    lookup: dict = field(default_factory=dict)
    vertices: list = field(default_factory=list)
    indices: list = field(default_factory=list)
    ranges: list = field(default_factory=list)

    def corner(self, p, n, uv):
        key = (*p, *n, *uv)
        index = self.lookup.get(key)
        if index is None:
            index = len(self.vertices)
            self.lookup[key] = index
            self.vertices.append(VERTEX.unpack(VERTEX.pack(*key)))
        return index

    def append(self, points, normals, uv, feature):
        start = len(self.indices) // 3
        if not self.ranges or self.ranges[-1]["source"] != feature:
            self.ranges.append(dict(source=feature, first=start, count=0))
        self.ranges[-1]["count"] += len(points) - 2
        corners = [self.corner(*v) for v in zip(points, normals, uv, strict=True)]
        for i in range(2, len(corners)):
            self.indices.extend((corners[0], corners[i-1], corners[i]))

    def inspect(self, span):
        """Check topology after welding exact positions, including signed zeros."""
        points, seams, parents = {}, {}, []
        weld, split = [], []
        for v in self.vertices:
            if not all(-100 <= k <= 100 for k in v[:3]):
                raise ValueError(f"{self.identity} local coordinates exceed 100 m")
            if not 0.99999 <= dot(v[3:], v[3:]) <= 1.00001:
                raise ValueError(f"{self.identity} needs unit normals")
            if not all(-65536 <= k <= 65536 for k in v[6:]):
                raise ValueError(f"{self.identity} UV outside import bounds")
            weld.append(points.setdefault(v[:3], len(points)))
            split.append(seams.setdefault(v[:6], len(seams)))
        bounds = [[min(axis), max(axis)] for axis in zip(*points)]
        if not bounds or not .01 <= max(hi-lo for lo, hi in bounds) <= 100:
            raise ValueError(f"{self.identity} mesh span must be 0.01 to 100 m")
        parents.extend(range(len(points)))

        def root(i):
            while parents[i] != i:
                parents[i] = parents[parents[i]]
                i = parents[i]
            return i

        edges = set()
        area, uv_area = 0., 0.
        low, high = float("inf"), 0.
        for region in self.ranges:
            for t in range(region["first"], region["first"] + region["count"]):
                i, j, k = self.indices[t*3:t*3+3]
                a, b, c = self.vertices[i], self.vertices[j], self.vertices[k]
                n = cross(sub(b, a), sub(c, a))
                double = length(n)
                texels = abs((b[6]-a[6])*(c[7]-a[7]) - (c[6]-a[6])*(b[7]-a[7]))
                if double <= 1e-13 or texels < 1e-14:
                    raise ValueError(f"{region['source']} triangle {t} collapsed in XYZ or UV")
                if min(dot(n, v[3:]) for v in (a, b, c)) < -1e-6*double:
                    raise ValueError(f"{region['source']} triangle {t} faces away from a normal")
                for u, v in ((i, j), (j, k), (k, i)):
                    edge = split[u], split[v]
                    if edge in edges:
                        raise ValueError(f"{region['source']} triangle {t} repeats a directed edge")
                    edges.add(edge)
                    parents[root(weld[v])] = root(weld[u])
                density = sqrt(texels / double) * span
                low, high = min(low, density), max(high, density)
                area += double / 2
                uv_area += texels / 2
        return dict(parts=sum(i == p for i, p in enumerate(parents)),
                    bounds=bounds, triangles=len(self.indices)//3, vertices=len(self.vertices),
                    square_metres=area, uv_tiles=uv_area, relative_density=[low, high])

    def write(self, folder: Path, seed, spec, images, washes=(), *, assembly=None, recess=None):
        report = self.inspect(spec.span)
        stem = f"mesh_{self.identity}"
        data = bytearray().join(VERTEX.pack(*v) for v in self.vertices)
        offset = len(data)
        data += pack(f"<{len(self.indices)}I", *self.indices)
        bounds = report["bounds"]
        attributes = [
            dict(bufferView=0, byteOffset=start, componentType=5126,
                 count=len(self.vertices), type=kind)
            for start, kind in ((0, "VEC3"), (12, "VEC3"), (24, "VEC2"))]
        attributes[0].update(min=[b[0] for b in bounds], max=[b[1] for b in bounds])
        attributes.append(dict(bufferView=1, componentType=5125, count=len(self.indices),
                               type="SCALAR"))
        material = dict(pbrMetallicRoughness=dict(baseColorTexture=dict(index=0),
                                                metallicRoughnessTexture=dict(index=2)),
                        normalTexture=dict(index=1))
        material["occlusionTexture"] = dict(index=3 if spec.relief else 2)
        primitive = dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)
        model = dict(asset=dict(version="2.0", generator="Auteur architecture"),
                     scenes=[dict(nodes=[0])], scene=0, nodes=[dict(mesh=0)],
                     meshes=[dict(primitives=[primitive])],
                     buffers=[dict(uri=f"{stem}.bin", byteLength=len(data))],
                     bufferViews=[
                         dict(buffer=0, byteOffset=0, byteLength=offset, byteStride=VERTEX.size,
                              target=34962),
                         dict(buffer=0, byteOffset=offset, byteLength=len(data)-offset, target=34963)],
                     accessors=attributes, images=[dict(uri=name) for name in images],
                     textures=[dict(source=i) for i in range(len(images))], materials=[material])
        if recess is not None:
            report["recessed"] = sum(t > 0. for t in recess[1])
        pigments = coat(washes, self.material, bounds, self.vertices, recess)
        if pigments is not None:
            report["painted"], colours = pigments
            primitive["attributes"]["COLOR_0"] = len(attributes)
            attributes.append(dict(bufferView=len(model["bufferViews"]), componentType=5126,
                                   count=len(self.vertices), type="VEC3"))
            model["bufferViews"].append(dict(buffer=0, byteOffset=len(data),
                                              byteLength=len(colours), target=34962))
            data.extend(colours)
            model["buffers"][0]["byteLength"] = len(data)
        (folder / f"{stem}.bin").write_bytes(data)
        filename = f"{stem}.gltf"
        (folder / filename).write_text(json.dumps(model, separators=(",", ":"))+"\n", encoding="utf-8")
        recipe = (f"provider architecture\nprompt {folder.name} {self.material} {self.identity}\n"
                  f"seed {seed}\nparts {report['parts']}\ncost 0\n")
        (folder / f"{stem}.recipe").write_text(recipe, encoding="utf-8")
        report.update(model=f"{folder.name}/{filename}", id=self.identity,
                      material=self.material, ranges=self.ranges)
        if assembly is not None:
            report["assembly"] = assembly
            report["source_key"] = source_key(report, data, model)
        return report


class Stock:
    """One material in one assembly. Flush complete batches before adding more."""

    def __init__(self, base, name, spec, write):
        self.base = base + BATCHES_PER_SLOT*spec.slot
        self.name = name
        self.spec = spec
        self.write = write
        self.batch = Batch(self.base, name)

    def accept(self, positions, normals, uv, feature):
        if len(self.batch.indices)//3 + len(positions) - 2 > MAX_TRIANGLES:
            self.finish()
            identity = self.batch.identity + 1
            if identity >= self.base + BATCHES_PER_SLOT:
                raise ValueError(f"{feature} exhausts {self.name} batches, split the assembly")
            self.batch = Batch(identity, self.name)
        self.batch.append(positions, normals, uv, feature)

    def finish(self):
        if self.batch.indices:
            self.write(self.batch, self.spec)


@dataclass(frozen=True, slots=True)
class Surface:
    stock: Stock
    feature: str
    frame: Frame = Frame()
    shift: tuple = (0., 0.)

    def facet(self, points, normals=None, uv=None):
        """A convex face in counterclockwise order, with UV distances in metres."""
        if normals is None:
            normal = unit(cross(sub(points[1], points[0]), sub(points[2], points[0])))
            normals = [normal]*len(points)
            if uv is None:
                # A Gram-Schmidt frame avoids compressing sloped cuts. UV v
                # points down in the image. Keep horizontal strata on the front.
                axis = X if abs(normal[0]) < .88 else Z
                down = unit(cross(axis, normal))
                across = cross(normal, down)
                uv = [(dot(p, across), dot(p, down)) for p in points]
        if uv is None:
            raise ValueError("smooth faces need explicit metric UVs")
        span = self.stock.spec.span
        u, v = self.shift
        self.stock.accept([self.frame.point(p) for p in points],
                          [self.frame.turn(n) for n in normals],
                          [(x/span + u, y/span + v) for x, y in uv], self.feature)
