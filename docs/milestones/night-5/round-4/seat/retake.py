"""Change the final nod, stay seated, point from the bench and rest again.

Run from the repository root with a fresh output directory under target.
The observer records the result of input t at state t+1.
"""
import csv
from itertools import groupby
import math
from pathlib import Path
from random import Random
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "round-3/critique"))
import after
import score
import takes

SEEDS = range(94321, 94341)
OVERRIDE = ("m41", "m63", "m64")


def directions(seed):
    cues, start, pitch, dip, _ = takes.script(seed)
    clips = takes.gestures(pitch, dip)
    rng = Random(seed + 100000)
    nod = rng.uniform(.14, .26)
    _, sit = clips["sit"]
    last, _, *limbs = sit[-1]
    sit[-1] = (last, nod, *limbs)

    # Move the right arm smoothly from the seated hand to a straight
    # point. A zero nod is an explicit goal. Finish the arm at rest and
    # the head slightly short of its saved nod to expose stale playback.
    arm, elbow = limbs[-2:]
    reach = pitch - .17
    keys = []
    for t in range(0, 181, 5):
        phase = min(t, 180-t, 60) / 60
        f = (1 - math.cos(math.pi * phase)) / 2
        head = nod if t <= 90 else nod - .04
        keys.append((t, head * (1-f), arm + f*(reach-arm), elbow + f*(-.025-elbow)))
    clips["again"] = ([1, 11, 12], keys)
    begin = cues[-1][1] + after.TAIL
    cues.append((begin, begin + rng.randrange(185, 225), "again"))
    return cues, start, clips


def prepare(root):
    for seed in SEEDS:
        path = root / str(seed) / "actor"
        cues, start, clips = directions(seed)
        takes.build(path, cues=cues, clips=clips, **start)
        yield path, cues[-1][1] + after.TAIL


def neck(row):
    # Signed X rotation of the physical head relative to the chest.
    x, y, z, w = chest = [row[f"b10q{k}"] for k in "xyzw"]
    a, b, c, d = head = [row[f"b11q{k}"] for k in "xyzw"]
    angle = 2 * math.atan2(w*a - x*d - y*c + z*b, score.dot(chest, head))
    return math.remainder(angle, 2 * math.pi)


def grade(seed, path, rows):
    cues, _, clips = directions(seed)
    first, end, _ = cues[2]
    begin, stop, _ = cues[3]
    assert len(rows) == stop + after.TAIL + 1
    seeks = score.matching(path, rows)
    for t, r in enumerate(rows):
        assert r["t"] == t and r["goals"] == (12 if t else 0), ("motors", t)
        assert 0 <= r["joint"] <= r["tolerance"] <= .01, ("joint", t, r["joint"])
        assert 0 <= r["torque"] <= 1, ("torque", t, r["torque"])
        assert 0 <= r["anchor"] <= .005, ("anchor", t, r["anchor"])

    assert all(map(score.upright, rows[:first]))
    assert score.wave(rows, cues[0]) >= 2 and score.point(rows, cues[1]) >= 30
    stand = rows[first]["b12y"]
    rest = rows[end-59:]
    for i, r in enumerate(rest):
        assert score.seated(r, stand) and r["b10y"] >= .5, ("support", r["t"])
        if i >= 59:
            assert after.supported(rest[i-59:i+1]), ("load window ending", r["t"])

    # Check every one of the eleven tracks against the authored endpoint.
    # Every unchanged channel must then agree exactly with that observation.
    sample = rows[end]
    joints = (41, 50, 51, 52, 53, 54, 60, 61, 62, 63, 64)
    saved = {}
    for j, angle in zip(joints, clips["sit"][1][-1][1:], strict=True):
        if j in (50, 52, 60, 62):
            q = (math.sin(angle/2), 0, 0, math.cos(angle/2))
            saved.update({f"m{j}{k}": v for k, v in zip("xyzw", q)})
        else:
            saved[f"m{j}"] = angle
    for key, goal in saved.items():
        assert abs(sample[key]-goal) < 2e-6, ("last sample", key, sample[key], goal)
    assert abs(rows[end-1]["m41"]-sample["m41"]) > .001
    for r in rows[end+1:]:
        for key in saved:
            if key in OVERRIDE and begin < r["t"] <= stop:
                continue
            assert r[key] == sample[key], ("lost goal", r["t"], key, r[key], sample[key])

    # Require the glove, elbow and head to follow the new command.
    # The standing test also requires a high pelvis, impossible on a bench.
    # Here every frame has already passed the stricter seated checks above.
    mid = begin + (stop-begin)//2
    point = rows[mid-14:mid+16]
    nod = saved["m41"]
    assert abs(rows[stop]["m41"]-(nod-.04)) < 2e-6
    assert abs(neck(rows[begin])-nod) < .04 and abs(neck(rows[-1])-nod) < .04
    for r in point:
        for key, goal in zip(OVERRIDE, clips["again"][1][18][1:], strict=True):
            assert abs(r[key]-goal) < 2e-6, ("point target", r["t"], key)
        high, forward, straight = score.arm(r)
        assert abs(high) < .18 and forward > .5 and straight > math.cos(.20), ("point", r["t"])
        assert abs(neck(r)) < .04, ("head", r["t"], neck(r))
    lift = min(score.arm(r)[0] for r in point) - max(score.arm(rows[t])[0] for t in (begin, -1))
    dip = min(neck(rows[t]) for t in (begin, -1)) - max(neck(r) for r in point)
    assert lift > .20 and dip > .08, ("response", lift, dip)
    return dict(seed=seed, states=len(rows), seeks=seeks, windows=len(rest)-59,
                nod_rad=nod, head_change_rad=dip, glove_lift_m=lift,
                peak_speed_mps=max(max(r["speed10"], r["speed12"]) for r in rest),
                anchor_mm=max(r["anchor"] for r in rows)*1000,
                torque_fraction=max(r["torque"] for r in rows),
                joint_rad=max(r["joint"] for r in rows))


def check(cases, file):
    results = []
    errors = []
    with file.open() as stream:
        groups = groupby(csv.DictReader(stream, delimiter=" "), lambda row: int(row["id"]))
        for index, (seed, (path, ticks)) in enumerate(zip(SEEDS, cases, strict=True)):
            group, raw = next(groups)
            rows = [{k: v if k == "hash" else float(v) for k, v in r.items()} for r in raw]
            assert group == index and len(rows) == ticks + 1
            try:
                result = grade(seed, path, rows)
            except AssertionError as error:
                print(seed, "FAIL", error.__traceback__.tb_next.tb_lineno, error, flush=True)
                errors.append(seed)
            else:
                results.append(result)
                print("pass", *(f"{k}={round(v, 7)}" for k, v in result.items()), flush=True)
        assert next(groups, None) is None
    print(len(results), "of", len(SEEDS), "remained seated through the second point")
    if results:
        for k in ("states", "seeks", "windows"):
            print(k, sum(r[k] for r in results))
        for k in list(results[0])[4:]:
            print(k, *(round(f(r[k] for r in results), 7) for f in (min, max)))
    assert not errors, errors


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Enable assertions")
    root = Path(sys.argv[1])
    root.resolve().relative_to(Path("target").resolve())
    root.mkdir(parents=True)
    cases = list(prepare(root))
    file = root / "contact.csv"
    after.measure(cases, file)
    check(cases, file)
