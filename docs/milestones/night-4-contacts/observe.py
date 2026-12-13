"""Audit the two failed deliveries through the line protocol and off-screen camera.

Run from the root with a built eng. Pass --film to repeat each film twice.
"""
import argparse
from hashlib import sha256
from itertools import product
import json
from pathlib import Path
import subprocess as sp
import sys

sys.path.insert(0, "scenes/body")
import rack

ROOT = Path("target/rack-camera")
ENG = Path("target/debug/eng")
LAST = 2910
SHOES = (22, 32, 122, 132)
# half-mm along the rack, mm of floor shift and both observed trace digests
CASES = {
    "half": (-13, 0, "6e0344c87ecb75f8", "2b7245e88cea9274"),
    "both": (-44, -1, "131f24ac141e628a", "bfd72ace51d8381f"),
}


def bottom(centre, rotation):
    """Enumerate all eight corners in world axes, separately from the Rust judge."""
    x, y, z, w = rotation
    return min(centre[1] + 2*(x*y + z*w)*i + (1 - 2*(x*x + z*z))*j + 2*(y*z - x*w)*k
               for i, j, k in product((-.0725, .0725), (-.045, .045), (-.143, .143)))


def observe(name, world, rules, expected):
    sample = "".join(f"body {i}\n" for i in (4, *SHOES))
    commands = "step 0\n" + sample + ("step 1\n" + sample)*LAST + "quit\n"
    result = sp.run([ENG, "live", world, "--rules", rules], check=True, input=commands,
                    stdout=sp.PIPE, text=True, timeout=420)
    data = iter(result.stdout.splitlines())
    trace = []
    readings = []

    def field(key):
        token, contents = next(data).split(" ", 1)
        if token != key:
            raise ValueError(f"{name} expected {key}, got {token} {contents}")
        return json.loads(contents)

    for tick in range(LAST + 1):
        header = next(data)
        h = header.split()[-1]
        assert header == f"ok tick {tick} hash {h}"
        trace.append(f"{tick} {h}")
        feet = []
        for body in (4, *SHOES):
            p, q = field("position"), field("rotation")
            field("velocity")
            field("angular_velocity")
            assert next(data) == header
            if body == 4:
                box = p
            else:
                feet.append(bottom(p, q)*1000)
        readings.append((*box, *feet))
    assert next(data, None) is None
    assert rack.digest(trace) == expected
    (ROOT/f"{name}.hashes").write_text("\n".join(trace) + "\n")
    with (ROOT/f"{name}.csv").open("w") as out:
        print("tick,box_x,box_y,box_z," + ",".join(f"sole_{i}_mm" for i in SHOES), file=out)
        for t, values in enumerate(readings):
            print(t, *(f"{v:.6f}" for v in values), sep=",", file=out)
    first = next((t for t in range(300, 2341) if readings[t][1] < 1.19), None)
    depth, time, foot = min((v, t, i) for t, row in enumerate(readings)
                            for i, v in zip(SHOES, row[3:]))
    if name.endswith("old"):
        assert first == 1406 and readings[LAST][1] < .15
    else:
        assert first is None and depth >= -10 and abs(readings[LAST][1] - 1.19) < .001
    print(name, "verified", len(trace), expected, "deepest corner", f"{depth:.3f} mm",
          "at tick", time, "shoe", foot, "drop", first, "last state", h, flush=True)
    for t in (300, 1263, 1310, 1355, 1406, 1462, 2340, LAST):
        x, y, z, *feet = readings[t]
        print(f"{t} box {x:.4f} {y:.4f} {z:.4f} m, lowest corner {min(feet):.3f} mm")


def film(name, world, rules):
    source = (ROOT/f"{name}.hashes").read_bytes()
    folders = [ROOT / f"{name}-{i}" for i in (1, 2)]
    for dest in folders:
        hashes = ROOT/f"{dest.name}.hashes"
        with (ROOT/f"{dest.name}.log").open("w") as log:
            sp.run([ENG, "film", world, "--rules", rules, "--ticks", str(LAST),
                    "--size", "960x540", "--out", dest, "--hashes", hashes],
                   stdout=log, stderr=sp.STDOUT, check=True, timeout=900)
        assert hashes.read_bytes() == source
        assert len(list(dest.glob("tick_*.png"))) == LAST + 1
    h = sha256()
    for tick in range(LAST + 1):
        a, b = [(f/f"tick_{tick:06d}.png").read_bytes() for f in folders]
        assert a == b, (name, tick)
        h.update(a)
    a, b = [(f/"film.mp4").read_bytes() for f in folders]
    assert a == b
    print(name, LAST+1, "matching pictures", h.hexdigest(), "matching MP4",
          sha256(a).hexdigest(), flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--film", action="store_true")
    args = parser.parse_args()
    archived = rack.archived_source(ROOT)
    for case, (half, floor, before, after) in CASES.items():
        for label, src, expected in (("old", archived, before), ("fresh", rack.HERE, after)):
            name = f"{case}-{label}"
            world = rack.stage("tandem", "both", (half, floor), ROOT/label, source=src)
            observe(name, world, src/"haul", expected)
            if args.film:
                film(name, world, src/"haul")


if __name__ == "__main__":
    main()
