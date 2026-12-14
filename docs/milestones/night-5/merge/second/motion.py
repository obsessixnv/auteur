"""Protect the motion of untouched bodies against the solver at 35df22a."""

import hashlib
import math
import os
from pathlib import Path
import random
import subprocess
import tempfile

ENG = os.environ.get("ENG", "target/release/eng")
GRAVITY = "gravity 0 -9.81 0\n"
BASE = GRAVITY + "body 1 static box 96 1 96 at 0 -0.5 0\n"


def scenes():
    yield "yaw", BASE + "body 8 dynamic ball 0.3 at 0 0.3 0 angvel 0 24 0\n"
    yield "rolling", BASE + "body 8 dynamic ball 0.2 at 0 0.2 0 vel 2 0 0 angvel 0 0 -10\n"
    yield "space", "gravity 0 0 0\nbody 8 dynamic box 0.6 0.4 0.6 at 0 0 0 angvel 0.5 3.2 5.3\n"
    yield "freefall", GRAVITY + "body 8 dynamic box 0.6 0.4 0.6 at 0 44 0 angvel 0.5 3.2 5.3\n"
    yield "flat-yaw", BASE + "body 8 dynamic box 0.6 0.4 0.6 at 0 0.2 0 angvel 0 12 0\n"
    yield "joint", (BASE + "body 8 dynamic box 0.6 0.4 0.6 at 0 0.2 0 angvel 3 -0.5 0\n"
                    "joint 9 distance 1 8 anchor1 0 0.5 0 anchor2 0 -0.2 0 limits 0 0.07\n")
    yield "stack", (BASE + "body 8 dynamic box 0.6 0.4 0.6 at 0 0.2 0\n"
                    "body 9 dynamic box 0.6 0.4 0.6 at 0 0.61 0\n")
    for name, tag in [("mass", " mass 3.0"), ("driven", " driven 0.05"),
                      ("load", " load 1"), ("passive", "")]:
        rng = random.Random(6521339)
        lines = [BASE]
        for i in range(60):
            q = [rng.uniform(-1, 1) for _ in range(4)]
            rot = " ".join(str(t / math.hypot(*q)) for t in q)
            lines.append(f"body {i+8} dynamic box 0.49 0.17 0.51 at {8*(i%10)-36} 1.15 "
                         f"{8*(i//10)-20} rot {rot}{tag}\n")
        yield name, "".join(lines)


def verify(folder):
    expected = dict(line.split() for line in Path(__file__).with_suffix(".sha256").read_text().splitlines())
    if len(expected) != 11:
        raise ValueError("incomplete controls")
    count = 0
    for name, scene in scenes():
        path = folder / f"{name}.scene"
        trace = path.with_suffix(".trace")
        path.write_text(scene)
        subprocess.run([ENG, "run", path, "--ticks", "180", "--epoch", "0", "--hashes", trace],
                       check=True, timeout=60)
        text = trace.read_text()
        if [int(row.split()[0]) for row in text.splitlines()] != list(range(181)):
            raise ValueError(f"{name} incomplete trace")
        digest = hashlib.sha256(text.encode("ascii")).hexdigest()
        match = digest == expected.pop(name)
        print(name, digest, "unchanged" if match else "changed")
        # Only the last set is eligible for the new resistance.
        if name != "passive":
            if not match:
                raise ValueError(f"{name} departed from its baseline")
            count += 181
    if expected or count != 1810:
        raise ValueError("missing control")
    print(f"{count} unchanged control hashes, plus 60 passive boxes for comparison")


if __name__ == "__main__":
    with tempfile.TemporaryDirectory(dir="target") as tmp:
        verify(Path(tmp))
