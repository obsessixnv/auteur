"""Generate Meridian Hall, a small offline test of an obstructing column."""
import base64
import json
from math import cos, hypot, sin, sqrt, tau
from pathlib import Path
import struct
import sys


def lathe(out, name, section, sides):
    """Turn a radial section around Y. Alternate ribs along the shaft."""
    rings = []
    for y, radius, rib in section:
        rim = []
        for i in range(sides):
            theta = tau * i / sides
            r = radius - (i % 2) * rib
            rim.append((r * cos(theta), y, r * sin(theta)))
        rings.append(rim)
    vertices = []
    binary = bytearray()

    def triangle(a, b, c):
        x, y, z = (p - q for p, q in zip(b, a))
        u, v, w = (p - q for p, q in zip(c, a))
        n = y * w - z * v, z * u - x * w, x * v - y * u
        if not (length := hypot(*n)):
            return
        normal = [s / length for s in n]
        for point in (a, b, c):
            binary.extend(struct.pack("<6f", *point, *normal))
            vertices.append(point)

    for lo, hi in zip(rings, rings[1:]):
        for i in range(sides):
            triangle(lo[i - 1], hi[i - 1], hi[i])
            triangle(lo[i - 1], hi[i], lo[i])
    offset, count = len(binary), len(vertices)
    binary.extend(struct.pack(f"<{count}H", *range(count)))
    vector = dict(type="VEC3", count=count, componentType=5126, bufferView=0)
    data = dict(
        asset=dict(version="2.0", generator="Meridian Hall"),
        scene=0, scenes=[dict(nodes=[0])], nodes=[dict(mesh=0)],
        meshes=[dict(primitives=[dict(indices=2, attributes=dict(POSITION=0, NORMAL=1))])],
        accessors=[dict(vector, min=list(map(min, zip(*vertices))), max=list(map(max, zip(*vertices)))),
                   dict(vector, byteOffset=12),
                   dict(type="SCALAR", count=count, componentType=5123, bufferView=1)],
        buffers=[dict(uri="data:application/octet-stream;base64," + base64.b64encode(binary).decode(),
                      byteLength=len(binary))],
        bufferViews=[dict(buffer=0, byteLength=offset, byteStride=24),
                     dict(buffer=0, byteOffset=offset, byteLength=count * 2)],
    )
    (out / f"{name}.gltf").write_text(json.dumps(data, separators=(",", ":")) + "\n")
    (out / f"{name}.recipe").write_text(
        f"provider fixture\nprompt Meridian Hall {name}\nseed 0\nscale 1\ntriangles {count // 3}\n")


def make(out):
    out.mkdir()
    foot = [(-2.1, 0, 0), (-2.1, .83, 0), (-2.01, .83, 0), (-1.97, .795, 0),
            (-1.96, .72, 0), (-1.85, .72, 0), (-1.82, .76, 0), (-1.77, .76, 0),
            (-1.68, .64, .02), (-1.57, .61, .04), (-1.51, .65, .04), (-1.47, .61, .04),
            (-1.44, .64, .055), (-1.37, .63, .09)]
    lathe(out, "fluted", foot + [(-y, r, d) for y, r, d in reversed(foot)], 40)
    lathe(out, "orbit", [(-.022,.76,0),(.022,.76,0),(.04,.744,0),(.04,.691,0),
                          (.02,.68,0),(-.02,.68,0),(-.04,.691,0),(-.04,.744,0),(-.022,.76,0)], 72)
    bronze = ".61 .415 .25"
    brass = ".88 .61 .245"
    dark = ".08 .115 .16"
    stone = ".2 .29 .32"
    blue = ".08 .28 .34"
    rows = ["""world.ambient .53 .73 1 610
world.skylight .44
world.sun .6 .135 .84 1 .85 .63 5150
world.fog .09 .195 .29 .052
value.screen 1
90.view 41
90.position 0 2.1 6.6
90.target 0 2.1 -2.35"""]

    def part(i, pos, shape, colour, rough=.42, **fields):
        lines = dict(body="static", shape=shape, position=pos, colour=colour, roughness=rough)
        rows.append("\n".join(f"{i}.{key} {value}" for key, value in (lines | fields).items()))

    part(1, "0 -.1 -1", "box 18 .2 16", dark, .17)
    part(2, "0 2.85 -5.3", "box 18 6 .5", dark)
    part(3, "0 4.29 -1", "box 18 .2 11", stone)
    part(4, "0 1.96 -5", "box 2.57 3.8 .2", blue)
    part(5, "0 .13 -2.4", "box 2 .26 1.8", stone)
    part(6, "0 .32 -2.4", "box 1.48 .12 1.36", brass)
    part(7, "0 .75 -2.4", "box 1.29 .78 1.27", dark)
    part(8, "0 1.16 -2.4", "box 1.42 .09 1.35", brass)
    part(9, "0 1.28 -2.4", "box .075 .3 .075", brass)
    part(10, "0 2.1 -2.35", "ball .405", ".045 .54 .83", .13, emission=".006 .5 1.22")
    # Tilt the two inner rings in opposite directions.
    for i, theta in enumerate([0, tau / 12, -tau / 12]):
        angle = tau / 12 if i else 0
        a, b = cos(angle) * sqrt(.5), sin(angle) * sqrt(.5)
        c, d = cos(theta), sin(theta)
        rot = " ".join(f"{n:.8f}" for n in (a*c - b*d, b*c + a*d, -b*c + a*d, a*c + b*d))
        part(11 + i, "0 2.1 -2.35", "box 1.52 .08 1.52", brass, .2, collision="off",
             model="orbit.gltf", rotation=rot, emission=".21 .1 .02")
    part(14, "0 2.1 -2.35", "ball .015", blue, collision="off",
         light=".18 .73 1 65500 4", unlit="on")
    part(15, "0 2.05 -4.7", "box .025 3.65 .06", brass, emission=".45 .24 .03")
    # All three instances share one model and finish. Only 20 gets the binding.
    for i, x in enumerate([0, -2.61, 2.61]):
        part(20 + i, f"{x} 2.1 0", "box 1.29 4.2 1.29", bronze, .325,
             model="fluted.gltf", **({"opacity": "screen"} if x == 0 else {}))
    for k, side in enumerate([-1, 1]):
        def feature(i, x, y, z, size, colour, **fields):
            part(30+k*20 + i, f"{side*x:g} {y} {z}", "box " + size, colour, collision="off", **fields)
        feature(0, 1.34, 2.1, -4.92, ".07 4.2 .17", brass)
        feature(1, 1.47, 2.1, -4.88, ".1 4.2 .24", stone)
        feature(2, 2.30, 2.1, -4.95, "1.26 4.2 .15", stone)
        feature(3, 2.30, 2.1, -4.81, "1.12 4.04 .14", dark)
        feature(4, 2.30, 2.1, -4.70, ".76 4 .09", blue)
        feature(5, 2.07, 2.1, -4.62, ".055 3.9 .09", brass, emission=".8 .3 .02")
        feature(6, 3.45, 2.1, -4.85, ".68 4.2 .4", stone)
        feature(7, 4.26, 2.1, -4.85, ".56 4.2 .4", blue)
        feature(8, 1.87, .007, -1.1, ".045 .013 12", brass)
        feature(9, 2.1, .09, -2.95, "1.13 .18 1.08", dark)
        feature(10, 2.1, .60, -2.95, ".79 .98 .78", stone)
        feature(11, 2.1, 1.14, -2.95, ".92 .13 .93", brass)
        part(42 + k * 20, f"{side*2.1} 1.50 -2.95", "ball .22", ".92 .72 .32",
             emission="2 .72 .12", light="1 .58 .24 69000 4")
        feature(13, 1.73, 2.1, 0, ".02 4.19 .02", brass, emission=".16 .08 .02")
        feature(14, 1.64, 2.1, 0, ".012 4.19 .012", brass, emission=".16 .08 .02")
        part(45 + k * 20, f"{side*2.7} 3.6 1.5", "ball .022", blue,
             light=".48 .68 1 104000 6", unlit="on", collision="off")
        feature(16, 5.32, 2.1, -4.85, ".68 4.2 .4", stone)
        feature(17, 6.26, 2.1, -4.85, ".76 4.2 .4", blue)
        feature(18, 5.32, 2.1, -4.62, ".045 4 .09", brass, emission=".6 .28 .08")
        feature(19, 6.26, 2.1, -4.62, ".045 4 .09", brass, emission=".8 .3 .02")
    for i, z in enumerate([1.23, 1.31, -1.23, -1.31]):
        part(70 + i, f"0 .007 {z}", "box 18 .013 .036", brass, collision="off")
    (out / "game.world").write_text("\n\n".join(rows) + "\nworld.complete\n")
    (out / "rules").mkdir()
    (out / "rules" / "reveal.ts").write_text('''rule("reveal", w => {
    const phase = (w.tick + 1) % 60;
    const cover = (Math.abs(phase - 30) - 8) / 16;
    w.set("screen", Math.max(0, Math.min(1, cover)));
});
''')


if __name__ == "__main__":
    make(Path(sys.argv[1]))
