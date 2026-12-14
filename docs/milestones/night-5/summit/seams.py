"""Check the board masks and transitions with short idle runs and synthetic traces."""
from itertools import groupby
import os
from pathlib import Path
import random
import re
import subprocess
import tempfile

from courses import BODY, PARTS, PROBE, demand
from measure import support

HELM = BODY / "helm"
SEEDS = range(67301, 67321)
TICKS = 8


def lowest(mask):
    return (mask & -mask).bit_length()-1 if mask else 0


def track(masks, side):
    return [{"t": t, side: lowest(m), side[0]+"boards": m}
            for t, m in enumerate(masks, 1)]


def synthetic(seed):
    rng = random.Random(seed)
    side = "left" if seed % 2 else "right"
    masks, joins = [], {}
    heel = rng.randint(1, 3)
    for board in range(1, 5):
        solo = 1 << board
        # A shoe can lift and replant on the same board between joins.
        masks.extend([solo] * rng.randint(2, 7) + [0] * rng.randint(0, 4))
        masks.extend([solo] * rng.randint(3, 10))
        if board == heel:
            masks.append(0)
        if board < 4:
            joins[board] = len(masks)
            masks.extend([solo | (solo << 1)] * rng.randint(3, 9))

    rows = track(masks, side)
    visible = [r[side] for r in rows]
    history = [b for b, _ in groupby(i for i in visible if i)]
    demand(history == [1, 2, 3, 4], history)
    demand(support(rows, side, 4) is None, "good overlap rejected")

    def reject(name, index, mask):
        changed = masks.copy()
        changed[index] = mask
        bad = track(changed, side)
        demand([r[side] for r in bad] == visible, f"{name} changed the visible board")
        try:
            support(bad, side, 4)
        except ValueError as exc:
            return f"{name}@{index+1} {masks[index]}->{mask} rejected ({exc})"
        raise ValueError(f"{seed} {side} accepted {name} at tick {index+1}")

    # Keep the heel on the old board. Reach across an entire board, or
    # briefly lose the front contact and then regain it during the overlap.
    old = rng.choice([1, 2])
    skipped = reject("skip", joins[old]-3, (1 << old) | (1 << (old+2)))
    old = rng.choice([1, 2, 3])
    lost = reject("lost", joins[old]+1, 1 << old)
    # Change 1, air, 1+2 to 1+2, air, 1+2 at one join. Now the older
    # contact has returned after being lost, even though the high ID
    # never decreases between supported ticks.
    back = reject("heel", joins[heel]-2, (1 << heel) | (1 << (heel+1)))
    print(seed, side, len(rows), "ticks 1 2 3 4 overlap accepted", skipped, lost, back)


def split(folder, seed, axis, offset):
    """Translate the unchanged helm rig and split its floor beneath the soles."""
    rng = random.Random(seed)
    x, z = (rng.randint(-200, 200) / 1000 for _ in range(2))
    boards = []
    for board, sign in ((1, -1), (2, 1)):
        size = [4, .12, 4]
        size[axis] = 2 - sign*offset
        pos = [x, -.06, z]
        pos[axis] += sign + offset/2
        boards += [f"{board}.body static", f"{board}.shape box " + " ".join(map(str, size)),
                   f"{board}.position " + " ".join(map(str, pos))]
    lines = []
    for line in (HELM/"game.world").read_text().splitlines():
        if line.startswith("1."):
            if line.startswith("1.body "):
                lines.extend(boards)
            continue
        if ".position " in line and int(line.split(".")[0]) in PARTS:
            key, a, b, c = line.split()
            line = f"{key} {float(a)+x:.7f} {b} {float(c)+z:.7f}"
        if re.fullmatch(r"value\.p1_[xz]\d+ 0", line):
            line = line.split()[0] + " " + str(x if "_x" in line else z)
        lines.append(line)
    path = folder / str(seed)
    path.mkdir()
    (path/"game.world").write_text("\n".join(lines)+"\n")
    locks = (HELM/"game.director").read_text().rstrip()
    (path/"game.director").write_text(locks + " 2\n")
    (path/"play.log").write_text("# No input\n")
    return f"{path} {TICKS}\n"


def probe(folder):
    # Twenty transverse joins, then two lengthwise cuts under just one
    # shoe each. The latter catch swapped columns or a union of both shoes.
    tests = [(s, 2, (i-9.5)*.008, (6, 6)) for i, s in enumerate(SEEDS)]
    tests += [(67321, 0, -.108, (6, 4)), (67322, 0, .108, (2, 6))]
    batch = "".join(split(folder, *t[:3]) for t in tests)
    env = dict(os.environ, JOBS="1", TRACE="1", MEASURE="1", MASKS="1")
    env.pop("EARLY", None)
    run = subprocess.run([PROBE, HELM], env=env, input=batch, text=True,
                         stdout=subprocess.PIPE, timeout=90, check=True)
    traces = [[] for _ in tests]
    summaries = []
    for line in run.stdout.splitlines():
        kind, index, *values = line.split()
        if kind == "#":
            fields = values
        elif kind == "T":
            traces[int(index)].append(dict(zip(fields, map(float, values), strict=True)))
        elif kind == "S":
            demand(int(index) == len(summaries), "probe result order")
            summaries.append(dict(zip(values[::2], values[1::2], strict=True)))
    for (seed, axis, offset, expected), rows, stats in zip(tests, traces, summaries, strict=True):
        demand(len(rows) == TICKS == int(stats["ticks"]), "short trace")
        demand(all(int(stats[k]) == 0 for k in ("bad", "air", "judges")), stats)
        demand((int(stats["lb"]), int(stats["rb"])) == expected, "incomplete summary")
        for t, row in enumerate(rows, 1):
            demand(row["t"] == t and row["goals"] > 0, "missing tick or drive")
            masks = row["lboards"], row["rboards"]
            demand(masks == expected, f"{seed} tick {t} expected {expected}, got {masks}")
            for side, mask in zip(("left", "right"), expected):
                demand(row[side] == lowest(mask), f"{seed} wrong low ID")
        print(seed, "XYZ"[axis], f"{offset:+.3f}", "masks", *expected, "matching ticks", len(rows))


if __name__ == "__main__":
    for seed in SEEDS:
        synthetic(seed)
    root = Path("target/night5-codex/summit/ascent")
    root.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        probe(Path(tmp))
    print("20 clean traces accepted, 60 hidden faults rejected, 20 split floors and 2 side controls held")
