"""Replay a fixed approach, vary response delay and preserve a held-input comparison."""
from collections import namedtuple
from concurrent.futures import ThreadPoolExecutor
from contextlib import nullcontext
import json
import math
from pathlib import Path
import re
import shutil
import tempfile

from . import evidence
from .project import Project, copy_source, destination, digest, inventory, require, write_json
from .trace import actions, fingerprint


_Plan = namedtuple("_Plan", "delay name tick stop take inputs")


def condition(text):
    """Match a discrete flag or counter. Do not silently round an observation."""
    name, _, number = text.partition("=")
    require(len(text) <= 128 and re.fullmatch(r"[a-z0-9_]+", name)
            and re.fullmatch(r"-?[0-9]+(?:\.[0-9]+)?", number) and math.isfinite(float(number)),
            "Use NAME=NUMBER for an exact game value, for example ready=1")
    return name, float(number)


def cue_test(text):
    kind, _, key = text.partition(":")
    require(0 < len(key) <= 256, "Choose a named cue")
    if kind == "panel":
        require(key.isascii() and key.isdecimal(), "Use panel:ID")

        def visible(row):
            require("panels" in row, "This engine lacks mounted panel observations")
            fields = row["panels"].split()
            require(len(fields) % 10 == 0, "Invalid panel observations")
            for i in range(0, len(fields), 10):
                if fields[i] == key:
                    x, y, w, h = map(float, fields[i+1:i+5])
                    if (float(fields[i+9]) > 0 and w > 0 and h > 0
                            and x < 640 and y < 360 and x+w > 0 and y+h > 0):
                        return True
            return False
        return visible
    if kind == "sound":
        return lambda row: any(sound["name"] == key for sound in row["sounds"])
    if kind == "control":
        return lambda row: key in row["controls"].split()
    if kind == "subtitle":
        return lambda row: row["subtitle"] == key
    if kind == "value":
        name, target = condition(key)
        return lambda row: name in row["values"] and float(row["values"][name]) == target
    raise ValueError("Choose panel:ID, control:NAME, sound:NAME, subtitle:TEXT or value:NAME=NUMBER")


def approach(table, cue, occurrence, key):
    """Picture t is visible before accepting the input for tick t."""
    test = cue_test(cue)
    active = False
    events = 0
    selected = None
    samples, readings = [], []
    with table.open() as stream:
        for row in evidence.frames(stream, {}):
            present = test(row)
            # Sounds are onsets even when the same cue plays on adjacent ticks.
            if present and (not active or not row["local"] or cue.startswith("sound:")):
                events += 1
                if events == occurrence:
                    selected = dict(picture=row["tick"], stage=row["level"], local=row["local"])
            active = present
            if row["tick"]:
                samples.append(actions(row["raw"]))
            readings.append(row["values"].get(key))
    require(selected is not None, f"Cue {cue} occurred on {events} occasions. Requested {occurrence}.")
    return selected, samples, readings


def replace(samples, seats, held, response, cue, start, end):
    for tick, raw in enumerate(samples):
        if cue <= tick < end:
            other = {k:v for k,v in raw.items() if k.partition(":")[0] not in seats}
            yield {**other, **(held if tick < start else response)}
        else:
            yield raw


def summary(verdict):
    """Keep normal case requirements separate from the response check."""
    return dict(passed=verdict["passed"], result=verdict["result"], score=verdict["score"],
                hash=verdict["hash"], missing=verdict["missing"],
                failed_physics=[k for k,v in verdict.get("physics",{}).items() if not v["passed"]],
                failed_tools=[r["tool"] for r in verdict.get("required",[]) if not r["passed"]])


def react(game, case, control, cue, expect, duration, end, start=0, step=1,
          occurrence=1, value=1, jobs=2, out=None, preview=False):
    spec = game.cases[case]
    controls = control.split(",")
    evidence.bound_controls(game, controls)
    cue_test(cue)
    key, target = condition(expect)
    require(all(type(i) is int for i in (start, end, duration, step, occurrence, value, jobs))
            and 0 <= start <= end <= spec["ticks"] and step >= 1 and duration >= 1,
            "Choose a nonnegative delay range, positive step and positive duration")
    require(1 <= occurrence <= spec["ticks"]+1 and 1 <= jobs <= 4 and -(2**31) <= value < 2**31,
            "Use a positive cue occurrence, 1–4 jobs and a signed 32-bit value")
    delays = range(start,end+1,step)
    require(len(delays) <= 32, "At most 32 delays. Increase step or shorten the range.")
    require(not preview or out is not None, "Use --preview with --out")
    if out is not None:
        require(not out.resolve().is_relative_to(game.root), "Export outside the project")
    seats = {name.split(":")[0] for name in controls}
    response = dict.fromkeys(controls, value) if value else {}
    files, engine = inventory(game.root), digest(game.engine)
    with (destination(out) if out is not None else nullcontext()) as export, tempfile.TemporaryDirectory() as work:
        tmp = Path(work)
        copy_source(game.root, tmp/"game")
        require(inventory(tmp/"game") == files, "Source changed before the reaction test")
        copy = Project(tmp/"game", engine=game.engine)
        original, states, _ = evidence.replay(copy, case, tmp, details=True, mounted=cue.startswith("panel:"))
        anchor, samples, baseline = approach(tmp/"trace", cue, occurrence, key)
        picture = anchor["picture"]
        require(picture+end+duration <= spec["ticks"], "Response would run past the end of the take")
        held = {k:v for k,v in (samples[picture-1] if picture else {}).items() if k.split(":")[0] in seats}
        anchor.update(cue=cue, occurrence=occurrence, hash=states[picture], held=held)

        def matches(v):
            return v is not None and float(v) == target

        def prepare(delay):
            ref = delay is None
            name = "held" if ref else f"delay-{delay}"
            tick = picture + (end if ref else delay)
            stop = tick + duration
            folder = tmp/name
            folder.mkdir()
            take = folder/"take.log"

            def inputs():
                return replace(samples, seats, held, held if ref else response, picture, tick, stop)

            take.write_text(f"# played with Auteur react: {spec['ticks']} ticks\n"
                            + "".join(evidence.input_changes(inputs())))
            return _Plan(delay, name, tick, stop, take, inputs)

        def run(item):
            delay,name,tick,stop,take,inputs=item
            ref=delay is None
            folder=take.parent
            verdict, replayed, _ = evidence.replay(copy, case, folder, inputs=take,
                                                   prepared=prepared.get(take))
            first = next((i for i,(a,b) in enumerate(zip(states,replayed,strict=True)) if a!=b),None)
            changed = 0
            first_input = None
            # Verify the full controls, including every other seat and the
            # return to the recording. Only examine values inside this trial.
            readings = []
            with (folder/"trace").open() as stream:
                frames = evidence.frames(stream, {})
                next(frames)
                for t,(sample,row) in enumerate(zip(inputs(), frames, strict=True)):
                    require(actions(row["raw"]) == sample, f"Controls differ at input {t}")
                    if sample != samples[t]:
                        changed += 1
                        if first_input is None:
                            first_input = t
                    if picture <= t < stop:
                        readings.append(row["values"].get(key))
            require(first is None or first_input is not None and first > first_input,
                    "State changed before the changed input")
            meta = dict(changed_samples=changed, first_input=first_input, first_state=first,
                        result=summary(verdict), input_sha256=digest(take), states_sha256=digest(folder/"states"))
            if export:
                meta.update(file=name+".log", hashes=name+".hashes")
                shutil.copyfile(take, export/meta["file"])
                shutil.copyfile(folder/"states", export/meta["hashes"])
            if ref:
                meta["check"] = stop
                return meta, readings, replayed
            require(replayed[:tick+1] == still_states[:tick+1], "State changed before the response")
            check = readings[-1]
            without = still_values[stop-picture-1]
            first_hit = next((tick+1+i for i,v in enumerate(readings[delay:]) if matches(v)), None)
            return dict(meta, delay=delay, start=tick, check=stop, observed=check,
                        held=without, original=baseline[stop], first_hit=first_hit,
                        matched=matches(check), held_matched=matches(without))

        plans = [prepare(delay) for delay in (None, *delays)]
        prepared = evidence.prepare_trials(copy, case, tmp, [plan.take for plan in plans], jobs)
        still, still_values, still_states = run(plans[0])
        with ThreadPoolExecutor(max_workers=jobs) as pool:
            trials = list(pool.map(run, plans[1:]))
        require(any(row["observed"] is not None for row in trials), f"No tested endpoint contains {key}")
        if preview:
            from .reaction_view import illustrate
            illustrate(copy, spec, tmp, export, anchor, trials, jobs)
        require(inventory(game.root) == inventory(copy.root) == files and digest(game.engine)==engine,
                "Source or engine changed during the reaction test")
        report = dict(case=case, stage=spec.get("stage"), source=fingerprint(files), engine=engine,
                      input_sha256=files[spec["inputs"]], ticks=spec["ticks"], cue=anchor,
                      seats=sorted(seats), control=control, value=value, expect=expect, duration=duration,
                      start=start, end=end, step=step, jobs=jobs, original=summary(original),
                      held=still, trials=trials, matches=[row["delay"] for row in trials if row["matched"]],
                      gained=[r["delay"] for r in trials if r["matched"] and not r["held_matched"]],
                      lost=[r["delay"] for r in trials if not r["matched"] and r["held_matched"]])
        if export:
            write_json(export/"report.json", report)
            template = Path(__file__).with_suffix(".html").read_text(encoding="utf-8")
            payload = json.dumps(report, allow_nan=False, separators=(",",":")).replace("<","\\u003c")
            (export/"index.html").write_text(template.replace("__REACTION_DATA__",payload),encoding="utf-8")
        return report
