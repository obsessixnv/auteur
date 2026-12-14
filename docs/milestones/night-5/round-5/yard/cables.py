"""Check that the two cable ends on each side disappear into a mountain.

Run after python3 -B scenes/look/yard/build.py --out target/night5-codex/r5/yard.
Pass a different three-edition build directory as the sole argument if needed.
The check reads the exported triangles and camera origins directly.
"""
import argparse
import json
from pathlib import Path
from random import Random
import struct

DEFAULT = Path("target/night5-codex/r5/yard")
SEEDS = range(51000, 51020)


def sub(a, b):
    return tuple(x-y for x, y in zip(a, b))


def position(fields, owner):
    return tuple(map(float, fields[owner+".position"]))


def vertices(path, origin):
    # The yard writes unindexed triangles with a single interleaved buffer.
    asset = json.loads(path.read_text())
    primitive = asset["meshes"][0]["primitives"][0]
    pos = asset["accessors"][primitive["attributes"]["POSITION"]]
    view = asset["bufferViews"][pos["bufferView"]]
    if "indices" in primitive or pos["componentType"] != 5126 or pos["type"] != "VEC3":
        raise ValueError(f"{path} needs unindexed float positions")
    buf = (path.parent/asset["buffers"][view["buffer"]]["uri"]).read_bytes()
    offset = view.get("byteOffset", 0) + pos.get("byteOffset", 0)
    for i in range(pos["count"]):
        p = struct.unpack_from("<3f", buf, offset+i*view["byteStride"])
        yield tuple(x+y for x, y in zip(p, origin))


def blocked(eye, target, triangles):
    # Möller–Trumbore with backface culling, just like the single-sided rock.
    # Measure distance in fractions of the segment. Leave the final 0.1%
    # clear so touching the last ring alone cannot pass.
    dx, dy, dz = sub(target, eye)
    for (x, y, z), (a, b, c), (f, g, h) in triangles:
        px, py, pz = dy*h-dz*g, dz*f-dx*h, dx*g-dy*f
        det = a*px+b*py+c*pz
        if det <= 1e-8:
            continue
        tx, ty, tz = eye[0]-x, eye[1]-y, eye[2]-z
        u = px*tx+py*ty+pz*tz
        if not 0 <= u <= det:
            continue
        qx, qy, qz = ty*c-tz*b, tz*a-tx*c, tx*b-ty*a
        v = dx*qx+dy*qy+dz*qz
        if 0 <= v <= det-u and 0 < f*qx+g*qy+h*qz < .999*det:
            return True
    return False


def check(folder):
    fields = {}
    for line in (folder/"yard.world").read_text().splitlines():
        words = line.split("#")[0].split()
        if words:
            fields[words[0]] = words[1:]

    eyes, ends, slopes = {}, {}, {False: [], True: []}
    for key, value in fields.items():
        owner, _, tag = key.partition(".")
        if tag == "view":
            eyes[owner] = position(fields, owner)
        if tag != "model" or not value[0].startswith(("alps/summit-", "alps/line-")):
            continue
        if owner+".rotation" in fields:
            raise ValueError(f"unhandled rotation on {owner}")
        points = list(vertices(folder/value[0], position(fields, owner)))
        if value[0].startswith("alps/line-"):
            # Each half-span runs from x=0 out to a six-sided terminal ring.
            extreme = max(points, key=lambda p: abs(p[0]))[0]
            ring = sorted({p for p in points if p[0] == extreme})
            if len(ring) != 6:
                raise ValueError(f"bad cable end on {owner}")
            centre = tuple(sum(axis)/len(ring) for axis in zip(*ring))
            ends[owner] = [centre, *ring]
        else:
            for i in range(0, len(points), 3):
                a, b, c = points[i:i+3]
                # Both the eyes and cable lie above the lake. Partition by
                # side of the valley to skip the mountains behind the eye.
                if max(a[1], b[1], c[1]) > 0:
                    slopes[a[0] > 0].append((a, sub(b, a), sub(c, a)))
    if (len(eyes) != 8 or len(ends) != 4 or not all(slopes.values())
            or sum(ring[0][0] > 0 for ring in ends.values()) != 2):
        raise ValueError(f"{folder} needs eight cameras, four outer ends and a ridge")
    for seed in SEEDS:
        rng = Random(seed)
        eyes[f"seed {seed}"] = rng.uniform(-10, 10), rng.uniform(.72, 7.6), rng.uniform(-7, 7)
    count = 0
    for wire, tests in ends.items():
        mountains = slopes[tests[0][0] > 0]
        for label, eye in eyes.items():
            for point in tests:
                if not blocked(eye, point, mountains):
                    raise ValueError(f"{folder.name} exposed end on {wire} from {label} at {point}")
                count += 1
    print(f"{folder.name} {len(eyes)} origins, {len(eyes)*len(ends)} ends, "
          f"{count} centre and rim rays, all blocked")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=DEFAULT)
    args = parser.parse_args()
    for style in ("stylised", "semi-realistic", "realistic"):
        check(args.root/style)
