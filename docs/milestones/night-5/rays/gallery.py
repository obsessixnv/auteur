"""Film The Ten-Ten from the repo root. Set ENG to select a built engine."""
import argparse
import csv
from hashlib import sha256
import os
from pathlib import Path
from random import Random
import subprocess as sp
import sys

SCENE = Path("scenes/look/refuge")
TIMELINE = SCENE/"show.timeline"
SEEDS = range(53721, 53741)
ENG = Path(os.environ.get("ENG", "target/debug/eng"))


def starts():
    """Choose one start in each fifth of each move, before drawing anything."""
    moves = [line.split() for line in TIMELINE.read_text().splitlines() if line.startswith("move ")]
    result = []
    end = 0
    for _, first, last, camera, _ in moves:
        if int(first) != end:
            raise ValueError(f"gap in moves at tick {end}")
        end = int(last)
        limits = [int(first) + j*(end-int(first))//5 for j in range(6)]
        for lo, hi in zip(limits, limits[1:]):
            seed = SEEDS[len(result)]
            result.append((seed, Random(seed).randrange(lo, hi), camera))
    if len(result) != len(SEEDS):
        raise ValueError("expected five samples in each of four moves")
    return end, result


def fingerprint(root):
    """State hashes alone cannot detect an edit to a paint map or inactive rule."""
    digest = sha256()
    for folder in (root/"set", SCENE):
        for path in sorted(folder.rglob("*")):
            if path.is_file() and path.suffix not in (".md", ".pyc"):
                digest.update(path.relative_to(folder).as_posix().encode() + b"\0")
                digest.update(sha256(path.read_bytes()).digest())
    return digest.hexdigest()


def take(root, label, mode, size, last):
    cmd = [ENG, "film" if mode else "run", root/"set/show.world",
           "--timeline", TIMELINE, "--rules", SCENE/"rules", "--inputs", SCENE/"arrival.log",
           "--ticks", str(last), "--hashes", root/f"{label}.hashes", "--trace", root/f"{label}.tsv"]
    if mode:
        cmd.extend(["--render", mode, "--out", root/label, "--size", size])
    print(" ".join(map(str, cmd)), flush=True)
    output = sp.run(cmd, check=True, stdout=sp.PIPE, text=True, timeout=600 if mode else 180)
    (root/f"{label}.log").write_text(output.stdout)
    if mode:
        print("\n".join(output.stdout.splitlines()[-2:]), flush=True)
    states = (root/f"{label}.hashes").read_bytes()
    trace = (root/f"{label}.tsv").read_bytes()
    print(label, "states", len(states.splitlines()), "final", states.splitlines()[-1].decode(),
          "SHA256 hashes", sha256(states).hexdigest(), "trace", sha256(trace).hexdigest(), flush=True)
    return states, trace


def cameras(states, trace, last, choices):
    rows = list(csv.DictReader(trace.decode().splitlines(), delimiter="\t"))
    hashes = states.decode().splitlines()
    if len(rows) != last+1 or len(hashes) != last+1:
        raise ValueError("missing state or camera evidence")
    for tick, (row, line) in enumerate(zip(rows, hashes)):
        if row["tick"] != str(tick) or line != f"{tick} {row['hash']}":
            raise ValueError(f"state and camera trace disagree at {tick}")
    positions = set()
    for seed, tick, camera in choices:
        values = rows[tick]["view"].split()
        if values[0] != camera or len(values) != 8:
            raise ValueError(f"seed {seed} at {tick} missing view {camera}")
        positions.add(tuple(map(float, values[1:4])))
    if len(positions) != len(choices):
        raise ValueError("sample starts have duplicate camera positions")
    return rows


def frame(directory, tick):
    return directory/f"tick_{tick:06d}.png"


def catalogue(directory, last):
    if len(list(directory.glob("tick_*.png"))) != last+1:
        raise ValueError(f"unexpected picture count in {directory}")
    digest = sha256()
    pictures = []
    for tick in range(last+1):
        png = frame(directory, tick).read_bytes()
        digest.update(png)
        pictures.append(sha256(png).digest())
    if len(set(pictures)) != last+1:
        raise ValueError(f"duplicate pictures in {directory}")
    movie = (directory/"film.mp4").read_bytes()
    if not movie:
        raise ValueError(f"empty movie in {directory}")
    video = sha256(movie).hexdigest()
    print(directory.name, len(pictures), "distinct PNGs", digest.hexdigest(), "MP4", video, flush=True)
    return pictures, video


def decode(path, size):
    rgb = sp.check_output(["ffmpeg", "-nostdin", "-v", "error", "-threads", "1", "-i", path,
                           "-pix_fmt", "rgb24", "-f", "rawvideo", "-"], timeout=60)
    if len(rgb) != 3*size:
        raise ValueError(f"expected {size} pixels in {path}, got {len(rgb)} bytes")
    return rgb


def differences(before, after):
    """Count pixels changing by >=4 levels and separate colour shifts from brightness."""
    changed = lighter = darker = redder = bluer = error = 0
    for j in range(0, len(before), 3):
        r = after[j] - before[j]
        g = after[j+1] - before[j+1]
        b = after[j+2] - before[j+2]
        error += abs(r) + abs(g) + abs(b)
        if -4 < r < 4 and -4 < g < 4 and -4 < b < 4:
            continue
        changed += 1
        # Display luma with integer Rec. 709 coefficients. A colour
        # shift and a luminance change can both occur at the same pixel.
        light = 2126*r + 7152*g + 722*b
        lighter += light >= 40000
        darker += light <= -40000
        redder += r-b >= 4
        bluer += b-r >= 4
    return changed, lighter, darker, redder, bluer, error/len(before)


def compare(root, size, choices, rows):
    width, height = map(int, size.split("x"))
    pixels = width*height
    minimum = max(16, (pixels+99)//100)
    failed = []
    with (root/"changes.tsv").open("x") as stream:
        def emit(*values):
            line = "\t".join(map(str, values))
            print(line, flush=True)
            print(line, file=stream)
        emit("seed", "tick", "view", "changed", "lighter", "darker", "redder", "bluer", "rgb_mae")
        for seed, tick, _ in choices:
            a = decode(frame(root/"pbr", tick), pixels)
            b = decode(frame(root/"rays", tick), pixels)
            changed, *counts, mean = differences(a, b)
            emit(seed, tick, rows[tick]["view"], changed, *counts, f"{mean:.4f}")
            if changed < minimum:
                failed.append(seed)
    print(f"{len(choices)-len(failed)}/{len(choices)} sampled starts changed at least "
          f"{minimum} of {pixels} pixels by >=4 levels")
    if failed:
        raise ValueError(f"insufficient visible change at seeds {failed}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("dest", type=Path, help="fresh folder under target")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--repeat", action="store_true", help="repeat both modes and compare every PNG and MP4")
    parser.add_argument("--run-only", action="store_true", help="check the stage and camera trace without drawing")
    args = parser.parse_args()
    root = args.dest
    if not root.resolve().is_relative_to(Path("target").resolve()):
        parser.error("use a new folder under target")
    root.mkdir(parents=True)
    last, choices = starts()
    sp.run([sys.executable, "-B", SCENE/"build.py", root/"set"], check=True, timeout=180)
    source = fingerprint(root)
    print("SHA256 stage and inputs", source, flush=True)
    expected = take(root, "run", None, args.size, last)
    if fingerprint(root) != source:
        raise ValueError("the stage changed during the headless run")
    rows = cameras(*expected, last, choices)
    print("Sampled camera starts (seed, tick, view)", choices, flush=True)
    if args.run_only:
        print("Headless check only. No rendering results.")
        return
    for mode in ("pbr", "rays"):
        for suffix in ("", "-repeat") if args.repeat else ("",):
            label = mode+suffix
            result = take(root, label, mode, args.size, last)
            if fingerprint(root) != source:
                raise ValueError(f"stage or inputs changed during {label}")
            if result != expected:
                raise ValueError(f"{label} diverged from run in hashes or full trace")
            record = catalogue(root/label, last)
            if not suffix:
                first = record
            elif first != record:
                raise ValueError(f"{mode} differed on repeat")
    compare(root, args.size, choices, rows)


if __name__ == "__main__":
    main()
