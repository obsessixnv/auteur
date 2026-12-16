"""Compare every tick from the three scale traces. Needs only Python 3."""
from pathlib import Path
import re
import sys

SIZES = (500, 2000, 5000)
SYSTEMS = ("ubuntu-latest", "windows-latest", "macos-latest")


def read(directory, count, rows=601):
    path = directory / f"{count}.txt"
    data = path.read_bytes()
    lines = data.splitlines(keepends=True)
    if len(lines) != rows:
        raise ValueError(f"{path} expected {rows} hashes, got {len(lines)}")
    for t, line in enumerate(lines):
        if not re.fullmatch(str(t).encode() + rb" [a-f0-9]{16}\n", line):
            raise ValueError(f"{path} missing or invalid tick {t}")
    return lines


def compare(paths, cases=SIZES, length=601, unit=" bodies"):
    if len(paths) < 2:
        raise ValueError("need at least two trace directories")
    failures = []
    for size in cases:
        traces = [read(path, size, length) for path in paths]
        first = next((t for t, rows in enumerate(zip(*traces)) if len(set(rows)) != 1), None)
        if first is None:
            print(f"{size}{unit}, all {length} hashes match across {len(paths)} traces")
            continue
        failures.append(size)
        print(f"{size}{unit}, first mismatch at tick {first}")
        for path, trace in zip(paths, traces):
            print(path, trace[first].decode().strip())
    if failures:
        raise ValueError(f"mismatched hash traces for {failures}")


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--brace":
        compare([Path(sys.argv[2]) / f"scale-{system}" for system in SYSTEMS],
                ("brace-left", "brace-right"), 1801, "")
    elif len(sys.argv) == 3 and sys.argv[1] == "--axial":
        compare([Path(sys.argv[2]) / f"scale-{system}" for system in SYSTEMS],
                ("axial-084", "axial-050", "axial-015"), 601, "")
    elif len(sys.argv) == 2:
        # actions/download-artifact keeps one directory per matrix leg.
        compare([Path(sys.argv[1]) / f"scale-{system}" for system in SYSTEMS])
    else:
        compare([Path(arg) for arg in sys.argv[1:]])
