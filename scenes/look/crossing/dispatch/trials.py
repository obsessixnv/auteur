"""Play 20 variations of each ending. Keep the inputs and evidence for every run."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
from pathlib import Path
from random import Random
import subprocess

HERE = Path(__file__).resolve().parent
WORLD = HERE.parent / "dispatch.world"
BOOK = HERE / "dispatch.dialogue"
ROUTES = {"pasture": 1, "fondue": -1, "summit": 2}
PATHS = {
    "pasture": ["passenger pasture", "first pasture", "kitchen passenger pasture",
                "first passenger pasture"],
    "fondue": ["kitchen fondue"],
    "summit": ["first express", "kitchen express", "passenger express"],
}
LOOPS = ["", "passenger tickets", "kitchen fondue tickets",
         "first pasture tickets", "first express tickets"]


def read_book():
    rows = {}
    for line in BOOK.read_text().splitlines():
        words = line.split()
        if words and words[0] == "start":
            start = int(words[1])
        if words and words[0] == "node":
            choices = rows[words[1]] = []
        if words and words[0] == "choice":
            choices.append(words[2])
    return start, rows


OPEN, ROWS = read_book()


def recording(seed, trip, variation, driver):
    rng = Random(seed)
    keys = []
    answers = []
    node = "tickets"
    t = OPEN
    path = LOOPS[variation % len(LOOPS)].split() + rng.choice(PATHS[trip]).split()
    for dest in [*path, "end"]:
        count = len(ROWS[node])
        row = ROWS[node].index(dest)
        t += rng.randint(42, 114)
        hold = rng.randint(1, 5)
        if rng.randrange(2):
            # Hover first. The choice should be highlighted on the click tick.
            x = rng.randint(70, 569)
            y = 336 - 28*(count-row) + rng.randint(3, 21)
            keys.extend([f"{t-10} 1 +pointer_inside +pointer_x={x} +pointer_y={y}",
                         f"{t} 1 +pointer_click",
                         f"{t+hold} 1 -pointer_click -pointer_inside -pointer_x -pointer_y"])
        else:
            direction = rng.choice(("up", "down"))
            taps = (-row) % count if direction == "up" else row
            for n in range(taps, 0, -1):
                at = t-9*n
                keys.extend([f"{at} 1 +{direction}", f"{at+hold} 1 -{direction}"])
            keys.extend([f"{t} 1 +ok", f"{t+hold} 1 -ok"])
        answers.append((t, node, row+1, dest))
        node = dest

    # A missing or reversed driver keeps the same conversation and timing
    # as a successful run. Alternate a shared keyboard with a separate seat.
    if trip != "summit" and driver != "absent":
        sign = ROUTES[trip] * (-1 if driver == "reversed" else 1)
        key = "right" if sign == 1 else "left"
        seat = 1 + (variation//2) % 2
        start = t + rng.randint(8, 35)
        split = start + rng.randint(17, 62)
        pause = rng.randint(3, 10)
        finish = start + pause + rng.randint(93, 113)
        keys.extend([f"{start} {seat} +{key}", f"{split} {seat} -{key}",
                     f"{split+pause} {seat} +{key}", f"{finish} {seat} -{key}"])
    return "\n".join(keys)+"\n", answers


def require(ok, evidence):
    if not ok:
        raise ValueError(evidence)


def inspect(trace, hashes, stdout, answers, trip, expected):
    with trace.open() as stream:
        frames = list(csv.DictReader(stream, delimiter="\t"))
    release = answers[-1][0]
    require(len(frames) == release+281, "wrong picture count")
    require(hashes.read_text().splitlines() ==
            [f"{i} {f['hash']}" for i, f in enumerate(frames)], "hash mismatch")
    values = []
    positions = []
    changes = []
    for i, frame in enumerate(frames):
        require(int(frame["tick"]) == i, f"missing frame {i}")
        if i and frame["dialogue"] != frames[i-1]["dialogue"]:
            changes.append((i, frame["dialogue"]))
        body = frame["bodies"].split()
        require(body[0] == "2300" and len(body) == 8, f"wheel at {i}")
        positions.append(tuple(map(float, body[1:4])))
        v = dict(pair.split("=") for pair in frame["values"].split())
        values.append(v)
        require(int(v["route"]) == (0 if i <= release else ROUTES[trip]), f"route at {i}")
    path = [(OPEN, "tickets")] + [(t+1, "-" if dest == "end" else dest)
                                  for t, _, _, dest in answers]
    require(changes == path, f"story {changes} expected {path}")
    for t, node, row, _ in answers:
        require((frames[t]["dialogue"], int(frames[t]["selected"])) == (node, row),
                f"selection at {t}")
    require(values[release+1]["elapsed"] == "1" and "latch" in frames[release+1]["sounds"],
            "no immediate release")
    require(values[-1]["dialogue_node"] == "0" and frames[-1]["selected"] == "0",
            "dialogue still open")
    outcomes = [line for line in stdout.splitlines() if line.startswith("outcome ")]
    require(outcomes == [f"outcome {expected} 0"], f"reported {outcomes}")
    x, y, z = positions[-1]
    require(abs(positions[release][0]) < .001 and 4.31 < positions[release][1] < 4.33,
            "early movement")
    sign = ROUTES[trip]
    seats = [int(v["seated"]) for v in values]
    if trip != "summit":
        require(4.5 < sign*positions[release+148][0] < 5.2, "wrong side of rack")
    if expected == "summit":
        require(max(seats) == 0 and y > 8 and abs(x) < .1, f"lift {x} {y}")
    elif expected == "valley":
        require(max(seats) == 0 and sign*x > 7 and y < -5, f"fall {x} {y}")
    else:
        require(seats[-1] == 15, f"seat {seats[-1]}")
        landed = seats.index(15)
        require(seats[landed-14:landed+1] == list(range(1, 16)), "interrupted catch")
        for a,b,c in positions[landed-14:]:
            require(4.75 < sign*a < 5.75 and abs(b-.8715) < .01 and abs(c-4.8) < .01,
                    f"wheel off cart {a} {b} {c}")
        require("chord" in frames[landed]["sounds"], "missing catch cue")
    return f"{x:.5f}\t{y:.5f}\t{z:.5f}\t{seats[-1]}\t{frames[-1]['hash']}"


def run(args, expected, i):
    trip = expected
    driver = "none" if trip == "summit" else "correct"
    if expected == "valley":
        trip = ("pasture", "fondue")[i % 2]
        driver = ("absent", "reversed")[(i//2) % 2]
    seed = 52001 + 100*list(ROUTES).index(trip) + i
    locale = "cs" if (i+i//2) % 2 else "en"
    root = args.out / f"{expected}-{seed}"
    log = root.with_suffix(".log")
    trace = root.with_suffix(".tsv")
    hashes = root.with_suffix(".hashes")
    inputs, answers = recording(seed, trip, i, driver)
    log.write_text(inputs)
    release = answers[-1][0]
    cmd = [args.eng, "run", WORLD, "--rules", HERE/"rules", "--dialogue", BOOK,
           "--inputs", log, "--trace", trace, "--hashes", hashes,
           "--ticks", str(release+280)]
    if locale == "cs":
        cmd.extend(["--strings", HERE/"cs.strings"])
    path = ",".join(a[1] for a in answers)
    label = f"{seed}\t{expected}\t{locale}\t{driver}\t{release}\t{path}"
    output = root.with_suffix(".txt")
    try:
        with output.open("w") as stream:
            subprocess.run(cmd, check=True, stdout=stream, stderr=subprocess.STDOUT, timeout=30)
        result = inspect(trace, hashes, output.read_text(), answers, trip, expected)
        return True, f"{label}\t{result}\tpass"
    except (ValueError, KeyError, IndexError, subprocess.SubprocessError) as err:
        return False, f"{label}\t-\t-\t-\t-\t-\tFAIL {err}"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--eng", type=Path, default=Path("target/debug/eng"))
    parser.add_argument("--out", type=Path, required=True, help="fresh evidence directory")
    parser.add_argument("--jobs", type=int, default=3)
    args = parser.parse_args()
    args.out.mkdir(parents=True)
    cases = [(name, i) for i in range(20) for name in [*ROUTES, "valley"]]
    failures = 0
    with (args.out/"results.tsv").open("w") as index, ThreadPoolExecutor(args.jobs) as pool:
        print("seed\tending\tlocale\tdriver\trelease\tpath\tx\ty\tz\tseated\thash\tresult", file=index)
        for passed, result in pool.map(lambda case: run(args, *case), cases):
            print(result, file=index, flush=True)
            print(result, flush=True)
            failures += not passed
    print(f"{len(cases)-failures}/{len(cases)} passed")
    if failures:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
