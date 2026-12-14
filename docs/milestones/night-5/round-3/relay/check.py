"""Compare the handoff after one and two jump presses, tick by tick."""
from dataclasses import replace
from itertools import groupby
from pathlib import Path
import math
import os
import random
import shutil
import subprocess
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "summit"))
from courses import PARTS, PROBE, ROOT, demand, parse
from repeat import double
from traverse import course


def approach(folder, i):
    seed = 69200 + i
    rng = random.Random(seed)
    trial = course(folder, seed)
    start = i if i < 2 else rng.randint(2, 40)
    again = start + (130, 131, 143, 161, 162, 183)[i % 6]
    go = 0 if i % 12 < 6 else start + rng.randint(192, 206)
    action = "+forward" if i < 12 else "+throttle=-1000"
    single = [(start, "+jump"), (start + rng.randint(1, 21), "-jump"), (go, action)]
    extra = [(again, "+jump"), (again + rng.randint(1, 8), "-jump")]
    for name, commands in [("play", single), ("extra", single + extra)]:
        path = trial.path / (name + ".log")
        path.write_text("".join(f"{t} 1 {a}\n" for t, a in sorted(commands)))
    return replace(trial, start=start, ticks=start + 300), again, go


def old_rules(tmp):
    # Hold the terrain, climb, rig and all other code fixed between versions.
    old = tmp / "body/summit"
    for name in ["gap", "ascent", "traverse"]:
        shutil.copytree(ROOT / name / "rules", old / name / "rules")
    shutil.copy(ROOT.parent / "footwork.ts", old.parent)
    for name in ["traverse/rules/relay.ts", "gap/rules/bank.ts"]:
        original = subprocess.check_output(["git", "show", f"d3cd5a9:{ROOT / name}"])
        (old / name).write_bytes(original)
    return old


def probe(tmp, source, trials, log="play"):
    # One compilation per batch, at most two simultaneous bodies.
    results = {}
    env = dict(os.environ, JOBS="2", TRACE="1", MEASURE="1", MASKS="1", GOMAXPROCS="1")
    env.pop("EARLY", None)
    for i in range(0, len(trials), 8):
        batch = trials[i:i + 8]
        payload = "".join(f"{c.path} {c.ticks} log={c.path}/{log}.log\n" for c in batch)
        out = subprocess.check_output([PROBE.resolve(), (source / trials[0].name).resolve()],
                                      cwd=tmp, input=payload, text=True, env=env, timeout=90)
        for line in out.splitlines():
            fields = line.split()
            if fields[0] == "#":
                keys = fields[2:]  # omit the case number only
                rows = []
            elif fields[0] == "T":
                sample = tuple(map(float, fields[2:]))
                demand(len(keys) == len(sample) and all(map(math.isfinite, sample)), "trace columns")
                demand(sample[0] == len(rows) + 1, "tick missing")
                rows.append(sample)
            elif fields[0] == "S":
                c = batch[int(fields[1])]
                stats = dict(zip(fields[2::2], fields[3::2], strict=True))
                demand(len(rows) == c.ticks == int(stats["ticks"]), "short prefix")
                demand(rows[-1][keys.index("goals")] > 0, "missing motor evidence")
                results[c.seed] = (keys, rows, stats)
    demand(len(results) == len(trials), "missing seed")
    return results


def flights(data):
    keys, rows, _ = data
    left, right = keys.index("left"), keys.index("right")
    air = (r[left] == r[right] == 0 for r in rows)
    return sum(1 for flying, group in groupby(air) if flying and len(list(group)) >= 5)


def sound(data, count):
    s = data[2]
    return (flights(data) == count and int(s["bad"]) == int(s["judges"]) == 0
            and float(s["height"]) > 1 and float(s["up"]) > .8
            and float(s["anchor"]) < .01 and float(s["torque"]) <= 1)


def check_support(tmp, trial):
    # With no previous press, a clock check alone would admit these.
    # Check opening geometry at tick zero and live contacts at tick one.
    src = ROOT / "traverse"
    origins = [((0, 0, .84), (2, 2)), ((0, .08, 0), (0, 0)),
               ((3, 0, 0), (1, 0)), ((-3, 0, 0), (0, 1))]
    cases = []
    for origin, _ in origins:
        world = parse((src / "game.world").read_text())
        for part in PARTS:
            key = f"{part}.position"
            world[key] = [str(float(p) + d) for p, d in zip(world[key], origin, strict=True)]
        for t in (0, 1):
            folder = tmp / f"support{len(cases)}"
            folder.mkdir()
            (folder / "game.world").write_text("".join(
                " ".join([key, *values]) + "\n" for key, values in world.items()))
            shutil.copy(src / "game.director", folder)
            (folder / "play.log").write_text(f"{t} 1 +jump\n{t+1} 1 -jump\n")
            (folder / "idle.log").write_text("# No input\n")
            cases.append(replace(trial, path=folder, seed=len(cases), ticks=12, start=t))
    pressed, idle = probe(tmp, ROOT, cases), probe(tmp, ROOT, cases, "idle")
    for c in cases:
        keys, rows, _ = idle[c.seed]
        pair = tuple(rows[0][keys.index(k)] for k in ("left", "right"))
        demand(pair == origins[c.seed // 2][1], "unexpected initial support")
        demand(pressed[c.seed][:2] == idle[c.seed][:2], f"invalid launch on {pair} at {c.start}")
    print("unsupported or wrong bank", len(cases), "of", len(cases), "matched idle for 12 ticks")


def main(tmp):
    old = old_rules(tmp)
    staged = [approach(tmp, i) for i in range(24)]
    trials = [c for c, _, _ in staged]
    demand(len({c.origin for c in trials}) == len(trials), "duplicate origin")
    demand(len({(c.path / "extra.log").read_bytes() for c in trials}) == len(trials), "duplicate input")
    check_support(tmp, trials[0])
    print("traverse", len(trials), "pairs at 60 Hz. Maximum 90 s per batch.", flush=True)
    before = probe(tmp, old, trials)
    extra = probe(tmp, old, trials, "extra")
    single = probe(tmp, ROOT, trials)
    fixed = probe(tmp, ROOT, trials, "extra")
    print("Compared", " ".join(before[trials[0].seed][0]))
    print("seed jump repeat forward ticks first_difference_before bad_before bad_after single_unchanged extra_matches")
    held = matched = old_bad = changed = total = 0
    for c, again, go in staged:
        k = c.seed
        a, b, x, y = before[k], extra[k], single[k], fixed[k]
        first = next((t for t, (r, q) in enumerate(zip(a[1], b[1], strict=True), 1) if r != q), 0)
        invariant = a[:2] == x[:2] and sound(x, 1)
        same = x[:2] == y[:2] and sound(y, 1)
        print(k, c.start, again, go, c.ticks, first, b[2]["bad"], y[2]["bad"], invariant, same)
        held += invariant
        matched += same
        changed += first != 0
        old_bad += int(b[2]["bad"]) != 0
        total += c.ticks
    print("before changed", changed, "falls", old_bad, "single unchanged", held, "extra matches", matched,
          "paired ticks each", total, flush=True)

    # Reuse the published double presses. Stop 100 ticks after the second
    # request, early enough to leave the full rest trial to repeat.py.
    pairs = [double(seed, tmp) for seed in range(65401, 65421)]
    pairs = [replace(c, ticks=c.release + 100) for c in pairs]
    original, now = probe(tmp, old, pairs), probe(tmp, ROOT, pairs)
    unchanged = 0
    print("gap seed jump repeat ticks flights_before flights_after unchanged")
    for c in pairs:
        a, b = original[c.seed], now[c.seed]
        same = a[:2] == b[:2] and sound(b, 2)
        print("gap", c.seed, c.start, c.release, c.ticks, flights(a), flights(b), same)
        unchanged += same
    print("gap repeats unchanged", unchanged, "of", len(pairs), "paired ticks", sum(c.ticks for c in pairs))
    demand(held == matched == len(trials) and unchanged == len(pairs), "motion regression")


if __name__ == "__main__":
    scratch = Path("target/night5-codex/r3/audit").resolve()
    scratch.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=scratch) as root:
        main(Path(root))
