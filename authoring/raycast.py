"""Reproduce a rule's surface query in the player at a verified picture."""
from math import isfinite

from .evidence import frames, timeline_cues
from .index import lines
from .project import require
from .trace import recorded


def coordinates(words):
    values = list(map(float, words))
    require(all(map(isfinite, values)), "Nonfinite raycast measurement")
    return values


def measurement(output, row):
    results = [line.split() for line in output.splitlines() if line.startswith("raycast ")]
    require(len(results) == 1, "Expected one raycast result")
    fields = results[0]
    require(fields[1:3] == [str(row["tick"]), row["hash"]],
            "Raycast replay differs from the recorded picture")
    require(len(fields) >= 10, "Incomplete raycast result")
    result = dict(origin=coordinates(fields[3:6]), target=coordinates(fields[6:9]), hit=None)
    if fields[9:] == ["miss"]:
        return result
    require(len(fields) >= 21 and fields[9] == "hit" and fields[18] in ("static", "dynamic"),
            "Invalid raycast hit")
    shape = fields[19]
    require({"ball": 1, "box": 3, "capsule": 2}.get(shape) == len(fields)-20,
            "Invalid raycast shape")
    distance, *vectors = coordinates(fields[11:18])
    require(distance >= 0, "Negative raycast distance")
    result["hit"] = dict(id=int(fields[10]), distance=distance,
                         point=vectors[:3], normal=vectors[3:], kind=fields[18],
                         shape=shape, dimensions=coordinates(fields[20:]))
    return result


def authored(game, level, body):
    """Source locations are hints. A rule can create or replace a body."""
    path = game.worlds[level]
    locations = {}
    for line, (field, *_) in lines(path, world=True):
        key, _, name = field.partition(".")
        if key == str(body) and name in ("body", "shape", "position", "rotation", "model", "collision"):
            locations[name] = line
    if "body" in locations:
        return dict(file=path.relative_to(game.root).as_posix(), lines=locations)
    return None


def raycast(project, case, at, origin, target, ignore=None, baseline=None):
    with recorded(project, case, baseline) as (game, stream, meta):
        spec = game.cases[case]
        require(0 <= at <= spec["ticks"], "Requested picture exceeds the recording")
        row = next((r for r in frames(stream, timeline_cues(game, spec)) if r["tick"] == at), None)
        require(row is not None, "Missing raycast picture in trace")
        stage = spec.get("stage")
        args = ["--inputs", game.local(spec["inputs"]), "--from", str(at),
                "--origin", origin, "--target", target]
        if stage:
            args += ["--levels", game.local(stage+".levels")]
        if ignore is not None:
            args += ["--ignore", ignore]
        proc = game.run("raycast", args, stage, capture_output=True, text=True, timeout=300)
        result = measurement(proc.stdout, row)
        if hit := result["hit"]:
            hit["authored"] = authored(game, row["level"], hit["id"])
        return dict(case=case, at=at, stage=row["level"], local=row["local"], hash=row["hash"],
                    stamp=meta["stamp"], baseline=baseline, ignore=list(map(int, ignore.split(","))) if ignore else [],
                    **result)
