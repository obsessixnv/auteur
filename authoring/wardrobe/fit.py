"""Measurements of a dressed directory: joints, hand equipment and painted maps."""
from base64 import b64decode
import json
from math import dist, hypot, sqrt
from pathlib import Path
import struct
import subprocess

from . import MANIFEST, FOLDER, png

HERE = Path(__file__).resolve().parent
TRIANGLES = 120000        # budget for one outfit
MESH = 20000              # importer ceiling for one mesh
# name, pivot slot, offset in bind metres, radius of the ball that must stay hidden
PROBES = (("neck base", 2, (0., .218, 0.), .04), ("neck", 3, (0., -.09, .016), .04),
          ("waist", 1, (0., 0., 0.), .07),
          ("left shoulder", 4, (0., 0., 0.), .04), ("right shoulder", 7, (0., 0., 0.), .04),
          ("left elbow", 5, (0., 0., 0.), .03), ("right elbow", 8, (0., 0., 0.), .03),
          # The hand turns about the middle of its grip. The wrist is on the forearm, 50 mm short of it.
          ("left wrist", 5, (0., -.292, 0.), .018), ("right wrist", 8, (0., -.292, 0.), .018),
          ("left hip", 10, (0., 0., 0.), .05), ("right hip", 13, (0., 0., 0.), .05),
          ("left knee", 11, (0., 0., 0.), .035), ("right knee", 14, (0., 0., 0.), .035),
          ("left ankle", 12, (0., .093, .043), .025), ("right ankle", 15, (0., .093, .043), .025))


def manifest(directory):
    return json.loads((Path(directory)/MANIFEST).read_text())


def scale(file):
    for line in Path(file).with_suffix(".recipe").read_text().splitlines():
        if line.startswith("scale "):
            return float(line.split()[1])
    raise ValueError(f"No scale in the recipe of {file}")


def surface(file):
    """Positions and triangles of one written mesh in its own metres."""
    doc = json.loads(Path(file).read_text())
    data = b64decode(doc["buffers"][0]["uri"].split(",", 1)[1])
    def values(index, code):
        a = doc["accessors"][index]
        start = doc["bufferViews"][a["bufferView"]].get("byteOffset", 0)+a.get("byteOffset", 0)
        width = 3 if a["type"] == "VEC3" else 1
        return struct.unpack_from(f"<{width*a['count']}{code[a['componentType']]}", data, start)
    prim = doc["meshes"][0]["primitives"][0]
    flat = values(prim["attributes"]["POSITION"], {5126: "f"})
    index = values(prim["indices"], {5123: "H", 5125: "I"})
    return ([flat[k:k+3] for k in range(0, len(flat), 3)], [index[k:k+3] for k in range(0, len(index), 3)])


def points(file):
    return surface(file)[0]


def section(points, triangles, height, within=None):
    """Distances from the Y axis where the surface crosses one height.

    Vertices alone miss a long plain grip, which has none along its middle.
    """
    out = []
    for triangle in triangles:
        for i, j in ((0, 1), (1, 2), (2, 0)):
            a, b = points[triangle[i]], points[triangle[j]]
            if (a[1] < height) != (b[1] < height):          # half open, so a row on the plane counts once
                t = (height-a[1])/(b[1]-a[1])
                r = hypot(a[0]+t*(b[0]-a[0]), a[2]+t*(b[2]-a[2]))
                if within is None or r < within:
                    out.append(r)
    return out


def daylight(directory, outfit, rows, ticks, *, rays=400, reach=3., work=None):
    """Look at every joint of one actor from all sides on the given pictures.

    rows come from scenes.combat.check.replay with every pivot of the actor
    watched. Returns the report of fit.mjs: rays cast, the worst picture of
    each probe and the open samples.
    """
    directory = Path(directory)
    base, size = outfit["base"], outfit["height"]/1.84
    lines = {line.split()[0]: line.split() for line in manifest(directory)["added"] if ".deform " in line}
    meshes = []
    for mesh in outfit["meshes"]:
        file = directory/FOLDER/(mesh["mesh"]+".gltf")
        entry = dict(file=str(file), scale=scale(file))
        if mesh["weighted"]:
            words = lines[f"{mesh['id']}.deform"]
            entry["bones"] = [mesh["id"]]+[int(word) for word in words[2:]]
        else:
            entry["owner"] = mesh["pivot"]
        meshes.append(entry)
    probes = [dict(name=name, body=base+slot, offset=[c*size for c in offset], radius=radius*size)
              for name, slot, offset, radius in PROBES]
    wanted = set(ticks)
    poses = [dict(tick=tick, pose={str(k): v for k, v in pose.items()}) for tick, _, _, pose in rows
             if tick in wanted]
    job = dict(meshes=meshes, probes=probes, poses=poses, rays=rays, reach=reach)
    file = Path(work or directory)/f"fit{base}.json"
    file.write_text(json.dumps(job, separators=(",", ":")))
    out = subprocess.run(["node", str(HERE/"fit.mjs"), str(file)], check=True, text=True,
                         stdout=subprocess.PIPE, timeout=1500).stdout
    return json.loads(out)


def segment(p, a, b):
    """Distance from a point to a segment."""
    ab = [y-x for x, y in zip(a, b)]
    t = sum((x-y)*d for x, y, d in zip(p, a, ab))/max(1e-12, sum(d*d for d in ab))
    t = min(1., max(0., t))
    return dist(p, [x+t*d for x, d in zip(a, ab)])


def gear(directory, outfit, suit, guards, *, finger=.0225, slack=.003):
    """Hand equipment against the contact volumes and the closed fists.

    Returns measurements in metres and raises ValueError outside tolerance.
    finger is the clear radius inside the modelled fist.
    """
    directory, base = Path(directory), outfit["base"]
    files = {m["pivot"]-base: directory/FOLDER/(m["mesh"]+".gltf") for m in outfit["meshes"] if not m["weighted"]}
    blade, faces = surface(files[16])
    top = max(p[1] for p in blade)
    reach = max([hypot(p[0], p[2]) for p in blade if p[1] >= suit["edge"]]+section(blade, faces, suit["edge"]))
    grips = [0.]+([suit["grip"]] if suit["grip"] else [])
    # Five sections across the width of each closed hand.
    held = [max(section(blade, faces, g+k*.02)) for g in grips for k in (-2, -1, 0, 1, 2)]
    report = dict(tip=top, tip_error=top-suit["tip"], edge_radius=reach, grip_radius=max(held), thinnest=min(held))
    def need(ok, text):
        if not ok:
            raise ValueError(f"{outfit['design']}: {text} {report}")
    need(abs(top-suit["tip"]) <= .004, "the drawn point is not at the working tip")
    need(reach <= suit["radius"]+slack, "the blade is wider than its contact volume")
    need(min(p[1] for p in blade if hypot(p[0], p[2]) > .03) < suit["edge"], "no guard below the working edge")
    need(max(held) <= finger and min(held) >= .012, "the grip does not fill the closed hand")
    if 17 in files:
        board, faces = surface(files[17])
        surfaces = [((s["a"]["x"], s["a"]["y"], s["a"]["z"]), (s["b"]["x"], s["b"]["y"], s["b"]["z"]), s["radius"])
                    for s in guards]
        # Corners, the middle of every edge and of every face, so a long triangle cannot
        # reach out between two corners that pass.
        samples = list(board)
        for i, j, k in faces:
            a, b, c = board[i], board[j], board[k]
            samples += [tuple((x+y)/2 for x, y in zip(p, q)) for p, q in ((a, b), (b, c), (c, a))]
            samples.append(tuple((x+y+z)/3 for x, y, z in zip(a, b, c)))
        # The grip is held in the closed hand behind the board, so it is measured on its own.
        outside = max(min(segment(p, a, b)-r for a, b, r in surfaces) for p in samples
                      if hypot(p[0], p[2]) > .03 or abs(p[1]) > .11)
        handle = max(max(section(board, faces, k*.02, within=.05)) for k in (-2, -1, 0, 1, 2))
        # The drawn face should fill the outline of the volumes seen from the front.
        cells, filled, step = 0, 0, .03
        spots = {(round(p[0]/step), round(p[1]/step)) for p in board}
        for i in range(-12, 13):
            for j in range(-16, 17):
                x, y = i*step, j*step
                if any(segment((x, y, a[2]), a, b) <= r-.02 for a, b, r in surfaces):
                    cells += 1
                    filled += any((i+di, j+dj) in spots for di in (-1, 0, 1) for dj in (-1, 0, 1))
        report.update(shield_outside=outside, shield_cover=filled/cells, shield_grip=handle)
        # Only the iron shoe of the rim, 10.5 mm in radius, may stand proud of the volumes.
        need(outside <= .012, "the shield leaves its contact volumes")
        need(filled/cells >= .95, "the shield does not fill its contact outline")
        need(.012 <= handle <= finger, "the shield grip does not fill the closed hand")
    return report


def maps(directory, outfit):
    """Tone statistics of the painted colour maps, background excluded."""
    out = {}
    for name in outfit["atlases"]:
        w, h, n, data = png.read(Path(directory)/FOLDER/f"{name}_colour.png")
        count = dark = 0
        total = square = 0.
        for k in range(0, len(data), n*7):          # every seventh texel is ample
            r, g, b = data[k], data[k+1], data[k+2]
            if (r, g, b) == (40, 40, 40):
                continue
            count += 1
            dark += max(r, g, b) < 14
            light = .2126*r+.7152*g+.0722*b
            total += light
            square += light*light
        mean = total/count
        out[name] = dict(painted=count*7/(w*h), black=dark/count, mean=mean,
                         spread=sqrt(max(0., square/count-mean*mean)))
    return out
