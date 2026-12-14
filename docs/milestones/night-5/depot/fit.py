"""Drop every depot prop and compare its fitted collider with a plain box."""
import argparse
import csv
from decimal import Decimal
from hashlib import sha256
import json
from math import hypot, isfinite
import os
from pathlib import Path
from random import Random
import re
import shutil
import struct
import subprocess
import tempfile


ENG = os.environ.get("ENG", "target/debug/eng")
SCRATCH = Path("target/night5-codex/depot/fit")
TICKS = 180
REST = 120
GAP = 0.001  # metres, including penetration
SPEED = 0.01  # m/s
SPIN = 0.05  # rad/s


def require(ok, message):
    if not ok:
        raise ValueError(message)


def measure(models, row):
    """Read the compiler's unscaled POSITION stream, ignoring accessor min/max."""
    name = row["slug"]
    require(re.fullmatch(r"[a-z][a-z0-9_-]*", name), "bad depot name")
    root = json.loads((models / f"{name}.gltf").read_bytes())
    recipe = (models / f"{name}.recipe").read_text().splitlines()
    require("scale 1" in recipe and root["nodes"] == [{"mesh": 0}], "unexpected scale or transform")
    seed, = [int(line.split()[1]) for line in recipe if line.startswith("seed ")]
    mesh, = root["meshes"]
    part, = mesh["primitives"]
    pos = root["accessors"][part["attributes"]["POSITION"]]
    view = root["bufferViews"][pos["bufferView"]]
    require((pos["type"], pos["componentType"], view["buffer"]) == ("VEC3", 5126, 0),
            "expected one float32 position stream")
    data = (models / f"{name}.bin").read_bytes()
    require(root["buffers"][0]["uri"] == f"{name}.bin" and
            sha256(data).hexdigest() == row["sha256"], "wrong vertex buffer")
    start = view.get("byteOffset", 0) + pos.get("byteOffset", 0)
    stride = view.get("byteStride", 12)
    points = [struct.unpack_from("<3f", data, start + i * stride) for i in range(pos["count"])]
    require(points and all(isfinite(x) for p in points for x in p), "bad vertex")
    size = [max(axis) - min(axis) for axis in zip(*points)]
    for key, d in zip(("width", "height", "depth"), size):
        require(d > 0 and abs(d - float(row[key])) <= 0.00001, f"{key} mismatch, measured {d}")
    return seed, size


def world(seed, size):
    rng = Random(seed)
    x, z = (rng.uniform(-1, 1) for _ in range(2))
    y = hypot(*size) / 2 + rng.uniform(0.5, 1.2)
    q = [rng.uniform(-1, 1) for _ in range(4)]
    rotation = " ".join(str(a / hypot(*q)) for a in q)
    return f"""world.gravity 0 -9.81 0
1.body static
1.shape box 10 0.4 10
1.position 0 -0.2 0
8.body dynamic
8.position {x} {y} {z}
8.rotation {rotation}
"""


def engine(*args, commands=None):
    run = subprocess.run([ENG, *args], input=commands, capture_output=True, text=True, timeout=30)
    require(run.returncode == 0 and "error " not in run.stdout, run.stderr + run.stdout)
    return run.stdout


def bottom(position, rotation, size):
    # Project all three local half axes onto the floor normal.
    x, y, z, w = rotation
    up = (2 * (x*y + z*w), 1 - 2 * (x*x + z*z), 2 * (y*z - x*w))
    return position[1] - sum(abs(a) * d for a, d in zip(up, size)) / 2


def drop(folder, name, start, size):
    fitted = folder / "fit.world"
    box = folder / "box.world"
    trace = folder / f"{name}.trace"
    fitted.write_text(start + f"8.model models/{name}.gltf\n8.shape fit\nworld.complete\n")
    # A vertex span can be halfway between two f32s. Emit the exact decimal
    # so the engine rounds it once, without a shorter string breaking the tie.
    dimensions = " ".join(str(Decimal.from_float(d)) for d in size)
    box.write_text(start + f"8.shape box {dimensions}\nworld.complete\n")
    engine("run", fitted, "--ticks", str(TICKS), "--hashes", trace)
    hashes = trace.read_text().splitlines()
    require(len(hashes) == TICKS + 1, "incomplete fitted trace")

    # Read poses from the box replay. Syncing a model every tick would decode its atlas every time.
    commands = "body 8\n" + "step 1\nbody 8\n" * TICKS + "quit\n"
    lines = iter(engine("live", box, commands=commands).splitlines())
    peak_gap = peak_speed = peak_spin = 0
    for tick, state in enumerate(hashes):
        require(re.fullmatch(fr"{tick} [0-9a-f]{{16}}", state), f"bad trace at {tick}")
        answer = "ok tick " + state.replace(" ", " hash ")
        if tick:
            require(next(lines) == answer, f"step hash mismatch at {tick}")
        body = {}
        for key in ("position", "rotation", "velocity", "angular_velocity"):
            field, value = next(lines).split(" ", 1)
            require(field == key, f"missing {key} at {tick}")
            body[key] = json.loads(value)
        require(next(lines) == answer, f"body hash mismatch at {tick}")
        base = bottom(body["position"], body["rotation"], size)
        if tick == 0:
            require(base > 0.49, "started too low")
        if tick == 15:
            require(body["velocity"][1] < -2, "did not fall freely")
        if tick >= REST:
            speed, spin = hypot(*body["velocity"]), hypot(*body["angular_velocity"])
            require(abs(base) <= GAP and speed <= SPEED and spin <= SPIN,
                    f"tick {tick} base {base} m, speed {speed} m/s, spin {spin} rad/s")
            peak_gap = max(peak_gap, abs(base))
            peak_speed = max(peak_speed, speed)
            peak_spin = max(peak_spin, spin)
    require(next(lines, None) is None, "unexpected extra state")

    # Check the model itself in a fresh session, including all consecutive rest intervals.
    count = TICKS - REST + 1
    verdict = engine("live", fitted, commands=f"step {REST - 1}\njudge {count}\nquit\n")
    for judge, samples in (("mesh_gaps", count), ("foot_sliding", count - 1)):
        require(re.search(fr"^pass {judge} .*measured at {samples} of {count} ticks$", verdict, re.M),
                verdict)
    before = "ok tick " + hashes[REST - 1].replace(" ", " hash ")
    require(verdict.splitlines()[0] == before and verdict.splitlines()[-1] == answer,
            "judge replay hash mismatch")
    return state.split()[1], peak_gap, peak_speed, peak_spin


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("depot", type=Path, help="directory with manifest.tsv and models/")
    depot = parser.parse_args().depot
    with (depot / "manifest.tsv").open(newline="") as src:
        items = [r for r in csv.DictReader(src, delimiter="\t") if r["family"] != "sample"]
    require(len(items) == len({r["slug"] for r in items}) == len({r["sha256"] for r in items}) == 30,
            "expected 30 distinct depot props")
    SCRATCH.mkdir(parents=True, exist_ok=True)
    results = []
    starts = set()
    with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
        folder = Path(tmp)
        models = shutil.copytree(depot / "models", folder / "models")
        (folder / "fit.director").write_text(
            f"30.intent touch 8 1\n30.tolerance {GAP}\n"
            f"31.intent plant 8 1\n31.anchor1 0 0 0\n31.tolerance {SPEED}\n")
        print(f"model seed hash{TICKS} max_base_mm max_speed_m/s max_spin_rad/s")
        for row in items:
            name = row["slug"]
            try:
                seed, size = measure(models, row)
                start = world(seed, size)
                require(start not in starts, "duplicate drop pose")
                starts.add(start)
                digest, gap, speed, spin = drop(folder, name, start, size)
                results.append(gap)
                print(name, seed, digest, f"{gap*1000:.5f} {speed:.7f} {spin:.7f}", flush=True)
            except (ValueError, StopIteration, subprocess.TimeoutExpired) as exc:
                print(name, "FAIL", exc, flush=True)
    n = len(results)
    print(f"{n}/{len(items)} held, {n*(TICKS+1)} matching states, {n*(TICKS-REST+1)} supported ticks")
    require(n == len(items), "depot drop failed")
    print(f"Maximum absolute floor error {max(results)*1000:.5f} mm")


if __name__ == "__main__":
    main()
