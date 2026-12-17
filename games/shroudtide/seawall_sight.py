r"""Audit the recorded camera against Shroudtide's static sea fortress.

Example from the repository root, for a visual build and its story traces
produced with rehearse.py --target or Auteur run --trace --details story.

    python3 games/shroudtide/seawall_sight.py PLAYABLE \
        TAKES/sever.trace TAKES/bind.trace TAKES/fall.trace --out REVIEW

Supply a new review directory or one holding earlier results of this check.
The command writes counts to sight.json and individual hits to sight.tsv.
Exit 0 means no sampled gameplay rays were obstructed, 1 means at least
one was obstructed, 2 indicates bad input. Scripted camera focus rays are
reported separately because the opening shot reveals the deck through
its broken timbers. The report covers the supplied poses and straight rays
to anchors, including the lock and harpoon heights. It cannot certify
full silhouettes, other camera angles, actor occlusion or moving fittings.

Geometry is the exported opaque front faces at body IDs 1000 through 5999.
Lock heights come from rules/main.ts beside each trace or, if absent, in
the supplied build. All fortress meshes have one Y rotation. The first
and last 25 mm of each ray are ignored. Compare geometry variants against
the same traces only when gameplay, landmarks and the camera are unchanged.
"""

from argparse import ArgumentParser, RawDescriptionHelpFormatter
from base64 import b64decode
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
import json
import re
from math import floor, hypot, isfinite, radians, tan
from pathlib import Path
from struct import error as StructError, iter_unpack

from shoal import chapters
from sitecraft import height


SEA_CELL = 1.19
SEA_MARGIN = .025


@lru_cache(maxsize=24)
def sea_mesh(path):
    """Read the specific embedded, tightly packed primitive emitted by relief.py."""
    raw = path.read_bytes()
    doc = json.loads(raw)
    primitive, = doc['meshes'][0]['primitives']
    buffer, = doc['buffers']
    payload = b64decode(buffer['uri'].split(',', 1)[1], validate=True)

    def decode(index, component, kind, fmt):
        spec = doc['accessors'][index]
        view = doc['bufferViews'][spec['bufferView']]
        if (spec['componentType'], spec['type']) != (component, kind) or 'byteStride' in view:
            raise ValueError(f'Unsupported mesh accessor in {path.name}')
        begin = view.get('byteOffset', 0) + spec.get('byteOffset', 0)
        data = payload[begin:begin + view['byteLength']]
        return list(iter_unpack(fmt, data))

    vertices = decode(primitive['attributes']['POSITION'], 5126, 'VEC3', '<fff')
    faces = decode(primitive['indices'], 5123, 'SCALAR', '<HHH')
    return vertices, faces, sha256(raw).hexdigest()


def sea_bodies(project, level):
    world = project / ('scene.world' if level == 'wreck' else level + '.world')
    bodies = defaultdict(dict)
    for line in world.read_text().splitlines():
        if line.strip():
            field, *args = line.split()
            ident, _, key = field.partition('.')
            if ident.isdecimal() and 1000 <= int(ident) < 6000:
                bodies[int(ident)][key] = args
    if not bodies:
        raise ValueError(f'No sea fortress in {world}. Supply a visual build.')
    for ident, body in sorted(bodies.items()):
        model, = body['model']
        path = project / model
        if not path.name.startswith('sea_') or body['body'] != ['static'] or 'scale' in body:
            raise ValueError(f'Unexpected scenery body {ident} in {world}')
        rotation = tuple(map(float, body.get('rotation', (0, 0, 0, 1))))
        if rotation[0] or rotation[2] or abs(hypot(*rotation) - 1) > 1e-6:
            raise ValueError(f'Expected a Y rotation for {ident} in {world}')
        yield ident, path, tuple(map(float, body['position'])), rotation


def sea_cells(p, q):
    """Traverse the grid in the order each plane is crossed by the segment."""
    cell = [floor(x / SEA_CELL) for x in p]
    crossings = []
    for axis, first in enumerate(cell):
        last = floor(q[axis] / SEA_CELL)
        step = 1 if first < last else -1
        for k in range(first, last, step):
            plane = (k + int(step > 0)) * SEA_CELL
            t = (plane - p[axis]) / (q[axis] - p[axis])
            crossings.append((t, axis, step))
    yield tuple(cell)
    for _, axis, step in sorted(crossings):
        cell[axis] += step
        yield tuple(cell)


def sea_index(project, level, poses):
    """Index triangles only where a recorded ray passes through a grid cell."""
    wanted = {cell for _, _, _, eye, rays in poses for _, target in rays
              for cell in sea_cells(eye, target)}
    lo = tuple(min(v) for v in zip(*wanted))
    hi = tuple(max(v) for v in zip(*wanted))
    blocks = defaultdict(list)
    digest = sha256()
    for ident, path, position, rotation in sea_bodies(project, level):
        x, y, z = position
        _, u, _, v = rotation
        c, s = 1 - 2*u*u, 2*u*v
        vertices, faces, checksum = sea_mesh(path)
        key = (ident, path.name, position, rotation, checksum)
        digest.update(json.dumps(key).encode())
        points = [(x + c*a + s*b, y + h, z - s*a + c*b) for a, h, b in vertices]
        cells = [(floor(a/SEA_CELL), floor(h/SEA_CELL), floor(b/SEA_CELL)) for a, h, b in points]
        label = f'{ident}.{path.stem}'
        for i, j, k in faces:
            a, b, d = cells[i], cells[j], cells[k]
            x0, x1 = max(lo[0], min(a[0], b[0], d[0])), min(hi[0], max(a[0], b[0], d[0]))
            if x0 > x1:
                continue
            y0, y1 = max(lo[1], min(a[1], b[1], d[1])), min(hi[1], max(a[1], b[1], d[1]))
            if y0 > y1:
                continue
            z0, z1 = max(lo[2], min(a[2], b[2], d[2])), min(hi[2], max(a[2], b[2], d[2]))
            if z0 > z1:
                continue
            face = None
            for xx in range(x0, x1 + 1):
                for yy in range(y0, y1 + 1):
                    for zz in range(z0, z1 + 1):
                        cell = xx, yy, zz
                        if cell in wanted:
                            if face is None:
                                ax, ay, az = points[i]
                                bx, by, bz = points[j]
                                cx, cy, cz = points[k]
                                face = (ax, ay, az, bx-ax, by-ay, bz-az, cx-ax, cy-ay, cz-az, label)
                            blocks[cell].append(face)
    return blocks, digest.hexdigest()


def sea_cast(blocks, p, q):
    """Nearest front-facing triangle by the Möller–Trumbore test."""
    px, py, pz = p
    x, y, z = q[0]-px, q[1]-py, q[2]-pz
    length = hypot(x, y, z)
    if length <= 2 * SEA_MARGIN:
        return None
    near = SEA_MARGIN / length
    best = 1 - near
    hit = None
    for cell in sea_cells(p, q):
        for ax, ay, az, bx, by, bz, cx, cy, cz, label in blocks.get(cell, ()):
            ux, uy, uz = y*cz-z*cy, z*cx-x*cz, x*cy-y*cx
            det = ux*bx + uy*by + uz*bz
            if det <= 1e-10:
                continue
            dx, dy, dz = px-ax, py-ay, pz-az
            u = dx*ux + dy*uy + dz*uz
            if u < 0 or u > det:
                continue
            vx, vy, vz = dy*bz-dz*by, dz*bx-dx*bz, dx*by-dy*bx
            v = x*vx + y*vy + z*vz
            if v < 0 or v > det-u:
                continue
            t = (cx*vx + cy*vy + cz*vz) / det
            if near < t < best:
                best = t
                hit = label, t*length
    return hit


def sea_landmarks(plan):
    """Record both the interaction seat and the offset physical fitting."""
    objects = []
    rings = []
    for name, reach, points in (('pump', 2.65, plan['rests']), ('tool', 2.77, plan['tools'])):
        for i, (x, z, *_) in enumerate(points):
            objects.append((f'{name}.{i}', (x, z), (x, height(plan, x, z)+1.25, z), reach))
    for passage in plan['links']:
        ends = []
        for tag in ('a', 'b'):
            x, z = passage[tag]
            ends.append((x, height(plan, x, z)+2.8, z))
        rings.append(ends)
    for fixture in plan['fixtures']:
        kind = fixture['style']
        i = fixture['slot']
        x, z = fixture['x'], fixture['z']
        if kind == 'jib':
            seat = plan['links'][i//2][('a', 'b')[i % 2]]
            reach = 4.2
        else:
            seat = (plan['rests'] if kind == 'pump' else plan['tools'])[i][:2]
            reach = 2.65 if kind == 'pump' else 2.77
        y = height(plan, x, z) + (2.8 if kind == 'jib' else 1.25)
        objects.append((f'fitting.{kind}.{i}', seat, (x, y, z), reach))
    return objects, rings


def sea_frame(eye, look, fov):
    """Apply a 16 by 9 frustum only to the extended approach checks."""
    x, y, z = (b-a for a, b in zip(eye, look))
    size, flat = hypot(x, y, z), hypot(x, z)
    ax, ay, az = x/size, y/size, z/size
    rx, rz = (-z/flat, x/flat) if flat else (1, 0)
    ux, uy, uz = -rz*ay, rz*ax-rx*az, rx*ay
    angle = tan(radians(fov*.5))

    def visible(target):
        a, b, c = (u-v for u, v in zip(target, eye))
        depth = a*ax + b*ay + c*az
        return (depth > .04 and abs(a*rx+c*rz) <= 16/9*angle*depth
                and abs(a*ux+b*uy+c*uz) <= angle*depth)

    return visible


def sea_lock_heights(project, trace):
    """The boss close-up evolved during development. Use the recorded version."""
    script = trace.parent / 'rules' / 'main.ts'
    if not script.exists():
        script = project / 'rules' / 'main.ts'
    source = script.read_text()
    lock = re.search(r'up\(f,\s*big\s*\?\s*([.0-9]+)\s*:\s*([.0-9]+)\)', source)
    if not lock:
        raise ValueError(f'Check the camera lock heights in {script}')
    return tuple(map(float, lock.groups()))


def sea_targets(plan, landmarks, heights, v, visible):
    # The follow camera in lens.ts lowers its anchor when the diver falls.
    x, y, z = (float(v[key]) for key in ('x', 'y', 'z'))
    progress = max(0, min(1, float(v['age'])/70)) if int(v['action']) == 10 else 0
    dip = .78 * progress * progress * (3 - 2*progress)
    yield 'shins', (x, y+.46, z)
    yield 'chest', (x, y+1.34-dip, z)
    yield 'head', (x, y+1.62-dip, z)
    lock = int(v['lock'])
    if lock >= 0:
        slot = f'foe{lock}_'
        a, b, c = (float(v[slot+key]) for key in ('x', 'y', 'z'))
        role = plan['spawnlist'][lock][0]
        yield 'foe', (a, b+heights[0 if plan['level'] == 'crown' else 1], c)
        yield 'aim', (a, b+(1.01, 1.3, 1.15, 2.91)[role], c)  # fencing.ts targetHeight
    objects, rings = landmarks
    for name, seat, point, reach in objects:
        gap = hypot(x-seat[0], z-seat[1])
        if gap <= reach:
            yield name, point
        elif gap <= 12 and visible(point):
            yield name if name.startswith('fitting.') else 'approach.'+name, point
    for i, (a, b) in enumerate(rings):
        for end, local, other in (('a', a, b), ('b', b, a)):
            gap = hypot(x-local[0], z-local[2])
            name = f'ring.{i}.{end}'
            if gap < 4.2:
                yield name+'.here', local
                yield name+'.target', other
            elif gap < 13 and visible(local):
                yield 'approach.'+name, local


def sea_trace(project, trace, plans, landmarks, grouped):
    heights = sea_lock_heights(project, trace)
    digest = sha256()
    poses = 0
    previous = -1
    with trace.open('rb') as stream:
        raw = stream.readline()
        digest.update(raw)
        header = raw.decode().strip().split('\t')
        indices = [header.index(name) for name in ('tick', 'level', 'view', 'values')]
        for raw in stream:
            digest.update(raw)
            row = raw.decode().rstrip('\n').split('\t')
            tick, level, view, values = (row[i] for i in indices)
            tick = int(tick)
            if previous >= 0 and tick != previous + 1:
                raise ValueError(f'Nonconsecutive samples at tick {tick} in {trace}')
            previous = tick
            frame = tuple(map(float, view.split()))
            if len(frame) != 8 or frame[0] != 1 or not all(map(isfinite, frame)):
                raise ValueError(f'Invalid camera at tick {tick} in {trace}')
            eye, look = frame[1:4], frame[4:7]
            v = dict(pair.split('=', 1) for pair in values.split())
            film = int(v['film'])
            if film or v['started'] != '1':
                rays = ((f'scripted.{film}', look),)
            else:
                visible = sea_frame(eye, look, frame[7])
                rays = tuple(sea_targets(plans[level], landmarks[level], heights, v, visible))
                poses += 1
            grouped[level].append((trace.stem, tick, level, eye, rays))
    if not poses:
        raise ValueError(f'No gameplay samples in {trace}')
    return dict(sha256=digest.hexdigest(), lock_heights=heights,
                gameplay_poses=poses, rays=Counter(), hits=Counter())


def sea_review(project, traces, out):
    """Reuse the spatial index across all supplied routes through each district."""
    plans = {a['level']: a for a in chapters()}
    landmarks = {name: sea_landmarks(plan) for name, plan in plans.items()}
    grouped = defaultdict(list)
    reports = {}
    geometry = {}
    for trace in traces:
        if trace.stem in reports:
            raise ValueError(f'Provide distinct trace names, saw {trace.stem} twice')
        reports[trace.stem] = sea_trace(project, trace, plans, landmarks, grouped)
    out.mkdir(parents=True, exist_ok=True)
    with (out / 'sight.tsv').open('w') as stream:
        stream.write('route\ttick\tlevel\tray\tsurface\tmetres\teye\ttarget\n')
        for level, poses in grouped.items():
            blocks, geometry[level] = sea_index(project, level, poses)
            for route, tick, _, eye, rays in poses:
                report = reports[route]
                for name, target in rays:
                    family = name.partition('.')[0]
                    report['rays'][family] += 1
                    hit = sea_cast(blocks, eye, target)
                    if hit:
                        report['hits'][family] += 1
                        label, distance = hit
                        row = route, tick, level, name, label, round(distance, 5), eye, target
                        stream.write('\t'.join(map(str, row)) + '\n')
            del blocks
    blocked = 0
    for route, report in reports.items():
        rays, hits = report['rays'], report['hits']
        total = sum(rays.values()) - rays['scripted']
        count = sum(hits.values()) - hits['scripted']
        blocked += count
        report.update(gameplay_rays=total, blocked=count)
        print(f"{route}   {count} of {total} gameplay rays blocked, "
              f"{hits['scripted']} of {rays['scripted']} scripted rays blocked")
    data = dict(routes=reports, geometry_sha256=geometry)
    (out / 'sight.json').write_text(json.dumps(data, sort_keys=True, indent=2) + '\n')
    return int(blocked > 0)


def sea_main():
    parser = ArgumentParser(description=__doc__, formatter_class=RawDescriptionHelpFormatter)
    parser.add_argument('project', type=Path, help='visual build directory')
    parser.add_argument('traces', type=Path, nargs='+', help='story trace files')
    parser.add_argument('--out', type=Path, required=True, help='directory for the report')
    args = parser.parse_args()
    try:
        return sea_review(args.project, args.traces, args.out)
    except (OSError, ValueError, IndexError, KeyError, ZeroDivisionError, StructError) as err:
        parser.error(str(err))


if __name__ == '__main__':
    raise SystemExit(sea_main())
