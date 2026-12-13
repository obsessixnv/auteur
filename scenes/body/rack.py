"""Replay each judged pickup through an actual text world and a new engine process.

AUTEUR_SWEEP_RACK=1 cargo test --workspace --locked --test haul -- --test-threads=1 --nocapture > target/carry.txt
python3 -B scenes/body/rack.py target/carry.txt --jobs 6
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
LABEL = re.compile(r"^(parcel|tandem), (5|20) kg, (floor|box) shift ([+-][\d.]+) (m|mm)$", re.M)
NAMES = {"parcel": 5, "tandem": 20}
OFFSETS = {"floor": range(-1, 2), "box": range(-22, 23)}
# The CLI hashes describe motion, but leave out solver impulses and
# measured grip. Pin the complete independent judge record as well.
JUDGED = "086aad7781de23b1d01ae419819b1de826fe00e7842cbb01b803b7dd995e327c"


def read_trials(report):
    """Require the centre runs in both series, all edges and every intervening millimetre."""
    text = report.read_text()
    if "panicked" in text or "FAILED" in text or text.count(
            "test result: ok. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out") != 1:
        raise ValueError("expected the complete serial haul test with all three checks passing")
    controls = re.findall(r"carrier (\d+) arms neutral, best level lift clear of both supports ([0-9.]+) m", text)
    if [p for p, _ in controls] != ["0", "100"] or any(float(h) >= .1 for _, h in controls):
        raise ValueError("missing or successful one-person lift of the heavy box")
    data = {}
    labels = list(LABEL.finditer(text))
    for i, match in enumerate(labels):
        name, mass, axis, distance, unit = match.groups()
        end = labels[i+1].start() if i+1 < len(labels) else len(text)
        block = text[match.end():end]
        mm = Decimal(distance) * (1000 if unit == "m" else 1)
        key = name, axis, int(mm)
        if int(mass) != NAMES[name] or int(mm) != mm or key in data:
            raise ValueError(f"duplicate or invalid case {match.group()}")
        expected = 322 + (mm if axis == "box" else 0)
        observed = re.findall(r"^ *1 box \S+ 1\.1900 (\S+)$", block, re.M)
        if len(observed) != 1 or Decimal(observed[0]) * 1000 != expected:
            raise ValueError(f"{key} wrong initial position")
        pair = re.findall(r"^tick 2910 hash ([a-f0-9]{16})\nticks 0\.\.=2910 digest ([a-f0-9]{16})$", block, re.M)
        if len(pair) != 1 or block.count("2041 ticks, rise") != 1:
            raise ValueError(f"{key} missing delivery evidence")
        data[key] = pair[0]
    required = {(n, a, i) for n in NAMES for a, shifts in OFFSETS.items() for i in shifts}
    if set(data) != required:
        raise ValueError(f"wrong cases {required ^ set(data)}")
    for n in NAMES:
        if data[n, "box", 0] != data[n, "floor", 0]:
            raise ValueError(f"{n} centre runs disagree")
    # Cargo paths and elapsed time vary. Every labelled observation,
    # including both unpowered lifts, belongs to this exact series.
    _, start, rest = text.partition("running 3 tests\n")
    body, result, summary = rest.partition("\ntest result: ")
    canonical = "\n".join(line.rstrip() for line in body.splitlines()).strip()
    if (not start or not result or
            not re.fullmatch(r"ok\. 3 passed; 0 failed; 0 ignored; 0 measured; 0 filtered out; finished in [0-9.]+s", summary.strip()) or
            sha256(canonical.encode()).hexdigest() != JUDGED):
        raise ValueError("the judge readings differ from the recorded series")
    return data


def stage(name, axis, mm, folder):
    if name not in NAMES or mm not in OFFSETS[axis]:
        raise ValueError("out of range")
    folder.mkdir(parents=True, exist_ok=True)
    label = f"{name}-{axis}-{mm:+d}"
    text = (HERE / f"{name}.world").read_text()
    prefix, start = ("4.position 0 1.19", 322) if axis == "box" else ("1.position 0 -0.06", 5000)
    replacement = f"{prefix} {Decimal(start+mm)/1000}"
    text, count = re.subn(rf"^{re.escape(prefix)} \S+$", replacement, text, flags=re.M)
    if count != 1:
        raise ValueError(f"{label} expected one adjustable body")
    path = folder / f"{label}.world"
    path.write_text(text)
    shutil.copyfile(HERE / f"{name}.director", path.with_suffix(".director"))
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


def replay(eng, key, expected, folder):
    world = stage(*key, folder)
    trace = world.with_suffix(".hashes")
    trace.unlink(missing_ok=True)
    sp.run([eng, "run", world, "--rules", HERE/"haul", "--ticks", "2910", "--hashes", trace],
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
    args = parser.parse_args()
    trials = read_trials(args.log)
    with ThreadPoolExecutor(args.jobs) as pool:
        futures = [pool.submit(replay, args.eng, key, trials[key], OUT) for key in sorted(trials)]
        for future in futures:
            print(future.result(), flush=True)
    print(f"{len(trials)} text worlds, {2911*len(trials)} states including tick zero, all trace digests matched.")


if __name__ == "__main__":
    main()
