"""Compare different inputs on the same game clock, then optionally film both outcomes."""
from collections import deque
from contextlib import nullcontext
from pathlib import Path
import math
import re
import tempfile

from . import evidence
from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .trace import actions, fingerprint


def observation(row, names):
    values = {}
    for key in names:
        if key in row["values"]:
            number = float(row["values"][key])
            require(math.isfinite(number), f"Nonfinite observation for {key}")
            values[key] = number
    return dict(level=row["level"], local=row["local"], values=values,
                sounds=[s["name"] for s in row["sounds"]], state=row["hash"], controls=None)


def changes(streams, hashes, before, after, names):
    """Picture n precedes input tick n. Raw input in trace row n produced that picture."""
    shared = min(map(len, hashes))-1
    window = deque(maxlen=before+after+1)
    fork = first_state = decision = None
    changed = states = 0
    transitions = 0
    later = []
    previous = None
    players = set()
    rows = zip(*streams)
    for n in range(shared+1):
        pair = next(rows, None)
        require(pair and all(row["tick"]==n and row["hash"]==tape[n] for row,tape in zip(pair, hashes)),
                f"Incomplete trace or state mismatch at picture {n}")
        if n:
            left, right = (actions(row["raw"]) for row in pair)
            if fork is None or n-1 <= fork+after:
                window[-1]["left"]["controls"] = left
                window[-1]["right"]["controls"] = right
            if left != right:
                changed += 1
                players.update(int(key.split(":")[0]) for key in evidence.differences(left, right))
                if fork is None:
                    fork = n-1
                    decision = dict(tick=fork, state=hashes[0][fork], left=left, right=right)
            if previous is not None and (left,right) != previous:
                transitions += 1
                if len(later)<8:
                    later.append(dict(tick=n-1,left=left,right=right))
            if fork is not None:
                previous = left,right
        if hashes[0][n] != hashes[1][n]:
            require(fork is not None, f"State diverged before any input change at picture {n}")
            if first_state is None:
                first_state = n
            states += 1
        if fork is None or n <= fork+after:
            window.append(dict(picture=n, left=observation(pair[0], names), right=observation(pair[1], names)))
            if fork is None and len(window) > before+1:
                window.popleft()
    require(fork is not None, "No input difference in the shared ticks of these recordings")
    frames = list(window)
    stats = dict(decision=decision, shared_ticks=shared, changed_ticks=changed, players=sorted(players),
                 prefix_states=first_state if first_state is not None else shared+1,
                 first_state_change=first_state, changed_states=states,
                 later_input_changes=dict(count=transitions,samples=later,truncated=transitions>len(later)),
                 start=frames[0]["picture"], end=frames[-1]["picture"], values={})
    for key in names:
        summary = {}
        for side in ("left","right"):
            readings = [(f[side]["values"][key], f["picture"]) for f in frames if key in f[side]["values"]]
            summary[side] = None
            if readings:
                low, high = (op(readings, key=lambda x:x[0]) for op in (min,max))
                summary[side] = dict(count=len(readings), min=low[0], min_at=low[1], max=high[0], max_at=high[1])
        require(summary["left"] or summary["right"], f"Missing value {key} throughout the comparison window")
        first = next((f for f in frames if
                      f["left"]["values"].get(key) != f["right"]["values"].get(key)), None)
        summary["first_change"] = first["picture"] if first else None
        if first:
            summary["at_change"] = {side:first[side]["values"].get(key) for side in ("left","right")}
        stats["values"][key] = summary
    return stats, frames


def replay_diff(game, case, other, before=120, after=330, values="", out=None):
    require(case in game.cases and other in game.cases and case != other, "Choose two distinct recordings")
    require(type(before) is type(after) is int and before >= 0 and after >= 1 and before+after <= 900,
            "Use nonnegative before and positive after covering up to 900 ticks")
    names = values.split(",") if values else []
    require(len(names)==len(set(names))<=8 and all(re.fullmatch(r"[a-z0-9_]{1,128}", k) for k in names),
            "Use up to eight distinct comma-separated value names")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root), "Export outside the project")
    files, engine = inventory(game.root), digest(game.engine)
    with (destination(out) if out is not None else nullcontext()) as folder, tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        copy_source(game.root, tmp/"game")
        require(inventory(tmp/"game") == files, "Game changed while copying")
        copy = Project(tmp/"game", engine=game.engine)
        a,b = copy.cases[case],copy.cases[other]
        require(a.get("stage")==b.get("stage"), "Choose recordings of the same campaign or stage")
        report = dict(title=copy.data["title"], source=fingerprint(files), engine=engine, stage=a.get("stage"))
        hashes = []
        sounds = []
        for side, key in (("left",case),("right",other)):
            path = tmp/side
            path.mkdir()
            result, tape, emitted = evidence.replay(copy,key,path,details=True,report_time=True)
            hashes.append(tape)
            sounds.append(emitted)
            report[side] = {k:result[k] for k in ("case","passed","result","score","report_picture","hash")}
            report[side]["recording_ticks"] = result["ticks"]
            report[side]["inputs"] = digest(copy.local(copy.cases[key]["inputs"]))
        timeline = evidence.timeline_cues(copy,a)
        with (tmp/"left/trace").open() as left, (tmp/"right/trace").open() as right:
            streams = [evidence.frames(f,timeline) for f in (left,right)]
            stats, frames = changes(streams, hashes, before, after, names)
        report.update(stats)
        decision = report["decision"]["tick"]
        common = [[s for s in track if report["start"]<=s["picture"]<=decision] for track in sounds]
        require(common[0]==common[1],"Audio cues diverged before the first input difference")
        index = evidence.SoundIndex()
        for cue in common[0]:
            index.add(cue["cue"],cue["picture"],cue["decision_tick"])
        report["shared_lead_in_sounds"] = index.summary(limit=16,response=decision)
        if folder is not None:
            from .replay_view import export
            export(copy, report, frames, folder)
            write_json(folder/"report.json",report)
        require(inventory(game.root)==files==inventory(copy.root) and digest(game.engine)==engine,
                "Game or engine changed during comparison")
    return report
