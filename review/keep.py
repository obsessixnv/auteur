#!/usr/bin/env python3
"""Preserve a playable intention through a handoff, using ordinary UE takes."""

import hashlib
import itertools
import json
import math
import re
import shutil
import tempfile
from pathlib import Path

BOOK = Path("Auteur/Direction")
STANDARD = ("keys.txt", "tape.txt", "samples.jsonl", "trace.tsv")


def need(test, msg):
    if not test:
        raise ValueError(msg)


def sha(p):
    with p.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, result):
    path.write_text(json.dumps(result, allow_nan=False, indent=2, ensure_ascii=False) + "\n")


def key(s):
    need(re.fullmatch(r"[a-z][a-z0-9_-]{0,62}", s), f"Use a short lower-case identifier, got {s}")
    return s


def receipt(path):
    path = Path(path).resolve()
    meta = json.loads((path / "receipt.json").read_text())
    need(meta["format"] == 1 and meta["hz"] == 60, "Unsupported take")
    need(isinstance(meta["steps"], int) and 1 <= meta["steps"] <= 18000, "Invalid take length")
    need(set(STANDARD) <= set(meta["files"]), "Missing measurements")
    for f in (
        STANDARD
        + (("take.mp4",) if meta["frames"] else ())
        + (("mix.wav",) if meta.get("audio") else ())
    ):
        p = path / f
        need(p.is_file() and sha(p) == meta["files"].get(f), f"Evidence changed or missing: {p}")
    with (path / "samples.jsonl").open() as stream:
        samples = [json.loads(line) for line in stream]
    need(
        len(samples) == meta["steps"] and all(r["tick"] == i for i, r in enumerate(samples)),
        "Interrupted timeline",
    )
    need([r["tick"] for r in samples if "image" in r] == meta["frames"], "Capture index changed")
    return path, meta, samples


def flatten(row):
    d = dict(row["read"])
    for name, p in row["pose"].items():
        for axis, v in p.items():
            d[name + "." + axis] = v
    for name, p in row["pose"].items():
        if name != "eye" and "eye" in row["pose"]:
            d[name + ".distance"] = round(
                math.dist([p[k] for k in "xyz"], [row["pose"]["eye"][k] for k in "xyz"]), 4
            )
    for name, p in row.get("sight", {}).items():
        for axis, v in p.items():
            d[name + ".sight." + axis] = v
    for k in ("tick", "dt"):
        d.pop(k, None)
    return d


def tracks(rows):
    vals = [flatten(r) for r in rows]
    return {k: [d.get(k) for d in vals] for k in sorted(set().union(*(row.keys() for row in vals)))}


def edges(xs):
    return [(t, x) for t, x in enumerate(xs) if t == 0 or x != xs[t - 1]]


def changes(xs, limit=10):
    k = edges(xs)
    valid = [x for x in xs if x is not None]
    if not valid:
        return "absent"
    if len(k) > limit and all(type(x) in (float, int) for x in valid):
        return f"{min(valid):.3f}…{max(valid):.3f}  last {xs[-1]}  ({len(valid)}/{len(xs)})"
    cells = [f"{t}→{x}" for t, x in k[:limit]]
    if len(k) > limit:
        cells.append(f"… {len(k) - limit} more")
    return " ".join(cells)


def describe(take):
    path, meta, rows = take
    print(f"{path.name} · {len(rows)} ticks · {len(meta['frames'])} pictures")
    print(
        "Buttons",
        changes(
            [
                " ".join(key + ("+" if down else "-") for key, down, handled in r["keys"])
                for r in rows
            ],
            16,
        ),
    )
    for k, xs in tracks(rows).items():
        if k.endswith((".pitch", ".yaw", ".roll")) and len(edges(xs)) == 1:
            continue
        print(f"{k:<23} {changes(xs)}")


def value(token):
    try:
        x = float(token)
    except ValueError:
        return token
    need(math.isfinite(x), "Expected a finite value")
    return x


def selector(expr):
    ch, sep, target = expr.partition("=")
    need(re.fullmatch(r"[a-z][a-z0-9_.]{0,96}", ch), f"Bad channel {ch}")
    return ch, value(target) if sep else None


class SightError(ValueError):
    def __init__(self, tick, reason):
        super().__init__(f"Tick {tick} · {reason}")
        self.tick = tick


def sight_rule(expr):
    anchor, sep, condition = expr.partition("@")
    need(
        sep and re.fullmatch(r"[a-z][a-z0-9_]{0,62}", anchor),
        "Use mark@signal=value for a sight check",
    )
    ch, wanted = selector(condition)
    need(wanted is not None, "A sight check needs a trigger value")
    return anchor, ch, wanted


def evidence(table, expr, limit):
    """Check all trigger ticks. Missing evidence is never a clear view."""
    anchor, ch, target = sight_rule(expr)
    need(
        math.isfinite(limit) and limit >= 0,
        "Maximum foreground distance must be finite and nonnegative",
    )
    need(ch in table, f"Missing measurement {ch}")
    probes = []
    for t, state in enumerate(table[ch]):
        if state is None:
            raise SightError(t, f"unknown value in {ch}")
        if state != target:
            continue
        prefix = anchor + ".sight."
        within = table.get(prefix + "within")
        gaps = table.get(prefix + "gap_cm")
        segment = dict(tick=t)
        if within is None or within[t] is None:
            segment["issue"] = f"capture {anchor} with --depth for this entire interval"
        elif not within[t]:
            segment["issue"] = f"{anchor} is outside the picture"
        elif gaps is None or gaps[t] is None or not math.isfinite(gaps[t]):
            segment["issue"] = f"no solid depth at {anchor}"
        else:
            segment["gap_cm"] = gaps[t]
            if gaps[t] > limit:
                segment["issue"] = (
                    f"surface {gaps[t]:.1f} cm in front of {anchor}, limit {limit:g} cm"
                )
        probes.append(segment)
    need(probes, f"No trigger for {expr}")
    return probes


def sight_check(table, expr, limit):
    probes = evidence(table, expr, limit)
    failure = next((x for x in probes if "issue" in x), None)
    if failure:
        raise SightError(failure["tick"], failure["issue"])
    return [max(x["gap_cm"] for x in probes)]


def sight_summary(table, expr, limit):
    probes = evidence(table, expr, limit)
    failed = [x for x in probes if "issue" in x]
    print(f"{expr} · {len(probes)} required frames · {len(failed)} outside budget or missing")
    for _, chunk in itertools.groupby(enumerate(failed), lambda r: r[1]["tick"] - r[0]):
        run = [x for i, x in chunk]
        print(f"  {run[0]['tick']}–{run[-1]['tick']} · " + run[0]["issue"])
    if not failed:
        print(f"Maximum gap {max(q['gap_cm'] for q in probes):.2f} cm")
    return int(bool(failed))


def measure(table, spec):
    name, mode, tol = spec
    if mode == "clear":
        return sight_check(table, name, tol)
    ch, target = selector(name)
    need(ch in table, f"Missing measurement {ch}")
    xs = table[ch]
    missing = next((i for i, x in enumerate(xs) if x is None), None)
    need(missing is None, f"{ch} missing at tick {missing}")
    need(
        isinstance(tol, (int, float)) and math.isfinite(tol) and tol >= 0,
        "Tolerance must be finite and nonnegative",
    )
    if mode in ("first", "last", "min", "max", "range", "samples"):
        need(target is None, "Use a plain channel for scalar checks")
        if mode == "first":
            return [xs[0]]
        if mode == "last":
            return [xs[-1]]
        if mode == "samples":
            return xs
        need(
            all(type(v) in (float, int) and math.isfinite(v) for v in xs),
            f"{ch} needs numeric values",
        )
        low = min(xs)
        high = max(xs)
        if mode == "min":
            return [low]
        if mode == "max":
            return [high]
        return [low, high]
    if mode == "order":
        need(target is None and tol == 0, "Order compares exact states")
        return [x for t, x in edges(xs)]
    need(target is not None, f"{mode} needs a trigger, for example lit=1")
    begins = []
    ends = []
    for i, x in edges(xs):
        if x == target:
            begins.append(i)
        elif len(begins) > len(ends):
            ends.append(i)
    need(begins, f"No trigger for {name}")
    if mode == "count":
        return [len(begins)]
    if mode == "starts":
        return begins
    need(len(begins) == len(ends), f"Extend the take to include the end of {name}")
    if mode == "ends":
        return ends
    if mode == "durations":
        return [b - a for a, b in zip(begins, ends)]
    raise ValueError("Unknown observation " + mode)


def specs(raw):
    result = []
    for expr, mode, tol in raw:
        t = float(tol)
        if mode == "clear":
            sight_rule(expr)
        else:
            selector(expr)
        need(math.isfinite(t) and t >= 0, "Tolerance must be finite and nonnegative")
        item = [expr, mode, t]
        need(item not in result, "Duplicate observation")
        result.append(item)
    return result


def short(values):
    return values if len(values) < 10 else values[:5] + [f"... ({len(values)} values)"]


def diff(before, after, tolerance):
    for i, (a, b) in enumerate(itertools.zip_longest(before, after, fillvalue=None)):
        if a == b:
            continue
        if type(a) in (int, float) and type(b) in (int, float) and abs(a - b) <= tolerance:
            continue
        return i, a, b
    return None


def same_tape(b, a):
    # Compare delivered time, inputs and total length, independent of the capture interval.
    return len(b) == len(a) and all(
        [ev[:2] for ev in r["keys"]] == [ev[:2] for ev in s["keys"]] for r, s in zip(b, a)
    )


def compare(before, after, tests):
    b, a = before[2], after[2]
    if "scenario" in before[1] or "scenario" in after[1]:
        need(
            before[1].get("scenario") == after[1].get("scenario"),
            "Scenario setup changed. Record a separate case.",
        )
    need(same_tape(b, a), "Controls or take length changed. Record a separate case.")
    left, right = tracks(b), tracks(a)
    results = []
    for rule in tests:
        wanted = measure(left, rule)
        result = {"rule": rule, "expected": short(wanted)}
        try:
            got = measure(right, rule)
            result["observed"] = short(got)
            row = None if rule[1] == "clear" else diff(wanted, got, rule[2])
            if row:
                index, a0, b0 = row
                result["issue"] = f"item {index} changed from {a0} to {b0}"
                if rule[1] == "samples":
                    result["tick"] = index
                if rule[1] == "order":
                    q = edges(right[selector(rule[0])[0]])
                    if index < len(q):
                        result["tick"] = q[index][0]
        except ValueError as exc:
            result["issue"] = str(exc)
            if isinstance(exc, SightError):
                result["tick"] = exc.tick
        results.append(result)
    changed = []
    for k in sorted(set(left) | set(right)):
        if k not in left or k not in right:
            changed.append((0, k, "added" if k not in left else "removed"))
        else:
            d = diff(left[k], right[k], 1.0e-4)
            if d:
                changed.append((d[0], k, f"{d[1]} → {d[2]}"))
    return results, sorted(changed)


def revisions(name):
    folder = BOOK / key(name)
    return sorted(folder.glob("[0-9][0-9][0-9][0-9]"))


def load_pin(path):
    entry = json.loads((path / "direction.json").read_text())
    need(entry["format"] == 1, "Unknown decision format")
    need(sha(path / "receipt.json") == entry["receipt"], "Reference measurement was edited")
    return entry, receipt(path)


def save_pin(name, take, intent, rules, why):
    refs = revisions(name)
    need(
        not refs or why, "Use --revision with the director's change to supersede a prior reference."
    )
    need(bool(intent.strip()), "Describe the intention being preserved")
    need(
        rules or take[1]["frames"], "A visual note needs footage. Otherwise add a numerical check."
    )
    if refs:
        previous, _ = load_pin(refs[-1])
        need(
            previous["receipt"] != sha(take[0] / "receipt.json")
            or previous["rules"] != rules
            or previous["intent"] != intent,
            "Already pinned",
        )
    table = tracks(take[2])
    for spec in rules:
        print("MEASURE", *spec, short(measure(table, spec)))
    parent = BOOK / key(name)
    parent.mkdir(exist_ok=True, parents=True)
    number = len(refs) + 1
    target = parent / f"{number:04d}"
    need(number < 10000 and not target.exists(), "Reference collision")
    with tempfile.TemporaryDirectory(dir=parent) as temp:
        stage = Path(temp) / "record"
        stage.mkdir()
        for filename in (
            STANDARD
            + ("receipt.json",)
            + (("take.mp4",) if take[1]["frames"] else ())
            + (("mix.wav",) if take[1].get("audio") else ())
        ):
            shutil.copyfile(take[0] / filename, stage / filename)
        write(
            stage / "direction.json",
            dict(
                format=1,
                intent=intent,
                rules=rules,
                revision=why,
                source=take[0].name,
                receipt=sha(stage / "receipt.json"),
            ),
        )
        load_pin(stage)
        stage.rename(target)
    print("Saved working reference", target)
    return target


def latest(name):
    refs = revisions(name)
    need(refs, "No saved case " + name)
    return load_pin(refs[-1])


def notes():
    names = sorted(p.name for p in BOOK.glob("*") if p.is_dir() and revisions(p.name))
    for name in names:
        refs = revisions(name)
        card, old = load_pin(refs[-1])
        print(f"\n{name}  v{len(refs)}  {card['intent']}")
        if card["revision"]:
            print("  Revision", card["revision"])
        table = tracks(old[2])
        for rule in card["rules"]:
            print(" ", *rule, "→", short(measure(table, rule)))
        if old[1]["frames"]:
            print("  See", old[0] / "take.mp4")
    if not names:
        print("No reference yet.")
    return names


def report(directory, intent, before, after, rules):
    from .viewer import write_report

    need(not directory.exists(), "Use a new report directory")
    scalar = [r for r in rules if r[1] != "clear"]
    checks, changed = compare(before, after, scalar)
    watched = []
    for rule in rules:
        if rule[1] != "clear":
            continue
        name, _, limit = rule
        anchor, signal, target = sight_rule(name)
        window = dict(anchor=anchor, when=name.partition("@")[2], limit=limit)
        item = dict(rule=rule, expected=[f"gap at most {limit:g} cm"])
        for label, take in (("before", before), ("after", after)):
            try:
                window[label] = evidence(tracks(take[2]), name, limit)
                bad = [x for x in window[label] if "issue" in x]
                item[label] = dict(count=len(window[label]), blocked_or_missing=len(bad))
                if label == "after":
                    if bad:
                        item["tick"] = bad[0]["tick"]
                        item["issue"] = f"Tick {bad[0]['tick']} · " + bad[0]["issue"]
                    else:
                        item["observed"] = [max(x["gap_cm"] for x in window[label])]
            except ValueError as exc:
                window[label] = []
                window[label + "_error"] = str(exc)
                item["issue"] = f"{label.capitalize()} · {exc}"
                if isinstance(exc, SightError):
                    item["tick"] = exc.tick
        checks.append(item)
        watched.append(window)
    directory.mkdir(parents=True)
    failures = [c for c in checks if "issue" in c]
    print(intent)
    for result in checks:
        print(
            "CHANGED" if "issue" in result else "HELD",
            *result["rule"],
            result.get("issue", result["expected"]),
        )
    for t, channel, detail in changed[:18]:
        print(f"  {t}  {channel}  {detail}")
    write(
        directory / "changes.json",
        dict(intent=intent, checks=checks, first_changes=changed, sight=watched),
    )
    write_report(directory, intent, before, after, checks, changed, watched)
    print(directory / "index.html")
    return len(failures)


def commands(sub):
    sub.add_parser("notes", help="Read the latest intention and evidence for each case")
    p = sub.add_parser("inspect", help="Summarize measured channels from a take")
    p.add_argument("take", type=Path)
    p = sub.add_parser(
        "sight", help="Check every required frame for solid geometry in front of a mark"
    )
    p.add_argument("take", type=Path)
    p.add_argument("condition", help="mark@signal=value")
    p.add_argument("--limit-cm", required=True, type=float)
    p = sub.add_parser("pin", help="Keep a checked reference. Never treats this as user approval.")
    p.add_argument("name")
    p.add_argument("take", type=Path)
    p.add_argument("--intent", required=True)
    p.add_argument(
        "--rule", nargs=3, action="append", default=[], metavar=("CHANNEL", "MODE", "TOLERANCE")
    )
    p.add_argument("--revision", help="Reason a previous working reference can change")
    p = sub.add_parser("compare", help="Compare two takes on the same input sequence")
    p.add_argument("before", type=Path)
    p.add_argument("after", type=Path)
    p.add_argument("--intent", default="Compare the same controls")
    p.add_argument(
        "--rule", nargs=3, action="append", default=[], metavar=("CHANNEL", "MODE", "TOLERANCE")
    )
    p.add_argument("output", type=Path)
    p = sub.add_parser("check", help="Replay a pinned case or compare a new take to the reference")
    p.add_argument("name")
    p.add_argument("output", type=Path)
    p.add_argument("--against", type=Path, help="Use an already recorded take")


def require_coverage(reference, candidate):
    """Do not let a trace-only run silently replace a visual reference."""
    need(set(reference["frames"]).issubset(candidate["frames"]), "Missing pinned video frames")
    for kind in ("audio", "depth"):
        need(not reference.get(kind) or candidate.get(kind), f"Missing pinned {kind} evidence")


def run(a, replay):
    if a.op == "sight":
        return sight_summary(tracks(receipt(a.take)[2]), a.condition, a.limit_cm)
    if a.op == "notes":
        notes()
        return 0
    if a.op == "inspect":
        describe(receipt(a.take))
        return 0
    if a.op == "pin":
        save_pin(a.name, receipt(a.take), a.intent, specs(a.rule), a.revision)
        return 0
    if a.op == "compare":
        return int(
            bool(report(a.output, a.intent, receipt(a.before), receipt(a.after), specs(a.rule)))
        )
    if a.op == "check":
        need(not a.output.exists(), "Use a new folder for the result")
        work = a.output.resolve()
        card, base = latest(a.name)
        if not a.against:
            replay(base, work / "take")
        new = receipt(a.against or work / "take")
        require_coverage(base[1], new[1])
        count = report(work / "review", card["intent"], base, new, card["rules"])
        return int(count != 0)
