"""Independently replay the loaded walk through one new CLI process per start.

AUTEUR_SWEEP_RACK=1 AUTEUR_RACK_JOBS=10 cargo test --workspace --locked --test haul -- --test-threads=1 --nocapture > target/carry.txt
python3 -B scenes/body/rack.py --grid target/carry.txt --jobs 8

Omit --grid for the original round 7 record. This reads its world, director
and rules from the original local commit without changing the working tree.
"""
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from hashlib import sha256
from pathlib import Path
import argparse
import os
import re
import shutil
import subprocess as sp

HERE = Path(__file__).parent
OUT = Path("target/rack-replay")
LABEL = re.compile(r"^(parcel|tandem), (5|20) kg, (floor|box) shift ([+-][\d.]+) (m|mm)"
                   r"(?:, floor shift ([+-]\d+) mm)?$", re.M)
NAMES = {"parcel": 5, "tandem": 20}
OFFSETS = {"floor": range(-1, 2), "box": range(-22, 23)}
# The CLI hashes describe motion, but leave out solver impulses and
# measured grip. Pin the complete independent judge record as well.
JUDGED = "086aad7781de23b1d01ae419819b1de826fe00e7842cbb01b803b7dd995e327c"
GRID = "da4f9415bf07f267e0bb4a3efd72a66712ac50654798c7ef664222c4de75f4c6"
ROUND_SEVEN = "d160205e0335a7cd334e314d620d379a0d4fe581"


def read_trials(report, *, grid=False):
    """Cover both centre runs and every original position in both series."""
    text = report.read_text()
    count = 4 if grid else 3
    passed = f"ok. {count} passed; 0 failed; 0 ignored; 0 measured; 0 filtered out"
    if ("panicked" in text or "FAILED" in text or text.count("test result: " + passed) != 1
            or text.count(f"running {count} tests\n") != 1):
        raise ValueError(f"expected a complete serial haul log with all {count} checks passing")
    controls = re.findall(r"carrier (\d+) arms neutral, best level lift clear of both supports ([0-9.]+) m", text)
    if [p for p, _ in controls] != ["0", "100"] or any(float(h) >= .1 for _, h in controls):
        raise ValueError("missing or successful one-person lift of the heavy box")
    data = {}
    labels = list(LABEL.finditer(text))
    for i, match in enumerate(labels):
        name, mass, axis, distance, unit, floor = match.groups()
        end = labels[i+1].start() if i+1 < len(labels) else len(text)
        block = text[match.end():end]
        mm = Decimal(distance) * (1000 if unit == "m" else 1)
        if floor is None:
            if mm != int(mm):
                raise ValueError("expected a whole millimetre")
            key = name, axis, int(mm)
        else:
            if not grid or axis != "box" or unit != "mm" or mm*2 != int(mm*2):
                raise ValueError("invalid combined start")
            key = name, "both", (int(mm*2), int(floor))
        if int(mass) != NAMES[name] or key in data:
            raise ValueError(f"duplicate or invalid case {match.group()}")
        expected = 322 + (mm if axis == "box" else 0)
        observed = re.findall(r"^ *1 box \S+ 1\.1900 (\S+)$", block, re.M)
        if len(observed) != 1 or Decimal(observed[0]) * 1000 != expected:
            raise ValueError(f"{key} wrong initial position")
        pair = re.findall(r"^tick 2910 hash ([a-f0-9]{16})\nticks 0\.\.=2910 digest ([a-f0-9]{16})$", block, re.M)
        if len(pair) != 1 or block.count("2041 ticks, rise") != 1:
            raise ValueError(f"{key} missing delivery evidence")
        if grid:
            shoes = re.findall(r"^lowest shoe corner (-?[\d.]+) m, peak shoe collision ([\d.]+) N s$", block, re.M)
            if len(shoes) != 1 or float(shoes[0][0]) < -.01 or float(shoes[0][1]) > .0001:
                raise ValueError(f"{key} invalid shoe measurements")
        data[key] = pair[0]
    required = {(n, a, i) for n in NAMES for a, shifts in OFFSETS.items() for i in shifts}
    if grid:
        # Count actual pairs independently of the order or batching in Rust.
        full = {(n, x, f) for n in NAMES for x in range(-44, 45) for f in range(-1, 2)}
        required.update((n, "both", (x, f)) for n, x, f in full if x and (f or x % 2))
    if set(data) != required:
        raise ValueError(f"wrong cases {required ^ set(data)}")
    for n in NAMES:
        if data[n, "box", 0] != data[n, "floor", 0]:
            raise ValueError(f"{n} centre runs disagree")
    # Cargo paths and elapsed time vary. Every labelled observation,
    # including both unpowered lifts, belongs to this exact series.
    _, start, rest = text.partition(f"running {count} tests\n")
    body, result, summary = rest.partition("\ntest result: ")
    canonical = "\n".join(line.rstrip() for line in body.splitlines()).strip()
    if (not start or not result or
            not re.fullmatch(re.escape(passed) + r"; finished in [0-9.]+s", summary.strip()) or
            sha256(canonical.encode()).hexdigest() != (GRID if grid else JUDGED)):
        raise ValueError("the judge readings differ from the recorded series")
    return data


def archived_source(folder):
    """Use exactly the cached-contact inputs that produced the first record."""
    root = folder / "round-7"
    (root/"haul").mkdir(parents=True, exist_ok=True)
    inputs = ["footwork.ts", "haul/carry.ts"]
    inputs.extend(f"{name}.{ext}" for name in NAMES for ext in ("world", "director"))
    for rel in inputs:
        original = sp.check_output(["git", "show", f"{ROUND_SEVEN}:scenes/body/{rel}"],
                                   env={**os.environ, "GIT_NO_LAZY_FETCH": "1"})
        (root/rel).write_bytes(original)
    return root


def stage(name, axis, shift, folder, *, source):
    if name not in NAMES:
        raise ValueError("unknown delivery")
    folder.mkdir(parents=True, exist_ok=True)
    if axis == "both":
        half, floor = shift
        if half not in range(-44, 45) or floor not in OFFSETS["floor"]:
            raise ValueError("out of range")
        mm = Decimal(half) / 2
        label = f"{name}-box-{mm:+.1f}-floor-{floor:+d}"
    else:
        if axis not in OFFSETS or shift not in OFFSETS[axis]:
            raise ValueError("out of range")
        floor, mm = (shift, 0) if axis == "floor" else (0, shift)
        label = f"{name}-{axis}-{shift:+d}"
    text = (source / f"{name}.world").read_text()
    for prefix, start, delta in (("4.position 0 1.19", 322, mm), ("1.position 0 -0.06", 5000, floor)):
        replacement = f"{prefix} {Decimal(start+delta)/1000}"
        text, count = re.subn(rf"^{re.escape(prefix)} \S+$", replacement, text, flags=re.M)
        if count != 1:
            raise ValueError(f"{label} expected one adjustable body at {prefix}")
    path = folder / f"{label}.world"
    path.write_text(text)
    shutil.copyfile(source / f"{name}.director", path.with_suffix(".director"))
    return path


def digest(rows):
    # Same input order and little-endian bytes as kernel::Fnv64.
    h = 0xcbf29ce484222325
    for i, row in enumerate(rows):
        if not re.fullmatch(rf"{i} [0-9a-f]{{16}}", row):
            raise ValueError(f"bad row at {i}")
        for b in int(row.split()[1], 16).to_bytes(8, "little"):
            h = ((h ^ b) * 0x100000001b3) % (1 << 64)
    return f"{h:016x}"


def replay(eng, key, expected, folder, *, source=None):
    if source is None:
        source = archived_source(folder)
    world = stage(*key, folder, source=source)
    trace = world.with_suffix(".hashes")
    trace.unlink(missing_ok=True)
    sp.run([eng, "run", world, "--rules", source/"haul", "--ticks", "2910", "--hashes", trace],
           timeout=120, check=True, env={**os.environ, "TMPDIR": str(folder.resolve())})
    rows = trace.read_text().splitlines()
    if len(rows) != 2911 or (rows[-1].split()[-1], digest(rows)) != expected:
        raise ValueError(f"{world} differs from the judged run")
    return f"{world.stem} {expected[0]} {expected[1]} {sha256(trace.read_bytes()).hexdigest()}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("log", type=Path)
    parser.add_argument("--eng", type=Path, default=Path("target/debug/eng"))
    parser.add_argument("--jobs", type=int, default=4)
    parser.add_argument("--grid", action="store_true", help="536 trials with fresh contact geometry")
    args = parser.parse_args()
    trials = read_trials(args.log, grid=args.grid)
    out = Path("target/rack-grid") if args.grid else OUT
    source = HERE if args.grid else archived_source(out)
    with ThreadPoolExecutor(args.jobs) as pool:
        futures = [pool.submit(replay, args.eng, key, trials[key], out, source=source) for key in sorted(trials)]
        for future in futures:
            print(future.result(), flush=True)
    print(f"{len(trials)} text worlds, {2911*len(trials)} states including tick zero, all trace digests matched.")


if __name__ == "__main__":
    main()
