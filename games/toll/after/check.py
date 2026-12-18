"""Audit two private copies of The Last Toll with one opacity-capable Auteur engine."""
import argparse
import array
import csv
import hashlib
import json
import math
import os
from pathlib import Path
import shutil
import subprocess as sp
import sys
import tempfile
import wave
from collections import Counter
from contextlib import ExitStack


# Rig measurements in local metres. Each sample is a point, including the mace head.
TARGETS = ("100@0,.24,0", "101@0,.1,0", "200@0,.38,0", "201@0,.16,0",
           "113@0,0,-.8", "213@0,0,-2.16")
THROUGH_PLAYER = (TARGETS[2], TARGETS[3], TARGETS[5], "704@0,0,0", "412@0,0,0", "413@0,0,0")
CAMERA = {"camd", "camb"}
ROUTES = {"cut", "ring", "rush", "early", "late"}


def require(ok, why):
    if not ok:
        raise RuntimeError(why)


def digest(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def command(root, *args):
    return sp.run(args, cwd=root, stdout=sp.PIPE, check=True, text=True, timeout=180).stdout


def pillars(scene):
    rows = dict(line.split(" ", 1) for line in scene.splitlines() if " " in line)
    piers = {}
    for key, name in rows.items():
        if key.endswith(".opacity") and name.startswith("pier"):
            owner = key.partition(".")[0]
            x, _, z = map(float, rows[owner + ".position"].split())
            require(piers.setdefault(name, (x, z)) == (x, z), name)
            mount = name.removeprefix("pier")
            pos = rows[rows[mount + ".mount"] + ".position"].split()
            require(rows[mount + ".model"] == "art/plinth.gltf" and
                    (float(pos[0]), float(pos[2])) == (x, z),
                    f"{name} must keep its own visible footing")
    require(len(piers) == 6, "missing court columns")
    return piers


def no_mask(copy, original):
    shutil.copytree(original, copy, ignore=shutil.ignore_patterns(".auteur", ".git"))
    path = copy / "scene.world"
    lines = path.read_text().splitlines(True)
    keep = [line for line in lines if ".opacity pier" not in line]
    require(len(lines) - len(keep) == 12, "missing coverage bindings")
    path.write_text("".join(keep))


def replay(engine, name, case, src, tmp, log, control=False):
    pre = ["scene.world", "--levels", "game.levels", "--rules", "rules", "--inputs", case["inputs"],
           "--ticks", str(case["ticks"])]
    if not control:
        out = command(src, engine, "run", *pre, "--hashes", log,
                      "--trace", tmp / "play", "--mix", tmp / "mix")
        for marker in case["require"]:
            require(marker in out, f"{name} missing {marker}")
    command(src, engine, "framing", *pre, "--target", "body:" + TARGETS[0],
            "--also", " ".join("body:" + t for t in TARGETS[1:]), "--only", "701:1599",
            "--reach", "24", "--margin", ".08", "--out", tmp / "rays")
    if not control:
        command(src, engine, "framing", *pre, "--target", "body:" + THROUGH_PLAYER[0],
                "--also", " ".join("body:" + t for t in THROUGH_PLAYER[1:]), "--only", "100:115",
                "--reach", "24", "--margin", ".08", "--out", tmp / "overlap")
        return [s for s in out.splitlines() if s.startswith(("sound ", "checkpoint ", "won ", "outcome "))]


def pose(row):
    return " ".join(row[k] for k in ("view", "x", "y", "z", "tx", "ty", "tz", "fov"))


def obstruction(row, j):
    suffix = "_" + str(j) if j else ""
    require(int(row["parts" + suffix]) > 0, "missing mesh evidence")
    return row["state" + suffix] != "sample" or row["rays" + suffix].split(",")[7] != "."


def probe(row, front, values, n, peaks, prev):
    if values["stage"] != "2":
        return None
    n["duel"] += 1
    t = int(row["tick"])
    eye = tuple(float(row[k]) for k in ("x", "y", "z"))
    axis = tuple(float(row["t" + k]) - x for k, x in zip(("x", "y", "z"), eye))
    length = math.hypot(*axis)
    axis = [a / length for a in axis]
    fov = float(row["fov"])
    measures = {"fov_deg": fov, "abs_pitch_deg": abs(math.degrees(math.asin(axis[1])))}
    n["arm_under_1m"] += float(values["camd"]) < 1
    if prev:
        dot = sum(a * b for a, b in zip(prev[1], axis))
        measures.update(step_m=math.dist(prev[0], eye), turn_deg=math.degrees(math.acos(min(1, max(-1, dot)))),
                        change_deg=abs(prev[2] - fov))
        n["step_over_60cm"] += measures["step_m"] > .6
        n["turn_over_6deg"] += measures["turn_deg"] > 6
        n["fov_change_over_2.25deg"] += measures["change_deg"] > 2.25
    for k, x in measures.items():
        if k not in peaks or x > peaks[k][0]:
            peaks[k] = (x, t)
    mask = [obstruction(row, j) for j in range(len(TARGETS))]
    overlap = [obstruction(front, j) for j in range(len(THROUGH_PLAYER))]
    ys = []
    for j in range(len(TARGETS)):
        suffix = "_" + str(j) if j else ""
        ys.append(float(row["v" + suffix]) if row["v" + suffix] != "-" else -1)
    n["player_lost"] += any(mask[:2])
    n["keeper_lost_all"] += any(mask[2:4])
    kind, age = int(values["kind"]), float(values["ba"])
    # The seal chase and refocus deliberately turn away from the keeper.
    if kind not in (4, 6):
        n["engaged"] += 1
        n["hood_lost"] += mask[1]
        n["keeper_head_lost"] += mask[3]
        n["keeper_chest_lost"] += mask[2]
        n["sword_lost"] += mask[4]
        n["mace_lost"] += mask[5]
        n["edge"] += ys[0] > .8 or ys[0] < .24 or ys[1] > .77 or ys[3] < .14
        n["either_lost"] += any(mask[:4])
        n["either_lost_including_player"] += any(mask[:4]) or any(overlap[:2])
        n["keeper_head_lost_including_player"] += mask[3] or overlap[1]
    if kind == 4 and age >= 44 and int(values["links"]):
        n["tracking_seal"] += 1
        n["seal_outside_or_behind_player"] += overlap[4+int(values["goal"])]
    if (kind == 2 and age < 80 and values["votive"] == "0" and
            math.hypot(float(values["x"])+2.4, float(values["z"])-5.52) <= 2.343):
        n["near_lit_knot"] += 1
        n["knot_outside_or_behind_player"] += overlap[3]
    if (kind == 1 and age <= 74) or (kind == 2 and age <= 80):
        n["attack"] += 1
        n["attack_mace_lost"] += mask[5]
        n["attack_mace_lost_including_player"] += mask[5] or overlap[2]
        n["attack_mace_high"] += ys[5] < .14
    return eye, axis, fov


def read_play(stack, directory, kind):
    return csv.DictReader(stack.enter_context((directory / kind).open()), delimiter="\t")


def values(row):
    return dict(word.split("=", 1) for word in row["values"].split())


def compare(paths, name, case, logs, piers):
    counts, peaks, previous = [Counter() for _ in paths], [{} for _ in paths], [None] * 3
    motion, fades, changed = Counter(), Counter(), Counter()
    last_steps, first, added = {}, {}, set(piers) | {"overlook", "headroom"}
    hashes = [p.read_text().splitlines() for p in logs]
    duration = case["ticks"] + 1
    require(all(len(h) == duration for h in hashes), "short state log")
    with ExitStack() as stack:
        traces = [read_play(stack, p, "play") for p in paths[:2]]
        views = [read_play(stack, p, "rays") for p in paths]
        actors = [read_play(stack, p, "overlap") for p in paths[:2]]
        mixes = [stack.enter_context(wave.open(str(p / "mix" / "timeline.wav"))) for p in paths[:2]]
        for m in mixes:
            require((m.getnchannels(), m.getframerate(), m.getsampwidth(), m.getnframes()) ==
                    (2, 48000, 2, 800 * duration), "incomplete stereo mix")
        for tick, (before, after, old_actor, actor, *rows) in enumerate(zip(*traces, *actors, *views, strict=True)):
            where = f"{name} {tick}"
            for j, trace in enumerate((before, after)):
                front = (old_actor, actor)[j]
                require(pose(front) == trace["view"] and front["hash"] == trace["hash"]
                        and str(tick) == front["tick"], "actor replay " + where)
                require(pose(rows[j]) == trace["view"] and rows[j]["hash"] == trace["hash"]
                        and str(tick) == rows[j]["tick"] == trace["tick"]
                        and f"{tick} {trace['hash']}" == hashes[j][tick], "replay " + where)
            require(pose(rows[2]) == pose(rows[1]) and rows[2]["hash"] == rows[1]["hash"]
                    and rows[2]["tick"] == str(tick), "control changed " + where)
            for k in before.keys() - {"hash", "state", "view", "values"}:
                require(before[k] == after[k], f"{k} changed on {where}")
            a, b = values(before), values(after)
            require(len(a) == 169 and b.keys() == a.keys() | added, "unexpected fields " + where)
            diff = {k for k in a if a[k] != b[k]}
            require(diff <= CAMERA, f"gameplay changed at {where} {diff}")
            changed.update(diff)
            for j, q in enumerate(rows):
                previous[j] = probe(q, actor if j else old_actor, b if j else a, counts[j], peaks[j], previous[j])
            old, new = (m.readframes(800) for m in mixes)
            if old != new:
                require(before["view"] != after["view"], "unexplained PCM change " + where)
                first.setdefault("pcm", tick)
                motion["changed_stereo_blocks"] += 1
            if before["view"] != after["view"]:
                require(a["stage"] not in ("0", "1", "5", "6"), "approach or story changed " + where)
                first.setdefault("view", tick)
                motion["changed_views"] += 1
            samples = array.array("h", new)
            if sys.byteorder == "big":
                samples.byteswap()
            motion["peak_pcm"] = max(motion["peak_pcm"], max(samples), -min(samples))
            _, ex, ey, ez, lx, _, lz, _ = map(float, after["view"].split())
            for key, (x, z) in piers.items():
                step = int(float(b[key]) * 16 + .5)
                require(0 <= step <= 16, where)
                if step != 16:
                    first.setdefault("partial_or_clear", tick)
                    dx, dz = x - float(b["x"]), z - float(b["z"])
                    yaw = float(b["yaw"])
                    require(dz * math.cos(yaw) - dx * math.sin(yaw) > 0
                            and dx * (ex - lx) + dz * (ez - lz) > 0, "front cover changed " + where)
                    # A second check in gameplay space. Leave all shelter
                    # between the actors visible over these specific inputs.
                    kx, kz = float(b["bx"]) - float(b["x"]), float(b["bz"]) - float(b["z"])
                    u = max(0, min(1, (kx*dx+kz*dz) / (kx*kx+kz*kz+1e-7)))
                    require(math.hypot(dx-kx*u, dz-kz*u) >= (.86 if z < -9 else .78) + .08,
                            "cover between actors changed " + where)
                if b["stage"] == "2":
                    change = abs(step - last_steps.get(key, 16))
                    motion["full_to_empty_or_back"] += change == 16
                    motion["changed_coverage"] += change > 0
                    inside = .75 <= ey <= 2.37 and math.hypot(x - ex, z - ez) < .53
                    if inside:
                        require(step == 0, "occupied lens " + where)
                    motion["overlap"] += inside
                    motion["cleared"] += step == 0
                    motion["partial"] += 0 < step < 16
                    fades[key] = fades[key] + 1 if 0 < step < 16 else 0
                    motion["max_partial_run"] = max(fades[key], motion["max_partial_run"])
                last_steps[key] = step
        require(tick + 1 == duration, "short trace " + name)
    require(a["won"] == b["won"] == "1", "outcome " + name)
    return dict(states=duration, first=first, changes=changed, measured=motion,
                **{label: dict(counts=c, peaks=p) for label, c, p in
                   zip(("original", "proposed", "solid"), counts, peaks)})


def verdict(runs):
    total = {}
    for v in ("original", "proposed", "solid"):
        totals = Counter()
        for run in runs.values():
            totals.update(run[v]["counts"])
        total[v] = dict(totals)
    old, new = total["original"], total["proposed"]
    require(old["duel"] == new["duel"] > 0, "missing duel coverage")
    for name, run in runs.items():
        p, motion = run["proposed"]["peaks"], run["measured"]
        for key, budget in {"step_m": .60, "turn_deg": 6, "change_deg": 2.25, "fov_deg": 84,
                            "abs_pitch_deg": 36}.items():
            require(p[key][0] <= budget, f"{name} {key} {p[key]}")
        require(motion["max_partial_run"] <= 4 and motion["full_to_empty_or_back"] == 0
                and 0 < motion["peak_pcm"] < 32767, name)
    require(new["player_lost"] == new["edge"] == 0, "player or edge framing")
    if set(runs) != ROUTES:
        return total
    require(sum(r["states"] for r in runs.values()) == 29420 and new["duel"] == 17794,
            "missing replay coverage")
    require(new["knot_outside_or_behind_player"] == 0, "the prayer knot moved behind the player")
    require(new["seal_outside_or_behind_player"] <= old["seal_outside_or_behind_player"], "lost seal")
    require(new["either_lost"] <= old["either_lost"] / 5, "limited improvement on both subjects")
    require(new["attack_mace_high"] <= old["attack_mace_high"] / 10, "wave gesture too high")
    require(total["solid"]["player_lost"] > 100, "no evidence that the binding helps")
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("original", type=Path)
    parser.add_argument("proposed", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--case", choices=sorted(ROUTES), help="only one take, without aggregate thresholds")
    parser.add_argument("--controls", type=Path, help="frozen evidence/controls, read only")
    opt = parser.parse_args()
    engine = Path(os.environ["AUTEUR_ENGINE"]).resolve()
    src, dst, out = (p.resolve() for p in (opt.original, opt.proposed, opt.out))
    out.mkdir()
    for k in ("auteur.json", "game.levels", "play.keys"):
        require((src / k).read_bytes() == (dst / k).read_bytes(), k)
    cases = json.loads((src / "auteur.json").read_text())["cases"]
    require(set(cases) == ROUTES, "expected the five original takes")
    piers = pillars((dst / "scene.world").read_text())
    runs = {}
    with tempfile.TemporaryDirectory(dir=out) as folder:
        solid = Path(folder) / "control"
        no_mask(solid, dst)
        for name, case in cases.items():
            if opt.case and name != opt.case:
                continue
            take = case["inputs"]
            require((src / take).read_bytes() == (dst / take).read_bytes(), name)
            with tempfile.TemporaryDirectory(dir=out) as place:
                dirs = [Path(place) / k for k in ("original", "proposed", "solid")]
                logs = [out / f"{name}-{p.name}.hashes" for p in dirs[:2]]
                calls = []
                for i, (root, tmp) in enumerate(zip((src, dst, solid), dirs)):
                    tmp.mkdir()
                    calls.append(replay(engine, name, case, root, tmp, logs[i] if i < 2 else None, i == 2))
                require(calls[0] == calls[1], name + " events or sounds")
                if opt.controls:
                    recorded = opt.controls / name
                    require((recorded / "hashes").read_bytes() == logs[0].read_bytes() and
                            (recorded / "take.log").read_bytes() == (src / take).read_bytes(), name + " source")
                data = compare(dirs, name, case, logs, piers)
                data.update(inputs_sha256=digest(src / take), sounds=sum(v.startswith("sound ") for v in calls[0]),
                            outcome=[s for s in calls[0] if not s.startswith("sound ")])
                runs[name] = data
                print(name, data["states"], data["proposed"]["peaks"], flush=True)
                for category in ("original", "proposed"):
                    keep = {k:v for k,v in data[category]["counts"].items() if
                            k.startswith("either_lost") or "including_player" in k or "behind_player" in k}
                    print(category, keep, flush=True)
    total = verdict(runs)
    info = dict(engine_sha256=digest(engine), recorded_inputs_checked=bool(opt.controls),
                all_takes=set(runs) == ROUTES, runs=runs, total=total)
    (out / "results.json").write_text(json.dumps(info, indent=2) + "\n")
    print(json.dumps(total, indent=2))


if __name__ == "__main__":
    main()
