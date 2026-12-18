"""Compile walkable decks, contact boxes and sightline checks from one drawing."""

import json
from math import radians, tan
from pathlib import Path
from random import Random

from .clearance import Proof, SUPPORT_TOLERANCE
from .mesh import MAX_TRIANGLES, Batch, Surface
from .probes import Ray
from .shapes import Cut, block, courses
from .space import Y, Frame, count, cross, dot, fields, label, scalar, seed_for, sub, unit, vector
from .support import EPSILON, obstacle, point, surface


class _Solid:
    """One local mesh and exactly one native collider per rigid construction piece."""

    def __init__(self, spec, box):
        self.spec = spec
        self.batch = Batch(box.body, box.finish)

    def accept(self, p, n, uv, source):
        self.batch.append(p, n, uv, source)
        if len(self.batch.indices) > MAX_TRIANGLES*3:
            raise ValueError(f"{source} exceeds a single support mesh, subdivide the surface")


def _make(spec, box, seed, floor, blockout):
    rng = Random(seed_for(seed, box.source))
    stock = _Solid(spec, box)
    rotation = (-90., 0., 0.) if floor else (0., 0., 0.)
    face = Surface(stock, box.source, Frame().local(rotate=rotation), (rng.random(), rng.random()))
    cut = Cut(face, rng, not blockout, {box.finish: stock})
    w, h, d = box.size
    size = (w, d, h) if floor else (w, h, d)
    if box.tiles:
        courses(cut, size, *box.tiles, bevel=box.bevel, wear=box.wear, bed=box.finish,
                joint=.007, recess=.001, flush=floor)
    else:
        block(cut, size, bevel=box.bevel, wear=box.wear)
    return stock.batch


def _unique(values, topic):
    if len(set(values)) != len(values):
        raise ValueError(f"duplicate navigation {topic}")


def _junctions(paths, connected):
    """Expose deliberate shared waypoints, preserving level and both path indices."""
    if type(connected) is not bool:
        raise ValueError("connected must be a boolean")
    points = {}
    neighbours = {}
    for path in paths:
        name = path["name"]
        neighbours[name] = set()
        for index, p in enumerate(path["points"]):
            points.setdefault(p, []).append(dict(path=name, index=index))
    joins = []
    for location, links in points.items():
        names = {link["path"] for link in links}
        if len(names) < 2:
            continue
        joins.append(dict(point=location, links=links))
        for name in names:
            neighbours[name].update(names)
    if connected:
        reached = {paths[0]["name"]}
        pending = list(reached)
        while pending:
            adjacent = neighbours[pending.pop()] - reached
            pending.extend(sorted(adjacent))
            reached.update(adjacent)
        if reached != neighbours.keys():
            missing = sorted(neighbours.keys()-reached)
            raise ValueError(f"disconnected paths {missing} need a shared XYZ waypoint")
    return joins


def _sight(record, view):
    """The target must project into the 16:9 review frame."""
    name = record["name"]
    eye, end = point(view["at"]), point(record["to"])
    sight = sub(end, eye)
    forward = unit(sub(point(view["target"]), eye))
    right = unit(cross(forward, Y))
    up = cross(right, forward)
    z = dot(sight, forward)
    half = z*tan(.5*radians(scalar(view["fov"], 1, 170)))
    x, y = dot(right, sight), dot(up, sight)
    if z < .1 or abs(y) > half or abs(x) > half*16/9:
        raise ValueError(f"{name} outside the review frame")
    pixel = (.5+x/(half*32/9), .5-y/(2*half))
    source, expected = record["source"], record.get("blocked", record["source"])
    if not all(isinstance(s, str) and s for s in (source, expected)):
        raise ValueError(f"{name} expected a source path")
    target = Ray(name, eye, end, "hit", source)
    first = Ray(name, eye, end, "hit", expected)
    if "blocked" in record and (first.matches(source) or target.matches(expected)):
        raise ValueError(f"{name} needs a different occluder")
    return dict(record, frame=pixel), first, target


class Navigation:
    def __init__(self, drawing, specs):
        nav = drawing["navigation"]
        fields(nav, ("version", "surfaces", "paths"),
               ("radius", "height", "step", "obstacles", "sights", "landmarks", "connected"))
        count(nav["version"], 1, 1)
        self.seed, self.specs, self.name = drawing["seed"], specs, drawing["name"]
        self.height = scalar(nav.get("height", 2.15), .3, 10)
        self.radius = scalar(nav.get("radius", .4), .02, self.height*.5)
        self.step = scalar(nav.get("step", .32), .001, self.height*.45)
        for key in ("surfaces", "paths", "obstacles", "sights"):
            if not isinstance(nav.get(key, ()), (list, tuple)):
                raise ValueError(f"navigation {key} must be an array")
        count(len(nav["surfaces"]), 1, 512)
        count(len(nav["paths"]), 1, 32)
        count(len(nav.get("obstacles", ())), 0, 512)
        count(len(nav.get("sights", ())), 0, 64)
        self.surfaces = [surface(row, self.step) for row in nav["surfaces"]]
        self.walls = [obstacle(row) for row in nav.get("obstacles", ())]
        _unique([piece.name for piece in self.surfaces+self.walls], "name")
        all_boxes = [b for deck in self.surfaces for b in deck.boxes]+self.walls
        count(len(all_boxes), 1, 1024)
        _unique([box.body for box in all_boxes], "body")
        for box in all_boxes:
            if box.finish not in specs:
                raise ValueError(f"{box.name} unknown material {box.finish}")
        self.existing = {s.boxes[0].body:s.boxes[0] for s in self.surfaces if s.existing}
        self.proof = Proof(self.surfaces, self.walls, self.radius, self.height, self.step)
        self.views = {count(v["id"], 1, 2**32-1):v for v in drawing.get("views", ())}
        names = []
        for record in nav["paths"]:
            fields(record, ("name", "points", "views"))
            name = label(record["name"])
            names.append(name)
            points = [point(p) for p in record["points"]]
            views = [count(v, 1, 2**32-1) for v in record["views"]]
            if not views or any(v not in self.views for v in views):
                raise ValueError(f"{name} needs valid navigation views")
            self.proof.path(name, points, views)
        _unique(names, "path")
        self.junctions = _junctions([p for p, _ in self.proof.paths], nav.get("connected", False))
        landmarks = nav.get("landmarks", {})
        if not isinstance(landmarks, dict):
            raise ValueError("landmarks must be a name mapping")
        for key, target in landmarks.items():
            label(key)
            fields(target, ("to", "source"))
            point(target["to"])
            if not isinstance(target["source"], str) or not target["source"]:
                raise ValueError(f"{key} expected a source path")
        self.sights = []
        for row in nav.get("sights", ()):
            if "landmark" in row:
                fields(row, ("name", "view", "landmark"), ("blocked",))
                ref = label(row["landmark"])
                if ref not in landmarks:
                    raise ValueError(f"unknown landmark {ref}")
                row = dict(row, **landmarks[ref])
            else:
                fields(row, ("name", "view", "to", "source"), ("blocked",))
            name, key = label(row["name"]), count(row["view"], 1, 2**32-1)
            if key not in self.views:
                raise ValueError(f"{name} references unknown view {key}")
            self.sights.append(_sight(row, self.views[key]))
        _unique([ray.name for _, ray, _ in self.sights], "sight")

    def inspect(self, batch, group, at, bounds, box, frame):
        if batch.identity in self.existing:
            b = self.existing.pop(batch.identity)
            if (group != b.name or batch.material != b.finish or box is None or frame is not None or
                    abs(b.frame.x[2]) > EPSILON or
                    max(abs(p-q) for p,q in zip((*at,*vector(box)), (*b.frame.at,*b.size))) > EPSILON):
                raise ValueError(f"{b.name} needs a matching existing assembly, finish and box")
        self.proof.inspect(batch, group, at, bounds, frame)
        for record, ray, target in self.sights:
            ray.inspect(batch, at, bounds, frame)
            if "blocked" in record:
                target.inspect(batch, at, bounds, frame, target_only=True)

    def render(self, groups, blockout):
        if self.existing:
            raise ValueError(f"missing existing support IDs {sorted(self.existing)}")
        for slab in self.surfaces:
            if slab.existing:
                continue
            if slab.name in groups:
                raise ValueError(f"support collides with assembly {slab.name}")
            for box in slab.boxes:
                spec = self.specs[box.finish]
                yield _make(spec, box, self.seed, True, blockout), spec, box
        for box in self.walls:
            if box.name in groups:
                raise ValueError(f"obstacle collides with assembly {box.name}")
            spec = self.specs[box.finish]
            yield _make(spec, box, self.seed, False, blockout), spec, box

    def export(self, dest):
        paths = self.proof.verify()
        sights = []
        for record, ray, target in self.sights:
            evidence = dict(record, hit=ray.verify()["hit"])
            if "blocked" in record:
                evidence["behind"] = target.verify()["hit"]
                if ray.fraction >= target.fraction:
                    raise ValueError(f"{ray.name} needs evidence behind its occluder")
            sights.append(evidence)
        doc = dict(version=1, name=self.name, radius=self.radius, height=self.height, step=self.step,
                   support_tolerance=SUPPORT_TOLERANCE, surfaces=[s.record() for s in self.surfaces],
                   obstacles=[w.record() for w in self.walls], paths=paths, sights=sights,
                   views=list(self.views.values()), junctions=self.junctions)
        (dest/"navigation.json").write_text(json.dumps(doc, indent=2, allow_nan=False)+"\n",
                                             encoding="utf-8")
        (dest/"navigation.ts").write_text(self.adapter(paths), encoding="utf-8")

    def adapter(self, paths):
        decks = []
        for deck in self.surfaces:
            steps = ([b.frame.at[1]+b.size[1]*.5 for b in deck.boxes] if deck.kind == "steps" else [])
            decks.append(dict(x=deck.start[0], y=deck.start[1], z=deck.start[2], dx=deck.direction[0],
                              dz=deck.direction[2], length=deck.length, half=deck.width*.5,
                              slope=(deck.end[1]-deck.start[1])/deck.length, steps=steps))
        walls = []
        for wall in self.walls:
            half_x, low, high, half_z = wall.limits()
            walls.append(dict(body=wall.body, material=wall.material, rx=wall.frame.x[0],
                              rz=wall.frame.x[2], x=wall.frame.at[0], z=wall.frame.at[2],
                              halfX=half_x, halfZ=half_z, low=low, high=high))
        points = {p["name"]:[dict(zip("xyz", v)) for v in p["points"]] for p in paths}

        def encode(values):
            return json.dumps(values, separators=(",", ":"), allow_nan=False)

        lines = [
            "// Generated with navigation.json from the same architectural drawing.",
            f"const architectureHeight = {self.height}",
            f"const architectureStep = {self.step}",
            f"const architectureSurfaces = {encode(decks)}",
            "const architectureBoxes: readonly {body:number,material:string,rx:number,rz:number,"
            "x:number,z:number,halfX:number,halfZ:number,low:number,high:number}[] = "+encode(walls),
            "const architectureObstacles: readonly {body:number,material:string}[] = "+
            encode([dict(body=w.body, material=w.material) for w in self.walls]),
            "const architecturePaths: Readonly<Record<string, readonly Vec3[]>> = "+encode(points),
            "",
            Path(__file__).with_suffix(".ts").read_text(encoding="utf-8")]
        return "\n".join(lines)
