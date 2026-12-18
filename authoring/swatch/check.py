"""Build and measure matched, native PBR views of an offline swatch."""
import argparse
import csv
import io
import json
import math
from pathlib import Path
import shutil
import struct
import subprocess
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]

MATERIALS = ("stone", "bronze", "polished", "leather", "cloth", "scan")
PICTURES = (1, 2, 3, 14, 31, 32)
TRACK = (7, 14, 21, 27, 31)


def panel(folder):
    """UV0 increases to the right and down. The near view crosses both seams."""
    meta = json.loads((folder/"material.json").read_text())
    span = meta["tile_m"]
    data = b"".join(struct.pack("<8f", span*x, span*y, 0, 0, 0, 1, x, -y)
                    for x, y in [(-12, -12), (12, -12), (12, 12), (-12, 12)])
    data += struct.pack("<6H", 0, 1, 2, 0, 2, 3)
    (folder/"panel.bin").write_bytes(data)
    primitive = dict(attributes=dict(POSITION=0, NORMAL=1, TEXCOORD_0=2), indices=3, material=0)
    accessors = [dict(bufferView=0, byteOffset=pos, componentType=5126, count=4, type=kind)
                 for pos, kind in [(0, "VEC3"), (12, "VEC3"), (24, "VEC2")]]
    accessors[0].update(min=[-12*span, -12*span, 0], max=[12*span, 12*span, 0])
    accessors.append(dict(bufferView=1, componentType=5123, count=6, type="SCALAR"))
    model = dict(asset=dict(version="2.0"), scenes=[dict(nodes=[0])], scene=0,
                 nodes=[dict(mesh=0)], meshes=[dict(primitives=[primitive])],
                 buffers=[dict(uri="panel.bin", byteLength=len(data))],
                 bufferViews=[dict(buffer=0, byteLength=128, byteStride=32),
                              dict(buffer=0, byteOffset=128, byteLength=12)],
                 accessors=accessors, **meta["gltf"])
    (folder/"panel.gltf").write_text(json.dumps(model))
    (folder/"panel.recipe").write_text("provider swatch\nprompt metric surface\nseed 0\ncost 0\n")
    (folder/"game.levels").write_text("levels 1\nlevel panel panel.world\nlevels.complete\n")
    (folder/"panel.world").write_text(f"""world.sun -.74 .47 .58 1 .87 .73 4800
world.ambient .75 .84 1 415
value.tile {span}
1.body static
1.shape ball .01
1.collision off
1.model panel.gltf
1.relief {meta["relief"]}
50.view 28
50.position 0 0 {span * 1.2}
50.target 0 0 0
world.complete
""")
    (folder/"rules").mkdir()
    shutil.copyfile(HERE/"camera.ts", folder/"rules/camera.ts")


def native(engine, folder, pictures):
    cmd = [engine, "run", folder/"panel.world", "--levels", folder/"game.levels",
           "--rules", folder/"rules", "--ticks", "32", "--render", "pbr", "--size", "960x540"]
    if pictures:
        subprocess.run(cmd + ["--hashes", folder/"proof.hashes", "--pictures",
                       ",".join(map(str, PICTURES)), "--out", folder/"shots"], check=True)
    # Keep raw samples for a subset of the recorded 60 Hz trajectory.
    # This reuses the native reel path. No video player or display needed.
    cuts = ",".join(["1:3"] + [f"{i}:{i+1}" for i in TRACK])
    command = cmd + ["--hashes", folder/"raw.hashes", "--cuts", cuts, "--mix", folder/"motion",
                     "--stream", "rgba"]
    stream = io.BytesIO(subprocess.run(command, check=True, stdout=subprocess.PIPE).stdout)
    frames = {}
    for tick in (1, 2, 3, *(n for t in TRACK for n in (t, t+1))):
        header = stream.readline().split()
        if header != [b"rgba", str(tick).encode(), b"2073600"]:
            raise AssertionError(f"missing RGBA evidence at {tick}")
        frames[tick] = stream.read(960*540*4)
        if len(frames[tick]) != 960*540*4:
            raise AssertionError(f"incomplete RGBA evidence at {tick}")
    if pictures and (folder/"proof.hashes").read_bytes() != (folder/"raw.hashes").read_bytes():
        raise AssertionError("picture and motion histories differ")
    with (folder/"motion/timeline.tsv").open() as file:
        views = {int(r["tick"]): Camera(r["view"]) for r in csv.DictReader(file, delimiter="\t")}
    return measure(folder, frames, views)


def build(tool, root, material, control=False):
    recipe = json.loads((HERE/f"{material}.json").read_text())
    name = material
    if control:
        name += "-coarse"
        recipe["detail"] = 0
    source = root/f"{name}.json"
    source.write_text(json.dumps(recipe))
    folder = root/name
    start = time.monotonic()
    subprocess.run([tool, source, folder, ROOT/"games/vesper/materials"], check=True)
    elapsed = time.monotonic() - start
    print(f"{name} bake {elapsed:.3f}s", flush=True)
    panel(folder)
    return folder, elapsed


def luma(rgba, x, y):
    i = 4*(960*y+x)
    return (54*rgba[i] + 183*rgba[i+1] + 19*rgba[i+2])/256


def patch(frame):
    """Sample encoded luma in the central 384 x 240 native pixels."""
    return [[luma(frame, x, y) for x in range(288, 672)] for y in range(150, 390)]


def unit(v):
    scale = math.hypot(*v)
    return [c/scale for c in v]


def dot(a, b):
    return sum(x*y for x, y in zip(a, b))


class Camera:
    """Pinhole projection from the actual view recorded at each sample."""

    def __init__(self, view):
        _, x, y, z, a, b, c, fov = map(float, view.split())
        self.eye = [x, y, z]
        self.f = unit([a-x, b-y, c-z])
        u, v, w = self.f
        self.r = unit([-w, 0, u])
        p, _, q = self.r
        self.up = [-q*v, q*u-p*w, p*v]
        self.focal = 270/math.tan(math.radians(fov/2))

    def point(self, x, y):
        # Pixel centre to the un-displaced panel at z=0.
        ray = [f + ((x-479.5)*r + (269.5-y)*u)/self.focal
               for f, r, u in zip(self.f, self.r, self.up)]
        t = -self.eye[2]/ray[2]
        return [v + t*d for v, d in zip(self.eye, ray)]

    def pixel(self, xyz):
        v = [p-x for p, x in zip(xyz, self.eye)]
        q = self.focal/dot(v, self.f)
        return 479.5+q*dot(v, self.r), 269.5-q*dot(v, self.up)


def track(first, second, before, after):
    """Error after plane reprojection. Parallax and highlights contribute."""
    errors = []
    for y in range(150, 390, 4):
        for x in range(288, 672, 4):
            u, v = after.pixel(before.point(x, y))
            i, j = math.floor(u), math.floor(v)
            if not (0 <= i < 959 and 0 <= j < 539):
                raise AssertionError("a reprojected patch left the panel")
            row = lambda k: luma(second, i, k)*(i+1-u) + luma(second, i+1, k)*(u-i)
            estimate = row(j)*(j+1-v) + row(j+1)*(v-j)
            errors.append(abs(luma(first, x, y)-estimate))
    return sum(errors)/len(errors)


def detail(rows):
    x = sum(abs(a-b) for row in rows for a, b in zip(row, row[1:]))
    y = sum(abs(a-b) for arow, brow in zip(rows, rows[1:]) for a, b in zip(arow, brow))
    return (x + y)/(240*383 + 239*384)


def seam_ratio(rows):
    vertical = sum(abs(line[192]-line[191]) for line in rows)
    horizontal = sum(abs(a-b) for a, b in zip(rows[119], rows[120]))
    return (vertical+horizontal)/(240+384)/max(0.01, detail(rows))


def half_pixel(a, b):
    # A translated point stays on the same scanline. At a half-pixel
    # shift compare B against bilinear resampling of A, in both directions.
    difference = [abs((a1+a2)*0.5-b1)
                  for row, other in zip(a, b)
                  for a1, a2, b1 in zip(row, row[1:], other)]
    difference += [abs((b1+b2)*0.5-a2)
                   for row, other in zip(a, b)
                   for b1, b2, a2 in zip(other, other[1:], row[1:])]
    difference.sort()
    return sum(difference)/len(difference), difference[int(0.99*len(difference))]


def measure(folder, raw, views):
    meta = json.loads((folder/"material.json").read_text())
    frames = {tick: patch(raw[tick]) for tick in PICTURES}
    mean, p99 = half_pixel(frames[31], frames[32])
    drift = [track(raw[t], raw[t+1], views[t], views[t+1]) for t in TRACK]
    return dict(drift=drift, seam=seam_ratio(frames[1]), close=detail(frames[2]), tilt=detail(frames[3]),
                middle=detail(frames[14]), far=detail(frames[31]), pan=mean, pan_p99=p99,
                normal=[m["normal_xy_rms"] for m in meta["footprints"]],
                roughness=[m["roughness_mean"] for m in meta["footprints"]])


def profile(engine, folder):
    cmd = [engine, "profile", folder/"panel.world", "--rules", folder/"rules",
           "--ticks", "128", "--frames", "128", "--render", "pbr", "--size", "1280x720"]
    result = subprocess.run(cmd, check=True, text=True, stdout=subprocess.PIPE)
    (folder/"profile.log").write_text(result.stdout)
    lines = result.stdout.splitlines()
    def line(prefix):
        matches = [s for s in lines if s.startswith(prefix)]
        if len(matches) != 1:
            raise AssertionError(f"missing profile evidence for {prefix}")
        return matches[0].split()
    if "SKIPPED" in result.stdout:
        raise AssertionError("graphics profile skipped")
    render = line("render 128 frames")
    return dict(import_ms=float(line("setup import_ms")[2]),
                warmup_ms=float(line("setup renderer_ms")[4]),
                render_ms=float(render[4]), p95_ms=float(render[6]))


def verify(name, full, coarse):
    def require(ok, label):
        if not ok:
            raise AssertionError(f"{name} failed {label}")
    for m in (full, coarse) if coarse else (full,):
        require(m["bake_s"] < 20, "20-second offline budget")
        require(m["pan"] < 2 and m["pan_p99"] < 8, "distant half-pixel translation")
        require(all(v < cap for v, cap in zip(m["drift"], (16, 7, 3.5, 3.5, 2))),
                "reprojection along the camera retreat")
        if "profile" in m:
            require(m["profile"]["p95_ms"] <= 16.67, "one-panel 720p draw budget")
    require(0.25 < full["seam"] < (1.6 if coarse else 2), "wrap continuity")
    require(full["close"] > 2 and full["tilt"] > 2 and full["middle"] > 2,
            "visible close, oblique and middle samples")
    if coarse:
        require(full["close"] > 1.35*coarse["close"], "35% more close detail")
        require(full["tilt"] > 1.10*coarse["tilt"], "10% more oblique detail")
        require(0.05 < full["normal"][0] < 0.4 and full["normal"][3] < 0.04,
                "generated tangent slope at 1 and 64 texels")
        require(abs(full["roughness"][0]-full["roughness"][3]) < 0.04,
                "roughness change at 64 texels")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("swatch", type=Path)
    parser.add_argument("engine", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--profile", action="store_true", help="time 128 native draws per bake")
    args = parser.parse_args()
    args.out.mkdir()
    results = {}
    for material in MATERIALS:
        for control in (False, True) if material != "scan" else (False,):
            folder, seconds = build(args.swatch.resolve(), args.out, material, control)
            m = native(args.engine.resolve(), folder, True)
            m["bake_s"] = seconds
            m["png_bytes"] = sum(p.stat().st_size for p in folder.glob("*.png"))
            if args.profile:
                m["profile"] = profile(args.engine.resolve(), folder)
            results[folder.name] = m
            print(folder.name, *(f"{k}={m[k]:.3f}" for k in ("close", "tilt", "seam", "pan_p99")),
                  m.get("profile", ""), flush=True)
            (args.out/"results.json").write_text(json.dumps(results, indent=2, allow_nan=False)+"\n")
        coarse = material+"-coarse"
        if coarse in results:
            if (args.out/material/"raw.hashes").read_bytes() != (args.out/coarse/"raw.hashes").read_bytes():
                raise AssertionError(f"{material} changed simulation history")
        verify(material, results[material], results.get(coarse))
    print("All measured swatches and controls passed.")


if __name__ == "__main__":
    main()
