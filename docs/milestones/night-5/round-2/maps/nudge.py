"""Reproduce the critic's moving-camera sign test from the repository root."""
import argparse
import hashlib
import json
from math import floor, radians, sqrt, tan
import os
from pathlib import Path
from random import Random
from shutil import copyfile
import struct
import subprocess as sp

MODELS = Path("scenes/look/crossing/models")
PROPS = ("sunrise-02", "lettering-54", "seven-38")
SEEDS = range(86401, 86425)
WIDTH, HEIGHT = 512, 288
FOV = 38
FOCAL = HEIGHT / (2 * tan(radians(FOV / 2)))
TICKS = 2 * len(SEEDS)
TITLE_RANGE = 75


def decode(source, size):
    pixels = sp.check_output([
        "ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-i", source,
        "-pix_fmt", "rgb24", "-f", "rawvideo", "-"
    ], timeout=60)
    if len(pixels) != size * 3:
        raise ValueError(f"{source} expected {size} RGB pixels, received {len(pixels)} bytes")
    return pixels


def luma(rgb, offset):
    return (rgb[offset] + 2 * rgb[offset + 1] + rgb[offset + 2]) // 4


def integral(rows):
    # The picture summed from the top left to every corner of every texel.
    sums = [[0] * (len(rows[0]) + 1)]
    for row in rows:
        acc = [0]
        total = 0
        for x, val in enumerate(row):
            total += val
            acc.append(total + sums[-1][x + 1])
        sums.append(acc)
    return sums


class Board:
    """Read the face and its UVs from the actual mesh for an independent projection."""

    def __init__(self, number, name):
        self.name = name
        self.y = (2 - number) * 0.9
        gltf = json.loads((MODELS / f"{name}.gltf").read_text())
        data = (MODELS / gltf["buffers"][0]["uri"]).read_bytes()
        attrs = gltf["meshes"][0]["primitives"][0]["attributes"]

        def vectors(field, fmt):
            acc = gltf["accessors"][attrs[field]]
            view = gltf["bufferViews"][acc["bufferView"]]
            start = view["byteOffset"]
            return list(struct.iter_unpack(fmt, data[start:start + view["byteLength"]]))

        xyz = vectors("POSITION", "<3f")
        normal = vectors("NORMAL", "<3f")
        uv = vectors("TEXCOORD_0", "<2f")
        corners = [(*p, *t) for p, n, t in zip(xyz, normal, uv, strict=True) if n[2] == 1]
        assert len(corners) == 4
        x, y, z, u, v = zip(*corners)
        assert len(set(z)) == 1 and min(x) == -max(x) and min(y) == -max(y)
        bounds = gltf["accessors"][attrs["POSITION"]]
        self.width = bounds["max"][0] - bounds["min"][0]
        self.z = bounds["max"][2]
        texture = MODELS / gltf["images"][0]["uri"]
        with texture.open("rb") as f:
            w, h = struct.unpack(">II", f.read(24)[16:])
        rgb = decode(texture, w * h)
        self.sums = integral([[luma(rgb, 3 * (j * w + i)) for i in range(w)] for j in range(h)])
        self.cx, self.cy = w / 2, h / 2
        self.du = w * (max(u) - min(u)) / (max(x) - min(x))
        self.dv = h * (max(v) - min(v)) / (max(y) - min(y))

    def area(self, x, y):
        # Bilinear interpolation of the integral gives the exact accumulated
        # area under a piecewise constant source, including partial texels.
        i, j = floor(x), floor(y)
        u, v = x - i, y - j
        a, b = self.sums[j], self.sums[j + 1]
        return ((1 - u) * a[i] + u * a[i + 1]) * (1 - v) + ((1 - u) * b[i] + u * b[i + 1]) * v

    def project(self, xs, ys, shot):
        x, y, z = shot
        step = (z - self.z) / FOCAL
        us = [self.cx + self.du * ((i - WIDTH / 2) * step + x) for i in range(xs[0], xs[-1] + 2)]
        vs = [self.cy + self.dv * ((j - HEIGHT / 2) * step - y + self.y) for j in range(ys[0], ys[-1] + 2)]
        prev = [self.area(u, vs[0]) for u in us]
        for v in vs[1:]:
            row = [self.area(u, v) for u in us]
            delta = [a - b for a, b in zip(row, prev)]
            # All pixels on one face have the same area, which cancels in
            # the correlation with the observed display luma.
            yield from (b - a for a, b in zip(delta, delta[1:]))
            prev = row


def shots(board):
    for seed in SEEDS:
        rng = Random(seed)
        width = rng.uniform(71, 277)
        pitch = board.width / width
        z = FOCAL * pitch + board.z
        x, y = rng.uniform(-0.5, 0.5), rng.uniform(-0.5, 0.5)
        yield seed, width, [(x * pitch, (y + shift) * pitch, z) for shift in (0, 0.125)]


def fixture(path, boards, pairs, explicit):
    (path / "rules").mkdir(parents=True)
    world = ["world.gravity 0 -9.81 0"]
    for i, board in enumerate(boards, 1):
        model = f"{board.name}.gltf"
        obj = json.loads((MODELS / model).read_text())
        for part in obj["buffers"] + obj["images"]:
            copyfile(MODELS / part["uri"], path / part["uri"])
        recipe = f"{board.name}.recipe"
        copyfile(MODELS / recipe, path / recipe)
        assert "samplers" not in obj
        if explicit:
            obj["samplers"] = [{"minFilter": 9729}]
            for tex in obj["textures"]:
                tex["sampler"] = 0
            (path / model).write_text(json.dumps(obj))
        else:
            copyfile(MODELS / model, path / model)
        world.extend([f"{i}.body static", f"{i}.shape fit", f"{i}.position 0 {board.y} 0", f"{i}.model {model}"])
    world.extend([f"90.view {FOV}", "90.position 0 0 6", "90.target 0 0 0", "world.complete"])
    (path / "test.world").write_text("\n".join(world) + "\n")
    camera = [shot for _, _, pair in pairs for shot in pair]
    (path / "rules/nudge.ts").write_text("""rule("sample", w => {
 const shots=""" + json.dumps(camera) + """;
 const shot=shots[w.tick%shots.length]!;
 const x=shot[0]!,y=shot[1]!,z=shot[2]!;
 w.view(90)!.look({x,y,z},{x,y,z:0});
});
""")


def pngs(path):
    frames = sorted(path.glob("tick_*.png"))
    assert [f.name for f in frames] == [f"tick_{i:06}.png" for i in range(TICKS + 1)]
    data = [f.read_bytes() for f in frames]
    assert len(set(data)) == len(data), f"static or repeated frame in {path}"
    return data


def render(root, boards, pairs, critic):
    root.mkdir(parents=True, exist_ok=False)
    default, explicit = root / "default", root / "linear"
    fixture(default, boards, pairs, False)
    fixture(explicit, boards, pairs, True)
    eng = Path(os.environ.get("ENG", "target/debug/eng")).resolve()

    def run(name, scene, mode=None):
        trace = root / f"{name}.txt"
        args = [eng, "film" if mode else "run", scene / "test.world", "--rules", scene / "rules",
                "--ticks", str(TICKS), "--hashes", trace]
        if mode:
            args.extend(["--size", f"{WIDTH}x{HEIGHT}", "--render", mode, "--out", root / name])
        with (root / f"{name}.log").open("w") as log:
            sp.run(args, stdout=log, stderr=sp.STDOUT, check=True, timeout=180,
                   env=dict(os.environ, TMPDIR=str(root.resolve())))
        return trace.read_bytes()

    reference = run("plain", default)
    assert len(reference.splitlines()) == TICKS + 1
    takes = {}
    for name, scene, mode in [
        ("before", explicit, "pbr"), ("after", default, "pbr"), ("repeat", default, "pbr"),
        ("judge", default, "judge"), ("judge-linear", explicit, "judge")
    ]:
        trace = run(name, scene, mode)
        assert trace == reference, f"state divergence in {name}"
        takes[name] = pngs(root / name)
        digest = hashlib.sha256(b"".join(takes[name])).hexdigest()
        print(name, "49 PNGs", digest, "49 matching states", flush=True)
    if critic:
        for path in default.rglob("*"):
            if path.is_file():
                assert path.read_bytes() == (critic.parent / path.relative_to(default)).read_bytes(), path
        assert pngs(critic) == takes["before"], "control differs from the original critic"
        print("all default input files and 49 control pictures match the original critic")
    assert takes["judge"] == takes["judge-linear"]
    assert takes["after"] == takes["repeat"]
    assert all(a != b for a, b in zip(takes["before"], takes["after"], strict=True))
    print("49/49 repeated PBR frames, 49/49 unchanged judge frames, 49/49 changed by PBR filtering")


def correlation(a, b):
    assert len(a) == len(b) and a
    n = len(a)
    sa, sb = sum(a), sum(b)
    cov = n * sum(x * y for x, y in zip(a, b)) - sa * sb
    norm = (n * sum(x*x for x in a) - sa*sa) * (n * sum(y*y for y in b) - sb*sb)
    return cov / sqrt(norm) if norm > 0 else 0.


def spread(samples):
    ordered = sorted(samples)
    return ordered[95 * len(samples) // 100] - ordered[5 * len(samples) // 100]


def blurred_range(samples, width):
    """Negative control using the mean luma of a 9 by 9 neighbourhood."""
    height = len(samples) // width
    sums = integral([samples[k:k + width] for k in range(0, len(samples), width)])
    means = []
    for y in range(height):
        t, b = max(y - 4, 0), min(y + 5, height)
        for x in range(width):
            l, r = max(x - 4, 0), min(x + 5, width)
            total = sums[b][r] - sums[b][l] - sums[t][r] + sums[t][l]
            means.append(total / ((b - t) * (r - l)))
    return spread(means)


def measure(path, boards, pairs):
    pngs(path)
    rgb = decode(path / "tick_%06d.png", WIDTH * HEIGHT * (TICKS + 1))
    print("seed width >=40 peak >=24 fraction row_max min_range(emblem title 07) min_r(emblem title 07)")
    bad, faint, blurred = [], [], []
    grand = high = count24 = count40 = area = 0
    for i, (seed, width, pair) in enumerate(pairs):
        x, y, z = pair[0]
        differences, row_means, ranges, correlations = [], [], [], []
        dark = 0
        for j, board in enumerate(boards):
            step = (z - board.z) / FOCAL
            # The first two boards and both frames use the critic's exact mask.
            # Score the smaller 07 separately for recognisable paint.
            dx, dy = (0.44, 0.106) if j < 2 else (0.174, 0.076)
            xs = [a for a in range(WIDTH) if abs(a + 0.5 - WIDTH/2 + x/step) < width*dx]
            ys = [b for b in range(HEIGHT) if abs(b + 0.5 - HEIGHT/2 + (board.y-y)/step) < width*dy]
            assert xs and ys
            a, b = values = [
                [luma(rgb, 3*((tick*HEIGHT + row)*WIDTH + col)) for row in ys for col in xs]
                for tick in (2*i+1, 2*i+2)
            ]
            if j < 2:
                delta = [abs(m-n) for m, n in zip(a, b)]
                differences.extend(delta)
                dark += sum(m < 175 and n < 175 for m, n in zip(a, b))
                row_means.extend(sum(delta[k:k+len(xs)]) / len(xs) for k in range(0, len(delta), len(xs)))
            if j == 1:
                blurred.extend(blurred_range(sample, len(xs)) for sample in values)
            ranges.append(min(map(spread, values)))
            correlations.append(min(correlation(val, list(board.project(xs, ys, shot)))
                                    for val, shot in zip(values, pair)))
            if ranges[-1] < (TITLE_RANGE if j == 1 else 28) or correlations[-1] < (0.70 if j == 1 else 0.45):
                faint.append((seed, board.name))
        assert dark > 0.95 * len(differences) and max(differences) > 0, seed
        swings = sum(d >= 40 for d in differences)
        medium = sum(d >= 24 for d in differences)
        if swings >= 16:
            bad.append(seed)
        count40 += swings
        count24 += medium
        grand = max(grand, max(differences))
        high = max(high, max(row_means))
        area += len(differences)
        print(seed, round(width), swings, max(differences), medium, f"{medium/len(differences):.4f}",
              f"{max(row_means):.2f}", *ranges, *(f"{r:.4f}" for r in correlations))
    print(f"{len(bad)}/24 at least 16 swings, {count40}/{area} pixels >=40, {count24} >=24, "
          f"peak {grand}, worst row {high:.2f}, failed sign checks {faint}", flush=True)
    print(f"9x9 title blur rejected {sum(r < TITLE_RANGE for r in blurred)}/{len(blurred)} "
          f"times, strongest blurred range {max(blurred):.2f}")
    assert len(blurred) == TICKS and max(blurred) < TITLE_RANGE
    return bad, faint


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("path", type=Path, help="fresh take directory or existing PNGs with --measure")
    parser.add_argument("--critic", type=Path, help="original control PNG directory for an exact comparison")
    parser.add_argument("--measure", action="store_true", help="only inspect existing pictures")
    args = parser.parse_args()
    boards = [Board(i, name) for i, name in enumerate(PROPS, 1)]
    trials = list(shots(boards[0]))
    if args.measure:
        measure(args.path, boards, trials)
    else:
        render(args.path, boards, trials, args.critic)
        print("Explicit LINEAR control")
        before, control_failures = measure(args.path / "before", boards, trials)
        print("PBR default")
        after, failures = measure(args.path / "after", boards, trials)
        assert len(before) >= 21 and not control_failures, "control failed to expose the critic's fault"
        assert not after and not failures, (after, failures)
